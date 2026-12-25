package com.playforge.diagnostics.wine404;
import java.io.*;import java.nio.file.*;
public final class StageTarget404Test {
    interface Try{void run()throws Exception;}
    static void reject(Try f)throws Exception{boolean b=false;try{f.run();}catch(IOException e){b=true;}if(!b)throw new AssertionError("unexpected accepted path");}
    public static void main(String[] args)throws Exception{
        File root=Files.createTempDirectory("pf404-stage").toFile().getCanonicalFile();
        try{
            String name="wine-wow64/bin/wine";File q=new File(root,name);Files.createDirectories(q.getParentFile().toPath());
            if(!StageTarget404.checkedTarget(root,name).equals(q)||StageTarget404.modeFor(name)!=0700)throw new AssertionError();
            if(StageTarget404.modeFor("wine-wow64/lib/wine/x86_64-unix/ntdll.so")!=0600||StageTarget404.modeFor("prefix/drive_c/pf401.exe")!=0600)throw new AssertionError();
            for(String n:new String[]{"../outside","/etc/passwd","prefix/../guest-libs/x","guest-libs//x","prefix/dosdevices/z:","prefix\\evil","prefix/a/../../outside","unknown/a"})reject(()->StageTarget404.modeFor(n));
            Files.write(q.toPath(),new byte[]{1},StandardOpenOption.CREATE_NEW);reject(()->StageTarget404.checkedTarget(root,name));
            Files.delete(q.toPath());Files.createSymbolicLink(q.toPath(),root.toPath().resolve("missing"));reject(()->StageTarget404.checkedTarget(root,name));
            Files.delete(q.toPath());Files.delete(q.getParentFile().toPath());Files.createSymbolicLink(q.getParentFile().toPath(),root.toPath());reject(()->StageTarget404.checkedTarget(root,name));
            System.out.println("PF404_STAGING_EXACT_MODE_AND_FRESH_PATH_NEGATIVES_OK");
        }finally{try(java.util.stream.Stream<Path>s=Files.walk(root.toPath())){for(Path p:(Iterable<Path>)s.sorted(java.util.Comparator.reverseOrder())::iterator)Files.deleteIfExists(p);}}
    }
}
