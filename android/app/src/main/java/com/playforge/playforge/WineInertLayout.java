package com.playforge.playforge;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;

/** Non-executable file-layout copy in a private quarantine, never a runnable rootfs. */
final class WineInertLayout {
    private static final long MAX_BYTES=8L*1024*1024*1024, RESERVE=256L*1024*1024;
    private static void require(boolean ok,String message)throws IOException{
        if(!ok)throw new IOException(message);
    }
    private static File child(File root,String path)throws IOException{
        require(!path.isEmpty()&&NestedWineReview.safePath(path).equals(path),"Invalid layout path");
        File f=new File(root,path);
        require(f.getCanonicalPath().equals(f.getAbsolutePath())&&
                f.getAbsolutePath().startsWith(root.getAbsolutePath()+File.separator),"Redirected layout path");
        return f;
    }
    private static String hex(byte[] data){
        StringBuilder out=new StringBuilder();
        for(byte b:data){out.append(Character.forDigit((b>>>4)&15,16));out.append(Character.forDigit(b&15,16));}
        return out.toString();
    }
    private static final class Entry {
        final File root;
        final String kind,group,path,detail,arch;
        final long size;
        Entry(File r,String[] v)throws IOException{
            require(v.length==5&& (v[1].equals("wine")||v[1].matches("(arm64|amd64)/[^/]+\\.deb")),"Invalid inventory row");
            require(!v[2].isEmpty()&&NestedWineReview.safePath(v[2]).equals(v[2]),"Invalid inventory path");
            root=r;kind=v[0];group=v[1];path=v[2];detail=v[4];
            arch=group.startsWith("arm64/")?"arm64":"amd64";
            size=Long.parseLong(v[3]);
            require(size>=0&&size<=MAX_BYTES,"Invalid inventory size");
            require(kind.equals("file")?detail.matches("[0-9a-f]{64}"):
                    size==0&&(kind.equals("directory")&&detail.isEmpty()||
                    (kind.equals("symlink_metadata")||kind.equals("hardlink_metadata"))&&!detail.isEmpty()),"Invalid inventory record");
        }
        boolean excludedDoc(){
            return kind.equals("symlink_metadata")&&detail.equals("gcc-12-base")&&
                    (path.equals("usr/share/doc/libgcc-s1")||path.equals("usr/share/doc/libstdc++6"));
        }
    }
    private static void copyVerified(Entry e,File target)throws Exception{
        File source=child(e.root,e.group+"/"+e.path);
        require(Files.isRegularFile(source.toPath(),LinkOption.NOFOLLOW_LINKS)&&
                !source.canExecute()&&source.length()==e.size,"Invalid source: "+e.path);
        File parent=target.getParentFile();
        require(parent.isDirectory()||parent.mkdirs(),"Cannot create layout directory");
        MessageDigest md=MessageDigest.getInstance("SHA-256");
        long total=0;
        try(InputStream in=new BufferedInputStream(Files.newInputStream(source.toPath(),LinkOption.NOFOLLOW_LINKS));
            OutputStream out=new BufferedOutputStream(Files.newOutputStream(target.toPath(),StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE))){
            byte[] buffer=new byte[65536];int n;
            while((n=in.read(buffer))!=-1){total+=n;require(total<=e.size,"Source grew during copy");md.update(buffer,0,n);out.write(buffer,0,n);}
        }
        require(total==e.size&&hex(md.digest()).equals(e.detail),"Copied source SHA256 mismatch: "+e.path);
        require(target.setExecutable(false,false)&&!target.canExecute(),"Cannot enforce inert file permission");
        require(target.length()==e.size,"Copied file size mismatch");
        md.reset();
        try(InputStream in=new BufferedInputStream(Files.newInputStream(target.toPath(),LinkOption.NOFOLLOW_LINKS))){
            byte[] b=new byte[65536];int n;while((n=in.read(b))!=-1)md.update(b,0,n);
        }
        require(hex(md.digest()).equals(e.detail),"Destination SHA256 mismatch: "+e.path);
    }
    static String stage(File destination,File... roots)throws Exception{
        require(roots.length==3,"Both supplemental quarantines required");
        require(!Files.exists(destination.toPath(),LinkOption.NOFOLLOW_LINKS)&&
                destination.getCanonicalPath().equals(destination.getAbsolutePath()),"Inert layout already exists or redirected");
        String report=WineLinkAudit.review(roots);
        require(report.contains("\nPLAYFORGE_WINE11_INERT_PROFILE_OK\n"),"Static profile has unresolved findings");
        // Exact layout fingerprints observed in the approved candidate's previous on-device audit.
        require(report.contains("Logical layout plan SHA256: f534bf5d8dc8704704b6a9c985e3bbc51936617d6f9388a9050eab294c211de2")&&
                report.contains("Logical layout plan SHA256: 273dbff2b6e0294ea77b22ff1f11013fa73dce474e0bcb8501e66689c93010fd"),"Layout differs from reviewed candidate");
        return copyLayout(destination,roots,9075,2253121611L,1360,4);
    }
    // Testable copying primitive; only stage() is exposed to the app's diagnostic channel.
    static String copyLayout(File destination,File[] roots,int expectedFiles,long expectedBytes,int expectedLinks,int expectedExcluded)throws Exception{
        require(!Files.exists(destination.toPath(),LinkOption.NOFOLLOW_LINKS)&&
                destination.getCanonicalPath().equals(destination.getAbsolutePath()),"Inert destination exists or redirected");
        Map<String,Entry> entries=new TreeMap<>();
        long bytes=0;int files=0,links=0,excluded=0,rows=0;
        for(File root:roots){
            require(root.isDirectory()&&root.getCanonicalPath().equals(root.getAbsolutePath()),"Invalid source quarantine");
            File inventory=child(root,"inventory.tsv");
            require(inventory.isFile()&&inventory.length()<=64L*1024*1024,"Invalid source inventory");
            try(BufferedReader r=Files.newBufferedReader(inventory.toPath(),StandardCharsets.UTF_8)){
                require("type\tarchive\tpath\tbytes\tsha256_or_link_target".equals(r.readLine()),"Invalid inventory header");
                String line;
                while((line=r.readLine())!=null){
                    require(++rows<=150000&&line.length()<=4096,"Inventory limit exceeded");
                    Entry e=new Entry(root,line.split("\t",-1));
                    String key=e.arch+"/"+e.path;
                    Entry old=entries.putIfAbsent(key,e);
                    if(old!=null){
                        require(old.kind.equals(e.kind)&&old.detail.equals(e.detail)&&old.size==e.size,"Layout collision: "+key);
                        continue;
                    }
                    if(e.kind.equals("file")){require(bytes<=MAX_BYTES-e.size,"Layout size exceeded");bytes+=e.size;files++;}
                    else if(!e.kind.equals("directory")){
                        if(e.excludedDoc())excluded++;else links++;
                    }
                }
            }
        }
        require(files==expectedFiles&&bytes==expectedBytes&&links==expectedLinks&&excluded==expectedExcluded,"Reviewed layout totals changed");
        File parent=destination.getParentFile();
        require(parent.isDirectory()&&parent.getCanonicalPath().equals(parent.getAbsolutePath()),"Invalid layout parent");
        require(parent.getUsableSpace()>bytes+RESERVE,"Insufficient storage: need "+(bytes+RESERVE)+" free bytes");
        File temp=Files.createTempDirectory(parent.toPath(),"inert-layout-").toFile();
        boolean moved=false;
        try{
            try(BufferedWriter manifest=Files.newBufferedWriter(new File(temp,"deferred-links.tsv").toPath(),StandardCharsets.UTF_8);
                BufferedWriter copied=Files.newBufferedWriter(new File(temp,"copied-files.tsv").toPath(),StandardCharsets.UTF_8)){
                manifest.write("architecture\tkind\tpath\ttarget\tstatus\n");
                copied.write("architecture\tpath\tbytes\tsha256\n");
                for(Map.Entry<String,Entry> item:entries.entrySet()){
                    Entry e=item.getValue();
                    File target=child(temp,item.getKey());
                    if(e.kind.equals("directory")){
                        require(target.isDirectory()||target.mkdirs(),"Cannot create directory");
                    }else if(e.kind.equals("file")){
                        copyVerified(e,target);
                        copied.write(e.arch+"\t"+e.path+"\t"+e.size+"\t"+e.detail+"\n");
                    }else{
                        require(!Files.exists(target.toPath(),LinkOption.NOFOLLOW_LINKS),"Link path unexpectedly present");
                        manifest.write(e.arch+"\t"+e.kind+"\t"+e.path+"\t"+e.detail+"\t"+(e.excludedDoc()?"excluded_documentation":"deferred")+"\n");
                    }
                }
            }
            // Ensure there are no materialized link paths, executable regular files or special files.
            try(java.util.stream.Stream<Path> walk=Files.walk(temp.toPath())){
                Iterator<Path> it=walk.iterator();
                while(it.hasNext()){
                    Path p=it.next();
                    require(!Files.isSymbolicLink(p),"Unexpected link in inert layout");
                    if(!Files.isDirectory(p,LinkOption.NOFOLLOW_LINKS)){
                        require(Files.isRegularFile(p,LinkOption.NOFOLLOW_LINKS)&&!p.toFile().canExecute(),"Unexpected executable or special file");
                    }
                }
            }
            String result="WINE 11 CANDIDATE — inert file layout only\nPLAYFORGE_WINE11_INERT_LAYOUT_OK\nRegular files copied and independently rehashed: "+files+
                    "\nVerified bytes: "+bytes+"\nDeferred links: "+links+"\nExcluded documentation links: "+excluded+
                    "\nARM64 and AMD64 separated. No links created, no executable permissions restored, no guest execution. NOT a runnable rootfs. Wine 8.0 unchanged; X11 suspended.";
            Files.write(new File(temp,"report.txt").toPath(),result.getBytes(StandardCharsets.UTF_8));
            Files.move(temp.toPath(),destination.toPath(),StandardCopyOption.ATOMIC_MOVE);moved=true;
            return result;
        }finally{
            if(!moved&&temp.exists())try(java.util.stream.Stream<Path> walk=Files.walk(temp.toPath())){
                for(Path p:walk.sorted(Comparator.reverseOrder()).toArray(Path[]::new))Files.deleteIfExists(p);
            }
        }
    }
}
