package com.playforge.playforge;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;

/** Private diagnostic workspace. Never alters original or inert runtime files. */
final class WineVersionWorkspace {
    private static final String ARM="arm64", AMD="amd64";
    private static final String ARM_LOADER="/lib/ld-linux-aarch64.so.1", AMD_LOADER="/lib64/ld-linux-x86-64.so.2";
    private static final String WINE="/wine-wow64/bin/wine", SERVER="/wine-wow64/bin/wineserver";
    private static final String UNIX="/wine-wow64/lib/wine/x86_64-unix";
    private static final long MAX_BYTES=512L*1024*1024, PREFIX_MAX_BYTES=3L*1024*1024*1024;
    private static void require(boolean condition,String msg)throws IOException{if(!condition)throw new IOException(msg);}
    private static String hash(File f)throws Exception{
        MessageDigest md=MessageDigest.getInstance("SHA-256");
        try(InputStream in=Files.newInputStream(f.toPath(),LinkOption.NOFOLLOW_LINKS)){
            byte[] b=new byte[65536];int n;while((n=in.read(b))!=-1)md.update(b,0,n);
        }
        StringBuilder s=new StringBuilder();for(byte b:md.digest())s.append(String.format(Locale.ROOT,"%02x",b&255));return s.toString();
    }
    private static File safe(File root,String relative)throws Exception{
        require(!relative.isEmpty()&&NestedWineReview.safePath(relative).equals(relative),"Unsafe workspace path");
        File f=new File(root,relative);
        require(f.getCanonicalPath().equals(f.getAbsolutePath())&&f.getAbsolutePath().startsWith(root.getAbsolutePath()+File.separator),"Redirected workspace path");
        return f;
    }
    private static final class Ref{
        final String path,sha;final long size;
        Ref(String p,String h,long n){path=p;sha=h;size=n;}
    }
    private final File inert,root;
    private final WineVirtualLinks graph=new WineVirtualLinks();
    private final Map<String,Ref> refs=new HashMap<>();
    private final Set<String> done=new HashSet<>();
    private final Set<String> winePaths=new TreeSet<>();
    private boolean prefixMode;
    private long limit(){return prefixMode?PREFIX_MAX_BYTES:MAX_BYTES;}
    private long copiedBytes;
    private int copiedFiles;
    private WineVersionWorkspace(File inert,File root){this.inert=inert;this.root=root;}
    private void inventory(File[] roots)throws Exception{
        for(File source:roots){
            try(BufferedReader r=Files.newBufferedReader(safe(source,"inventory.tsv").toPath(),StandardCharsets.UTF_8)){
                require("type\tarchive\tpath\tbytes\tsha256_or_link_target".equals(r.readLine()),"Bad inventory header");
                String line;int rows=0;
                while((line=r.readLine())!=null){
                    require(++rows<=150000&&line.length()<=4096,"Inventory limit");
                    String[] v=line.split("\t",-1);require(v.length==5,"Invalid inventory row");
                    int machine=v[1].startsWith("arm64/")?183:62;
                    String arch=machine==183?ARM:AMD;
                    graph.add(v[1],v[2],v[0],v[4],v[0].equals("file")?machine:0);
                    if(v[1].equals("wine")&&!v[0].equals("directory")&&prefixRuntimePath(v[2]))winePaths.add("/"+v[2]);
                    if(v[0].equals("file")){
                        require(v[4].matches("[0-9a-f]{64}"),"Invalid reference digest");
                        refs.putIfAbsent(arch+"/"+v[4],new Ref(arch+"/"+v[2],v[4],Long.parseLong(v[3])));
                    }
                }
            }
        }
    }
    static boolean prefixRuntimePath(String path){
        return (path.startsWith("wine-wow64/bin/")||path.startsWith("wine-wow64/lib/wine/")||path.startsWith("wine-wow64/share/wine/"))
            && !path.endsWith(".a") && !path.endsWith(".la") && !path.endsWith(".debug");
    }
    private static void copy(File from,File to,String expected,long size)throws Exception{
        copyVerified(from,to,expected,size,true);
    }
    static void copyVerified(File from,File to,String expected,long size,boolean executable)throws Exception{
        require(Files.isRegularFile(from.toPath(),LinkOption.NOFOLLOW_LINKS)&&from.length()==size&&hash(from).equals(expected),"Source integrity mismatch: "+from.getName());
        require(to.getParentFile().isDirectory()||to.getParentFile().mkdirs(),"Cannot create diagnostic parent");
        Files.copy(from.toPath(),to.toPath());
        require(to.length()==size&&hash(to).equals(expected),"Copy integrity mismatch: "+to.getName());
        require(to.setExecutable(executable,true)&&to.canExecute()==executable,"Cannot set verified file mode");
    }
    private WineLinkAudit.Elf stage(int machine,String path)throws Exception{
        require(path.startsWith("/"),"Expected guest path");
        String digest=graph.elfDigestAt(machine,path);
        require(digest!=null,"Unresolved guest file: "+path);
        Ref ref=refs.get((machine==183?ARM:AMD)+"/"+digest);
        require(ref!=null,"No verified source for "+path);
        File to=safe(root,path.substring(1));
        if(done.add(path)){
            require(ref.size>0&&ref.size<=limit()-copiedBytes,"Diagnostic size limit");
            File from=safe(inert,ref.path);
            require(!from.canExecute(),"Source layout no longer inert");
            WineLinkAudit.Elf elf=WineLinkAudit.inspect(from);
            require(elf!=null&&elf.machine==machine,"Wrong ELF architecture: "+path);
            copy(from,to,ref.sha,ref.size);
            copiedBytes+=ref.size;copiedFiles++;
            dependencies(machine,path,elf);
        }else require(hash(to).equals(digest),"Diagnostic destination collision: "+path);
        return WineLinkAudit.inspect(to);
    }
    private void dependencies(int machine,String path,WineLinkAudit.Elf elf)throws Exception{
        require(elf!=null&&elf.machine==machine,"Unexpected ELF architecture");
        if(!elf.interpreter.isEmpty()){
            require(elf.interpreter.equals(machine==183?ARM_LOADER:AMD_LOADER),"Unexpected ELF interpreter");
            stage(machine,elf.interpreter);
        }
        String origin=path.substring(0,path.lastIndexOf('/'));
        String triplet=machine==183?"aarch64-linux-gnu":"x86_64-linux-gnu";
        LinkedHashSet<String> dirs=new LinkedHashSet<>();
        String configured=elf.hasRunpath?elf.runpath:elf.rpath;
        if(!configured.isEmpty())for(String raw:configured.split(":",-1)){
            String expanded=raw.replace("${ORIGIN}",origin).replace("$ORIGIN",origin);
            require(expanded.startsWith("/")&&!expanded.contains("$"),"Unsupported diagnostic search expression: "+raw);
            String normalized=WineVirtualLinks.logicalPath("",expanded);
            require(normalized!=null,"Invalid search path");dirs.add(normalized);
        }
        if(machine==62)dirs.add(UNIX);
        Collections.addAll(dirs,"/lib/"+triplet,"/usr/lib/"+triplet,"/lib","/usr/lib");
        if(machine==62)Collections.addAll(dirs,"/lib64","/usr/lib64");
        for(String needed:elf.needed){
            require(!needed.contains("/"),"Non-basename DT_NEEDED: "+needed);
            String selected=null;
            for(String dir:dirs){String p=dir+"/"+needed;if(graph.elfDigestAt(machine,p)!=null){selected=p;break;}}
            require(selected!=null,"Dependency missing: "+path+" -> "+needed);
            WineLinkAudit.Elf provider=stage(machine,selected);
            Set<String> versions=elf.versionNeeds.get(needed);
            require(versions==null||provider.definitions.containsAll(versions),"Provider version mismatch: "+selected);
            if(prefixMode&&machine==62){
                // Wrapped native providers may be loaded independently of guest DT_NEEDED.
                for(String nativeDir:Arrays.asList("/lib/aarch64-linux-gnu","/usr/lib/aarch64-linux-gnu")){
                    String nativePath=nativeDir+"/"+needed;
                    if(graph.elfDigestAt(183,nativePath)!=null){stage(183,nativePath);break;}
                }
            }
        }
    }
    private void stageWineTree()throws Exception{
        require(!winePaths.isEmpty()&&winePaths.size()<20000,"Invalid Wine runtime inventory");
        for(String path:winePaths){
            String digest=graph.elfDigestAt(62,path);
            if(digest==null){
                require(graph.directoryAt(62,path),"Unresolved Wine runtime path: "+path);
                // Directory aliases are deliberately not materialized.
                continue;
            }
            Ref ref=refs.get(AMD+"/"+digest);
            require(ref!=null,"Missing Wine runtime reference: "+path);
            File from=safe(inert,ref.path);
            require(!from.canExecute(),"Wine source no longer inert");
            WineLinkAudit.Elf elf=WineLinkAudit.inspect(from);
            if(elf!=null){stage(62,path);continue;}
            if(!done.add(path))continue;
            require(ref.size>=0&&ref.size<=limit()-copiedBytes,"Prefix workspace size limit");
            copyVerified(from,safe(root,path.substring(1)),ref.sha,ref.size,false);
            copiedBytes+=ref.size;copiedFiles++;
        }
        for(String arch:Arrays.asList("x86_64","i386")){
            List<String> required=new ArrayList<>(Arrays.asList("ntdll.dll","kernel32.dll","kernelbase.dll"));
            if(arch.equals("x86_64"))required.addAll(Arrays.asList("cmd.exe","wineboot.exe"));
            for(String name:required){
                File target=safe(root,"wine-wow64/lib/wine/"+arch+"-windows/"+name);
                require(target.isFile()&&target.length()>0,"Missing Windows runtime component: "+target);
                try(RandomAccessFile pe=new RandomAccessFile(target,"r")){
                    require(pe.readUnsignedByte()==0x4d&&pe.readUnsignedByte()==0x5a,"Invalid PE signature");
                }
            }
        }
    }
    static String prepare(File root,File inert,File[] quarantines,File linuxBox,String linuxBoxSha,long linuxBoxSize,
                          File fixture,String fixtureSha)throws Exception{
        return prepare(root,inert,quarantines,linuxBox,linuxBoxSha,linuxBoxSize,fixture,fixtureSha,false);
    }
    static String prepare(File root,File inert,File[] quarantines,File linuxBox,String linuxBoxSha,long linuxBoxSize,
                          File fixture,String fixtureSha,boolean prefixMode)throws Exception{
        require(root.isDirectory()&&root.getCanonicalPath().equals(root.getAbsolutePath())&&Objects.requireNonNull(root.list()).length==0,"Diagnostic root is not empty");
        require(inert.isDirectory()&&inert.getCanonicalPath().equals(inert.getAbsolutePath()),"Missing inert layout");
        String audit=WineLinkAudit.review(quarantines);
        require(audit.contains("\nPLAYFORGE_WINE11_INERT_PROFILE_OK\n")&&
            audit.contains("Logical layout plan SHA256: f534bf5d8dc8704704b6a9c985e3bbc51936617d6f9388a9050eab294c211de2")&&
            audit.contains("Logical layout plan SHA256: 273dbff2b6e0294ea77b22ff1f11013fa73dce474e0bcb8501e66689c93010fd"),"Candidate differs from reviewed layout");
        WineVersionWorkspace w=new WineVersionWorkspace(inert,root);
        w.prefixMode=prefixMode;
        w.inventory(quarantines);
        if(prefixMode)require(root.getUsableSpace()>PREFIX_MAX_BYTES+512L*1024*1024,"Need at least 3.5 GiB free for fresh prefix diagnostic");
        require(linuxBox.getCanonicalPath().equals(linuxBox.getAbsolutePath())&&linuxBoxSize>0&&linuxBoxSize<=64L*1024*1024,"Invalid Linux Box64 reference");
        File box=safe(root,"usr/local/bin/box64");
        copy(linuxBox,box,linuxBoxSha,linuxBoxSize);
        w.dependencies(183,"/usr/local/bin/box64",WineLinkAudit.inspect(box));
        // Box64 wrappers dlopen native libraries at runtime; they are not all DT_NEEDED
        // entries of the Box64 executable. Stage both architectures independently.
        for(int machine:new int[]{183,62}){
            String triplet=machine==183?"aarch64-linux-gnu":"x86_64-linux-gnu";
            for(String name:Arrays.asList("libpthread.so.0","liblzma.so.5","libdl.so.2","librt.so.1","libm.so.6","libgcc_s.so.1")){
                String canonical="/lib/"+triplet+"/"+name;
                String alternative="/usr/lib/"+triplet+"/"+name;
                String selected=w.graph.elfDigestAt(machine,canonical)!=null?canonical:alternative;
                require(w.graph.elfDigestAt(machine,selected)!=null,"Required wrapper provider absent: "+selected);
                w.stage(machine,selected);
            }
        }

        require(fixture.length()>0&&fixture.length()<=65536,"Fixture size limit");
        File guest=safe(root,"probe/dynamic.elf");
        copy(fixture,guest,fixtureSha,fixture.length());
        w.dependencies(62,"/probe/dynamic.elf",WineLinkAudit.inspect(guest));
        w.stage(62,WINE);w.stage(62,SERVER);
        w.stage(62,UNIX+"/ntdll.so");
        // Wine locates its own loader relative to the installed bin/lib tree.
        if(w.graph.elfDigestAt(62,UNIX+"/wine")!=null)w.stage(62,UNIX+"/wine");
        if(prefixMode)w.stageWineTree();
        require(new File(root,"tmp").mkdir()&&new File(root,"home").mkdir(),"Cannot create private probe directories");
        return "Native and guest pthread/lzma/dl/rt/m/gcc providers staged and verified.\nVerified candidate ELF copies: "+w.copiedFiles+"\nVerified candidate bytes: "+w.copiedBytes+"\nLinux Box64 SHA256: "+linuxBoxSha+"\nDynamic fixture SHA256: "+fixtureSha;
    }
}
