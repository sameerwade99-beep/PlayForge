package com.playforge.diagnostics.wine399;
import java.io.*;import java.nio.file.*;
public final class StageTarget399Test {
    static void reject(File root,String name)throws Exception{
        boolean rejected=false;try{StageTarget399.checkedTarget(root,name);}catch(IOException expected){rejected=true;}
        if(!rejected)throw new AssertionError(name);
    }
    public static void main(String[] args)throws Exception{
        File base=Files.createTempDirectory("pf399-stage-").toFile().getCanonicalFile();
        try{
            for(String name:StageTarget399.ALLOWED){File f=new File(base,name);Files.createDirectories(f.getParentFile().toPath());if(!StageTarget399.checkedTarget(base,name).equals(f))throw new AssertionError(name);}
            reject(base,"../outside");reject(base,"wine-wow64/bin/../bin/wine");reject(base,"/etc/passwd");reject(base,"guest-libs/extra.so");
            File real=new File(base,"wine-wow64/bin/wine");Files.write(real.toPath(),new byte[]{1},StandardOpenOption.CREATE_NEW);reject(base,"wine-wow64/bin/wine");
            Files.delete(real.toPath());Files.createSymbolicLink(real.toPath(),new File(base,"missing").toPath());reject(base,"wine-wow64/bin/wine");
            File gl=new File(base,"guest-libs");Files.delete(gl.toPath());Files.createSymbolicLink(gl.toPath(),new File(base,"wine-wow64/bin").toPath());reject(base,"guest-libs/libunwind.so.8");
            System.out.println("PF399_STAGE_EXACT_FRESH_AND_NEGATIVE_SCOPE_OK");
        }finally{try(java.util.stream.Stream<Path> st=Files.walk(base.toPath())){for(Path p:(Iterable<Path>)st.sorted(java.util.Comparator.reverseOrder())::iterator)Files.deleteIfExists(p);}}
    }
}
