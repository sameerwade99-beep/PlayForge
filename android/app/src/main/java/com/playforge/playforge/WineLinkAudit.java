package com.playforge.playforge;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;

/** Read-only inventory and ELF64 dependency-name audit; never loads a guest binary. */
final class WineLinkAudit {
    private static final long MAX_BYTES = 8L*1024*1024*1024;
    private static final int MAX_ROWS = 150000;
    private static void require(boolean ok,String msg) throws IOException {
        if (!ok) throw new IOException(msg);
    }
    private static File checked(File root,String path) throws IOException {
        require(!path.isEmpty() && NestedWineReview.safePath(path).equals(path),"Invalid inventory path");
        File f=new File(root,path);
        require(f.getCanonicalPath().equals(f.getAbsolutePath()) &&
                f.getCanonicalPath().startsWith(root.getCanonicalPath()+File.separator),"Redirected inventory path");
        return f;
    }
    private static String hash(File f) throws Exception {
        MessageDigest md=MessageDigest.getInstance("SHA-256");
        byte[] buf=new byte[65536];
        try(InputStream in=new BufferedInputStream(new FileInputStream(f))) {
            int n; while((n=in.read(buf))!=-1) md.update(buf,0,n);
        }
        StringBuilder s=new StringBuilder(64);
        for(byte b:md.digest()) {s.append(Character.forDigit((b>>>4)&15,16));s.append(Character.forDigit(b&15,16));}
        return s.toString();
    }
    static final class Elf {
        int machine;
        String interpreter="",soname="";
        final Set<String> needed=new TreeSet<>();
        final Set<String> definitions=new TreeSet<>();
        final Map<String,Set<String>> versionNeeds=new TreeMap<>();
        String digest="",path="",rpath="",runpath="";
        boolean hasRunpath;
    }
    private static long u(byte[] a,int p,int n) throws IOException {
        require(p>=0 && p<=a.length-n,"Truncated ELF field");
        long v=0;for(int i=n-1;i>=0;i--)v=(v<<8)|(a[p+i]&255L);
        require(v>=0,"Unsupported ELF unsigned value");return v;
    }
    private static byte[] read(RandomAccessFile f,long pos,int n) throws IOException {
        require(pos>=0 && n>=0 && pos<=f.length()-n,"ELF range outside file");
        byte[] b=new byte[n];f.seek(pos);f.readFully(b);return b;
    }
    private static String name(byte[] b,long off) throws IOException {
        require(off>=0 && off<b.length,"Bad ELF string offset");
        int i=(int)off,j=i;
        while(j<b.length && b[j]!=0 && j-i<=4096)j++;
        require(j<b.length && b[j]==0 && j>i,"Invalid ELF string");
        String s=new String(b,i,j-i,StandardCharsets.UTF_8);
        for(int k=0;k<s.length();k++)require(!Character.isISOControl(s.charAt(k)),"Control in ELF string");
        return s;
    }
    private static long plus(long a,long b) throws IOException {
        require(a>=0 && b>=0 && a<=Long.MAX_VALUE-b,"ELF address overflow");
        return a+b;
    }
    private static byte[] mapped(RandomAccessFile f,List<long[]> loads,long address,int length) throws IOException {
        for(long[] l:loads)if(address>=l[0] && address-l[0]<=l[2] && length<=l[2]-(address-l[0]))
            return read(f,plus(l[1],address-l[0]),length);
        throw new IOException("Unmapped GNU version table");
    }
    private static long next(long base,long delta,int minimum) throws IOException {
        require(delta>=minimum,"Invalid GNU version record offset");
        return plus(base,delta);
    }
    private static void versions(RandomAccessFile f,List<long[]> loads,byte[] strings,Elf e,
                                 long def,long defnum,long need,long neednum) throws IOException {
        require(defnum>=0 && defnum<=4096 && neednum>=0 && neednum<=4096,"GNU version table count limit");
        require((defnum==0)==(def<0) && (neednum==0)==(need<0),"Incomplete GNU version metadata");
        long totalAux=0;
        long cursor=def;
        for(long i=0;i<defnum;i++){
            byte[] d=mapped(f,loads,cursor,20);
            require(u(d,0,2)==1,"Unsupported VERDEF revision");
            long count=u(d,6,2);
            require(count>0 && count<=4096 && (totalAux+=count)<=65536,"Invalid VERDEF auxiliary count");
            long aux=next(cursor,u(d,12,4),20);
            for(long j=0;j<count;j++){
                byte[] a=mapped(f,loads,aux,8);
                String label=name(strings,u(a,0,4));
                if(j==0)e.definitions.add(label); // Parents are not additional definitions.
                long delta=u(a,4,4);
                if(j+1<count)aux=next(aux,delta,8);
                else require(delta==0,"Unexpected final VERDAUX offset");
            }
            long delta=u(d,16,4);
            if(i+1<defnum)cursor=next(cursor,delta,20);
            else require(delta==0,"Unexpected final VERDEF offset");
        }
        cursor=need;
        for(long i=0;i<neednum;i++){
            byte[] d=mapped(f,loads,cursor,16);
            require(u(d,0,2)==1,"Unsupported VERNEED revision");
            long count=u(d,2,2);
            require(count>0 && count<=4096 && (totalAux+=count)<=65536,"Invalid VERNEED auxiliary count");
            String library=name(strings,u(d,4,4));
            Set<String> requested=e.versionNeeds.computeIfAbsent(library,k->new TreeSet<>());
            long aux=next(cursor,u(d,8,4),16);
            for(long j=0;j<count;j++){
                byte[] a=mapped(f,loads,aux,16);
                requested.add(name(strings,u(a,8,4)));
                long delta=u(a,12,4);
                if(j+1<count)aux=next(aux,delta,16);
                else require(delta==0,"Unexpected final VERNAUX offset");
            }
            long delta=u(d,12,4);
            if(i+1<neednum)cursor=next(cursor,delta,16);
            else require(delta==0,"Unexpected final VERNEED offset");
        }
    }
    private static long checkedStringOffset(byte[] table,long offset) throws IOException {
        require(offset>=0&&offset<table.length,"Invalid path string offset");return offset;
    }
    static Elf inspect(File file) throws IOException {
        try(RandomAccessFile f=new RandomAccessFile(file,"r")) {
            if(f.length()<4)return null;
            byte[] magic=read(f,0,4);
            if(magic[0]!=0x7f || magic[1]!='E'||magic[2]!='L'||magic[3]!='F')return null;
            byte[] h=read(f,0,64);
            require(h[4]==2 && h[5]==1 && h[6]==1,"Unsupported ELF class or encoding");
            Elf e=new Elf();e.machine=(int)u(h,18,2);
            require(e.machine==62 || e.machine==183,"Unsupported ELF machine");
            long phoff=u(h,32,8),phsize=u(h,54,2),phnum=u(h,56,2);
            require(phnum<=4096 && (phnum==0 || phsize==56),"Invalid program header table");
            require(phoff<=f.length() && phnum*phsize<=f.length()-phoff,"Program header table outside file");
            List<long[]> loads=new ArrayList<>();
            long dyn=-1,dynsize=0;
            for(int i=0;i<phnum;i++){
                byte[] p=read(f,phoff+i*phsize,56);
                long type=u(p,0,4),off=u(p,8,8),va=u(p,16,8),size=u(p,32,8);
                if(type==1 || type==2 || type==3)require(off<=f.length() && size<=f.length()-off,"Invalid ELF segment");
                if(type==1)loads.add(new long[]{va,off,size});
                if(type==2){require(dyn<0,"Duplicate PT_DYNAMIC");dyn=off;dynsize=size;}
                if(type==3){require(size>1&&size<=4096,"Invalid interpreter length");e.interpreter=name(read(f,off,(int)size),0);}
            }
            if(dyn<0)return e;
            require(dynsize>=16 && dynsize%16==0 && dynsize<=1024*1024,"Invalid dynamic segment");
            long str=-1,strsize=-1,soname=-1,def=-1,defnum=0,need=-1,neednum=0,rpath=-1,runpath=-1;
            List<Long> refs=new ArrayList<>();
            boolean ended=false;
            for(long i=0;i<dynsize;i+=16){
                byte[] d=read(f,dyn+i,16);
                // Unknown tags can be negative; ignore them rather than reading as unsigned.
                if((d[7]&128)!=0)continue;
                long tag=u(d,0,8);
                if(tag==0){ended=true;break;}
                if(tag==1)refs.add(u(d,8,8));
                if(tag==5)str=u(d,8,8);
                if(tag==10)strsize=u(d,8,8);
                if(tag==14)soname=u(d,8,8);
                if(tag==15)rpath=u(d,8,8);
                if(tag==29)runpath=u(d,8,8);
                if(tag==0x6ffffffcL)def=u(d,8,8);
                if(tag==0x6ffffffdL)defnum=u(d,8,8);
                if(tag==0x6ffffffeL)need=u(d,8,8);
                if(tag==0x6fffffffL)neednum=u(d,8,8);
            }
            require(ended,"Missing DT_NULL");
            if(refs.isEmpty()&&soname<0&&def<0&&need<0&&defnum==0&&neednum==0&&rpath<0&&runpath<0)return e;
            require(str>=0 && strsize>0 && strsize<=16*1024*1024,"Invalid dynamic string table");
            long pos=-1;
            for(long[] l:loads)if(str>=l[0] && str-l[0]<=l[2] && strsize<=l[2]-(str-l[0])){pos=l[1]+(str-l[0]);break;}
            require(pos>=0,"Unmapped dynamic string table");
            byte[] table=read(f,pos,(int)strsize);
            for(long ref:refs)e.needed.add(name(table,ref));
            if(soname>=0)e.soname=name(table,soname);
            if(rpath>=0)e.rpath=table[(int)checkedStringOffset(table,rpath)]==0?"":name(table,rpath);
            if(runpath>=0){e.hasRunpath=true;e.runpath=table[(int)checkedStringOffset(table,runpath)]==0?"":name(table,runpath);}
            versions(f,loads,table,e,def,defnum,need,neednum);
            return e;
        }
    }
    static final class VersionResult {
        int checks;
        final Set<String> missing=new TreeSet<>(),ambiguous=new TreeSet<>();
        String maxGlibc="none";
    }
    private static int compareNumeric(String a,String b) {
        String[] x=a.substring(6).split("\\."),y=b.substring(6).split("\\.");
        for(int i=0;i<Math.max(x.length,y.length);i++){
            String p=i<x.length?x[i]:"0",q=i<y.length?y[i]:"0";
            p=p.replaceFirst("^0+(?!$)","");q=q.replaceFirst("^0+(?!$)","");
            int c=Integer.compare(p.length(),q.length());
            if(c==0)c=p.compareTo(q);
            if(c!=0)return c;
        }
        return 0;
    }
    static VersionResult compareVersions(List<Elf> consumers,Map<String,List<Elf>> providers){
        VersionResult result=new VersionResult();
        for(Elf e:consumers)for(Map.Entry<String,Set<String>> req:e.versionNeeds.entrySet()){
            String library=req.getKey();Set<String> required=req.getValue();
            List<Elf> options=providers.getOrDefault(library,Collections.emptyList());
            Set<String> distinct=new HashSet<>();boolean match=false;
            for(Elf p:options){distinct.add(p.digest);if(p.definitions.containsAll(required))match=true;}
            if(distinct.size()>1)result.ambiguous.add(library);
            for(String v:required){
                result.checks++;
                if(v.matches("GLIBC_[0-9]+(?:\\.[0-9]+)+")&&(result.maxGlibc.equals("none")||compareNumeric(v,result.maxGlibc)>0))result.maxGlibc=v;
                if(!match&&!options.stream().anyMatch(p->p.definitions.contains(v)))result.missing.add(library+" : "+v);
            }
            if(!match&&!options.isEmpty()&&required.stream().allMatch(v->options.stream().anyMatch(p->p.definitions.contains(v))))
                result.missing.add(library+" : no single provider covers the version set");
        }
        return result;
    }
    static final class SearchReview {
        int checked, matched, wineInternalMatched;
        final Set<String> unresolved=new TreeSet<>(), unsupported=new TreeSet<>();
        final Set<String> wineInternalFindings=new TreeSet<>();
    }
    static SearchReview reviewPaths(int machine,List<Elf> consumers,WineVirtualLinks virtual){
        SearchReview result=new SearchReview();
        String triplet=machine==183?"aarch64-linux-gnu":"x86_64-linux-gnu";
        for(Elf e:consumers){
            LinkedHashSet<String> dirs=new LinkedHashSet<>();
            String origin=e.path.substring(0,e.path.lastIndexOf('/'));
            String configured=e.hasRunpath?e.runpath:e.rpath;
            if(!configured.isEmpty())for(String raw:configured.split(":",-1)){
                String expanded=raw.replace("${ORIGIN}",origin).replace("$ORIGIN",origin);
                if(!expanded.startsWith("/")||expanded.contains("$")){
                    result.unsupported.add(e.path+" : "+raw);continue;
                }
                String dir=WineVirtualLinks.logicalPath("",expanded);
                if(dir==null)result.unsupported.add(e.path+" : "+raw);else dirs.add(dir);
            }
            Collections.addAll(dirs,"/lib/"+triplet,"/usr/lib/"+triplet,"/lib","/usr/lib");
            if(machine==62)Collections.addAll(dirs,"/lib64","/usr/lib64");
            for(String dependency:e.needed){
                result.checked++;
                boolean found=false;
                if(dependency.startsWith("/"))found=virtual.elfDigestAt(machine,dependency)!=null;
                else if(!dependency.contains("/"))for(String dir:dirs){
                    if(virtual.elfDigestAt(machine,dir+"/"+dependency)!=null){found=true;break;}
                }
                if(found)result.matched++;
                else {
                    result.unresolved.add(e.path+" -> "+dependency);
                    // A separate hypothetical profile for Wine's own UNIX modules; not the real loader.
                    if(machine==62 && origin.equals("/wine-wow64/lib/wine/x86_64-unix") &&
                            (dependency.equals("ntdll.so")||dependency.equals("win32u.so")) &&
                            virtual.elfDigestAt(machine,origin+"/"+dependency)!=null)
                        result.wineInternalMatched++;
                    else result.wineInternalFindings.add(e.path+" -> "+dependency);
                }
            }
        }
        return result;
    }
    static String review(File... roots) throws Exception {
        require(roots.length==1 || roots.length==3,"Expected original quarantine or original plus both supplements");
        Map<Integer,Set<String>> providers=new HashMap<>(),required=new HashMap<>(),interpreters=new HashMap<>();
        for(int m:new int[]{62,183}){providers.put(m,new TreeSet<>());required.put(m,new TreeSet<>());interpreters.put(m,new TreeSet<>());}
        Map<Integer,List<Elf>> consumers=new HashMap<>();
        Map<Integer,Map<String,List<Elf>>> versionProviders=new HashMap<>();
        for(int m:new int[]{62,183}){consumers.put(m,new ArrayList<>());versionProviders.put(m,new HashMap<>());}
        WineVirtualLinks virtual=new WineVirtualLinks();
        Set<String> seen=new HashSet<>();
        int rows=0,files=0,links=0,arm=0,x64=0;long bytes=0;
        for(File root:roots){
        require(root.isDirectory() && root.getCanonicalPath().equals(root.getAbsolutePath()),"Missing or redirected quarantine");
        File inventory=checked(root,"inventory.tsv");
        require(inventory.isFile() && inventory.length()<=64L*1024*1024,"Invalid inventory");
        try(BufferedReader r=Files.newBufferedReader(inventory.toPath(),StandardCharsets.UTF_8)){
            require("type\tarchive\tpath\tbytes\tsha256_or_link_target".equals(r.readLine()),"Unexpected inventory header");
            String line;
            while((line=r.readLine())!=null){
                require(++rows<=MAX_ROWS && line.length()<=4096,"Inventory limit exceeded");
                String[] v=line.split("\t",-1);
                require(v.length==5 && (v[1].equals("wine")||v[1].matches("(arm64|amd64)/[^/]+\\.deb")),"Invalid inventory row");
                String rel=v[1]+"/"+v[2]; require(seen.add(rel),"Duplicate inventory path");
                File f=checked(root,rel);
                if(v[0].equals("directory")){require(f.isDirectory(),"Missing directory: "+rel);virtual.add(v[1],v[2],v[0],"",0);continue;}
                if(v[0].equals("symlink_metadata")||v[0].equals("hardlink_metadata")){
                    require(!Files.exists(f.toPath(),LinkOption.NOFOLLOW_LINKS),"Unexpected materialized link: "+rel);virtual.add(v[1],v[2],v[0],v[4],0);links++;continue;
                }
                require(v[0].equals("file") && v[4].matches("[0-9a-f]{64}"),"Invalid file record");
                long size=Long.parseLong(v[3]);
                require(size>=0 && bytes<=MAX_BYTES-size && f.isFile() && f.length()==size && !f.canExecute(),"File or permission mismatch: "+rel);
                require(hash(f).equals(v[4]),"SHA256 mismatch: "+rel);
                bytes+=size;files++;
                Elf e=inspect(f);virtual.add(v[1],v[2],v[0],v[4],e==null?0:e.machine);if(e==null)continue;
                require((v[1].startsWith("arm64/")&&e.machine==183)||(!v[1].startsWith("arm64/")&&e.machine==62),"ELF architecture mismatch: "+rel);
                if(e.machine==183)arm++;else x64++;
                e.digest=v[4];e.path="/"+v[2];
                consumers.get(e.machine).add(e);
                Set<String> offered=new HashSet<>();
                offered.add(f.getName());if(!e.soname.isEmpty())offered.add(e.soname);
                for(String n:offered)versionProviders.get(e.machine).computeIfAbsent(n,k->new ArrayList<>()).add(e);
                providers.get(e.machine).add(f.getName());
                if(!e.soname.isEmpty())providers.get(e.machine).add(e.soname);
                required.get(e.machine).addAll(e.needed);
                if(!e.interpreter.isEmpty())interpreters.get(e.machine).add(e.interpreter);
            }
        }
        }
        require(files>0 && arm>0 && x64>0,"Incomplete quarantine inventory");
        StringBuilder out=new StringBuilder("WINE 11 CANDIDATE — virtual link dependency audit\nPLAYFORGE_WINE11_LINK_AUDIT_OK\nPLAYFORGE_WINE11_VIRTUAL_LINKS_OK\n");
        out.append("Regular files rehashed: ").append(files).append("\nVerified bytes: ").append(bytes).append("\nUnmaterialized links checked: ").append(links);
        boolean allNamesMatched=true,allVersionDefinitionsMatched=true,layoutValid=true,entrypointsFound=false,profileValid=true;
        for(int m:new int[]{183,62}){
            Set<String> missing=new TreeSet<>(required.get(m));missing.removeAll(providers.get(m));
            out.append("\n").append(m==183?"ARM64":"x86_64").append(" ELF: ").append(m==183?arm:x64);
            out.append("\nUnique DT_NEEDED: ").append(required.get(m).size()).append("; unmatched names: ").append(missing.size());
            int n=0;for(String x:missing){if(n++>=40){out.append("\n  (additional names omitted)");break;}out.append("\n  ").append(x);}
            Set<String> aliases=virtual.resolvedNames(m);
            Set<String> recovered=new TreeSet<>(missing);recovered.retainAll(aliases);
            Set<String> remaining=new TreeSet<>(missing);remaining.removeAll(aliases);
            out.append("\nNames matched via virtual links: ").append(recovered.size()).append(" ").append(recovered);
            if(!remaining.isEmpty())allNamesMatched=false;
            out.append("\nStill unmatched names: ").append(remaining.size()).append(" ").append(remaining);
            out.append("\nConflicting logical paths: ").append(virtual.conflicts(m));
            out.append("\nUnresolved logical link paths: ").append(virtual.unresolvedLinks(m));
            for(String issue:virtual.unresolvedDetails(m))out.append("\n  ").append(issue);
            VersionResult vr=compareVersions(consumers.get(m),versionProviders.get(m));
            out.append("\nGNU version requirements checked: ").append(vr.checks);
            out.append("\nMaximum numeric GLIBC requirement: ").append(vr.maxGlibc);
            out.append("\nMissing GNU version definitions: ").append(vr.missing.size());
            int count=0;for(String issue:vr.missing){if(count++>=40){out.append("\n  (additional version findings omitted)");break;}out.append("\n  ").append(issue);}
            out.append("\nAmbiguous version provider names: ").append(vr.ambiguous);
            if(vr.checks==0||!vr.missing.isEmpty()||!vr.ambiguous.isEmpty())allVersionDefinitionsMatched=false;
            out.append("\nPT_INTERP declarations: ").append(interpreters.get(m));
            for(String p:interpreters.get(m)){
                boolean found=virtual.interpreterPresent(m,p);
                out.append("\n  ").append(p).append(": ").append(found?"logical ELF target found":"not resolved");
                if(!found)layoutValid=false;
            }
            if(roots.length==3){
                WineVirtualLinks.Layout layout=virtual.plan(m);
                out.append("\nLogical layout plan SHA256: ").append(layout.sha256);
                out.append("\nPlanned unique regular files: ").append(layout.files);
                out.append("\nPlanned explicit directories: ").append(layout.directories);
                out.append("\nPlanned link records: ").append(layout.links);
                out.append("\nExcluded known missing documentation links: ").append(layout.excludedDocs);
                out.append("\nLayout blockers: ").append(layout.issues.size());
                int i=0;for(String issue:layout.issues){if(i++>=40)break;out.append("\n  ").append(issue);}
                out.append("\nWine ELF entrypoint candidates: ").append(layout.entrypoints);
                if(!layout.issues.isEmpty()||interpreters.get(m).isEmpty())layoutValid=false;
                if(m==62){
                    boolean wine=layout.entrypoints.stream().anyMatch(p->p.endsWith("/wine")||p.endsWith("/wine64"));
                    boolean server=layout.entrypoints.stream().anyMatch(p->p.endsWith("/wineserver"));
                    entrypointsFound=wine&&server;
                }
                SearchReview search=reviewPaths(m,consumers.get(m),virtual);
                out.append("\nDirect logical search matches: ").append(search.matched).append("/").append(search.checked);
                out.append("\nWine internal-directory hypothetical matches: ").append(search.wineInternalMatched);
                out.append("\nRemaining hypothetical profile findings: ").append(search.wineInternalFindings.size());
                if(!search.wineInternalFindings.isEmpty()||!search.unsupported.isEmpty())profileValid=false;
                out.append("\nDirect search findings: ").append(search.unresolved.size());
                i=0;for(String issue:search.unresolved){if(i++>=30)break;out.append("\n  ").append(issue);}
                out.append("\nUnsupported search-path expressions: ").append(search.unsupported.size());
                i=0;for(String issue:search.unsupported){if(i++>=20)break;out.append("\n  ").append(issue);}
            }
        }
        if(roots.length==3)out.append("\n").append(allNamesMatched?"PLAYFORGE_WINE11_COMBINED_NAMES_OK":"PLAYFORGE_WINE11_COMBINED_NAMES_INCOMPLETE");
        if(roots.length==3)out.append("\n").append(allNamesMatched&&allVersionDefinitionsMatched?"PLAYFORGE_WINE11_VERSION_DEFS_OK":"PLAYFORGE_WINE11_VERSION_DEFS_INCOMPLETE");
        if(roots.length==3)out.append("\n").append(allNamesMatched&&allVersionDefinitionsMatched&&layoutValid&&entrypointsFound?"PLAYFORGE_WINE11_LAYOUT_PLAN_OK":"PLAYFORGE_WINE11_LAYOUT_PLAN_INCOMPLETE");
        if(roots.length==3)out.append("\n").append(allNamesMatched&&allVersionDefinitionsMatched&&layoutValid&&entrypointsFound&&profileValid?"PLAYFORGE_WINE11_INERT_PROFILE_OK":"PLAYFORGE_WINE11_INERT_PROFILE_INCOMPLETE");
        out.append("\nHypothetical profile checks Wine internal modules in their own directory; it does not configure any environment or execute code.");
        out.append("\nLayout plan is metadata only. Direct search simulation excludes ld.so.cache, inherited RPATH, hwcaps, LD_LIBRARY_PATH and runtime relocation. No rootfs or links created.");
        out.append("\nStatic names, lexical paths and GNU version definitions only: not individual symbol relocation, actual loader search paths or runtime compatibility. No files changed or guest execution. Wine 8.0 unchanged; X11 suspended.");
        return out.toString();
    }
}
