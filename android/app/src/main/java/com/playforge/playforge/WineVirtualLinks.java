package com.playforge.playforge;

import java.io.IOException;
import java.util.*;

/** Logical archive-path graph only: never reads or creates filesystem links. */
final class WineVirtualLinks {
    private static final int MAX_DEPTH=64, MAX_PATH=4096;
    private static final class Node {
        final String kind, detail;
        final int machine;
        final Set<String> groups=new HashSet<>();
        boolean conflict;
        Node(String kind,String detail,int machine,String group){
            this.kind=kind;this.detail=detail;this.machine=machine;groups.add(group);
        }
    }
    private final Map<Integer,Map<String,Node>> maps=new HashMap<>();
    WineVirtualLinks(){maps.put(183,new TreeMap<>());maps.put(62,new TreeMap<>());}
    private static int machine(String group){return group.startsWith("arm64/")?183:62;}
    private static String normalize(String base,String target) {
        if(target==null||target.isEmpty()||target.length()>MAX_PATH||target.indexOf('\\')>=0||target.indexOf(':')>=0)return null;
        for(int i=0;i<target.length();i++)if(Character.isISOControl(target.charAt(i)))return null;
        String raw=target.startsWith("/")?target:base+"/"+target;
        if(raw.length()>MAX_PATH)return null;
        Deque<String> parts=new ArrayDeque<>();
        for(String s:raw.split("/")){
            if(s.isEmpty()||s.equals("."))continue;
            if(s.equals("..")){if(parts.isEmpty())return null;parts.removeLast();}
            else {if(s.length()>255||parts.size()>=MAX_DEPTH)return null;parts.addLast(s);}
        }
        return "/"+String.join("/",parts);
    }
    private static String parent(String path){return path.substring(0,path.lastIndexOf('/'));}
    private static String basename(String path){return path.substring(path.lastIndexOf('/')+1);}
    void add(String group,String path,String kind,String detail,int elfMachine) throws IOException {
        if(!NestedWineReview.safePath(path).equals(path)||path.isEmpty())throw new IOException("Invalid virtual path");
        int m=machine(group);
        if(elfMachine!=0&&elfMachine!=m)throw new IOException("Virtual ELF architecture mismatch");
        Map<String,Node> map=maps.get(m);String key="/"+path;
        Node old=map.get(key);
        if(old==null){map.put(key,new Node(kind,detail,elfMachine,group));return;}
        if(!old.kind.equals(kind)||!old.detail.equals(detail)||old.machine!=elfMachine)old.conflict=true;
        if(kind.equals("hardlink_metadata")&&!old.groups.contains(group))old.conflict=true;
        old.groups.add(group);
    }
    private static boolean link(Node n){return n.kind.equals("symlink_metadata")||n.kind.equals("hardlink_metadata");}
    private Node resolve(int machine,String path){
        Map<String,Node> map=maps.get(machine);
        String p=normalize("",path);
        Set<String> visited=new HashSet<>();
        for(int i=0;i<MAX_DEPTH&&p!=null;i++){
            if(!visited.add(p))return null;
            // Resolve prefixes first, including links representing directories.
            Node n=null;String key=null;
            for(int end=1;end<=p.length();end++){
                if(end!=p.length()&&p.charAt(end)!='/')continue;
                String prefix=p.substring(0,end);
                Node candidate=map.get(prefix);
                if(candidate==null)continue;
                if(candidate.conflict)return null;
                if(link(candidate)){n=candidate;key=prefix;break;}
                if(end<p.length()&&candidate.kind.equals("file"))return null;
                if(end==p.length())return candidate;
            }
            if(n==null)return null;
            String tail=p.substring(key.length());
            if(n.kind.equals("hardlink_metadata")){
                // TAR hardlink targets are archive-root-relative, not symlink-relative.
                if(!tail.isEmpty()||n.detail.startsWith("/"))return null;
                String target=normalize("",n.detail);
                Node dest=target==null?null:map.get(target);
                if(dest==null||dest.conflict||!dest.kind.equals("file")||!dest.groups.containsAll(n.groups))return null;
                return dest;
            }
            String target=normalize(parent(key),n.detail);
            p=target==null?null:normalize("",target+tail);
        }
        return null;
    }
    Set<String> resolvedNames(int machine){
        Set<String> result=new TreeSet<>();
        for(Map.Entry<String,Node> entry:maps.get(machine).entrySet()){
            if(!link(entry.getValue())||entry.getValue().conflict)continue;
            Node target=resolve(machine,entry.getKey());
            if(target!=null&&target.kind.equals("file")&&target.machine==machine)result.add(basename(entry.getKey()));
        }
        return result;
    }
    boolean interpreterPresent(int machine,String path){
        if(path==null||!path.startsWith("/"))return false;
        Node target=resolve(machine,path);
        return target!=null&&target.kind.equals("file")&&target.machine==machine;
    }
    int conflicts(int machine){
        int count=0;for(Node node:maps.get(machine).values())if(node.conflict)count++;return count;
    }
    int unresolvedLinks(int machine){
        int count=0;
        for(Map.Entry<String,Node> e:maps.get(machine).entrySet())if(link(e.getValue())&&(e.getValue().conflict||resolve(machine,e.getKey())==null))count++;
        return count;
    }
    List<String> unresolvedDetails(int machine){
        List<String> result=new ArrayList<>();
        for(Map.Entry<String,Node> e:maps.get(machine).entrySet()){
            Node n=e.getValue();
            if(!link(n)||(!n.conflict&&resolve(machine,e.getKey())!=null))continue;
            if(result.size()>=40){result.add("(additional link findings omitted)");break;}
            result.add(n.kind+" "+e.getKey()+" -> "+n.detail+" ; archives="+new TreeSet<>(n.groups)+(n.conflict?" ; conflicting metadata":" ; target not resolved in logical graph"));
        }
        return result;
    }

    // This is a deterministic layout description, not a filesystem installer.
    static final class Layout {
        int files, directories, links, excludedDocs;
        final Set<String> issues=new TreeSet<>();
        final Set<String> entrypoints=new TreeSet<>();
        String sha256="";
    }
    private static boolean excludedDoc(String path,Node n){
        return n.kind.equals("symlink_metadata") && n.detail.equals("gcc-12-base") &&
                (path.equals("/usr/share/doc/libgcc-s1")||path.equals("/usr/share/doc/libstdc++6"));
    }
    Layout plan(int machine) throws Exception {
        Layout plan=new Layout();
        Map<String,Node> map=maps.get(machine);
        java.security.MessageDigest md=java.security.MessageDigest.getInstance("SHA-256");
        for(Map.Entry<String,Node> e:map.entrySet()){
            String path=e.getKey();Node n=e.getValue();
            if(n.conflict){plan.issues.add("Conflicting path: "+path);continue;}
            if(excludedDoc(path,n)&&resolve(machine,path)==null){
                plan.excludedDocs++;
                continue;
            }
            // A future installer must never write through a symlink or regular-file parent.
            String p=parent(path);
            while(!p.isEmpty()){
                Node ancestor=map.get(p);
                if(ancestor!=null&&(!ancestor.kind.equals("directory")||ancestor.conflict)){
                    plan.issues.add("Non-directory ancestor: "+p+" for "+path);
                    break;
                }
                p=parent(p);
            }
            if(n.kind.equals("file")){
                plan.files++;
                if(n.machine==machine && (basename(path).equals("wine")||basename(path).equals("wine64")||basename(path).equals("wineserver")))
                    plan.entrypoints.add(path);
            }else if(n.kind.equals("directory"))plan.directories++;
            else if(link(n)){
                plan.links++;
                Node target=resolve(machine,path);
                if(target==null)plan.issues.add("Unresolved link: "+path+" -> "+n.detail);
                else if(target.machine==machine && (basename(path).equals("wine")||basename(path).equals("wine64")||basename(path).equals("wineserver")))
                    plan.entrypoints.add(path);
            }else plan.issues.add("Unknown record kind: "+path);
            String line=machine+"\t"+n.kind+"\t"+path+"\t"+n.detail+"\t"+new TreeSet<>(n.groups)+"\n";
            md.update(line.getBytes(java.nio.charset.StandardCharsets.UTF_8));
        }
        StringBuilder sha=new StringBuilder();
        for(byte b:md.digest()){sha.append(Character.forDigit((b>>>4)&15,16));sha.append(Character.forDigit(b&15,16));}
        plan.sha256=sha.toString();
        return plan;
    }
    boolean directoryAt(int machine,String path){
        Node target=resolve(machine,path);
        return target!=null&&target.kind.equals("directory");
    }
    String elfDigestAt(int machine,String path){
        Node target=resolve(machine,path);
        return target!=null&&target.kind.equals("file")&&target.machine==machine?target.detail:null;
    }
    static String logicalPath(String base,String target){return normalize(base,target);}
}
