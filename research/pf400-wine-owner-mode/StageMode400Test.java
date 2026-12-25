package com.playforge.diagnostics.wine399;
import java.io.*;import java.nio.file.*;import java.nio.file.attribute.*;
public final class StageMode400Test {
    static void reject(File root,String name)throws Exception{
        boolean rejected=false;try{StageTarget399.checkedTarget(root,name);}catch(IOException expected){rejected=true;}
        if(!rejected)throw new AssertionError(name);
    }
    public static void main(String[] args)throws Exception{
        File base=Files.createTempDirectory("pf400-mode-").toFile().getCanonicalFile();
        try{
            int exec=0,readonly=0;
            for(String name:StageTarget399.ALLOWED){
                File f=new File(base,name);Files.createDirectories(f.getParentFile().toPath());
                if(!StageTarget399.checkedTarget(base,name).equals(f))throw new AssertionError(name);
                Files.write(f.toPath(),new byte[]{1},StandardOpenOption.CREATE_NEW);
                int mode=StageTarget399.requiredMode(name);
                String flags=mode==0700?"rwx------":"rw-------";
                Files.setPosixFilePermissions(f.toPath(),PosixFilePermissions.fromString(flags));
                if(!PosixFilePermissions.toString(Files.getPosixFilePermissions(f.toPath(),LinkOption.NOFOLLOW_LINKS)).equals(flags))throw new AssertionError(name);
                boolean expected=name.endsWith("/wine")||name.endsWith("/wineserver");
                if((mode==0700)!=expected)throw new AssertionError(name);
                if(!StageTarget399.modeMatches(name,mode,true,true)||StageTarget399.modeMatches(name,mode^0100,true,true)||StageTarget399.modeMatches(name,mode|0001,true,true)||StageTarget399.modeMatches(name,mode,false,true)||StageTarget399.modeMatches(name,mode,true,false))throw new AssertionError("mode validation "+name);
                if(expected)exec++;else readonly++;
                reject(base,name);
            }
            if(exec!=3||readonly!=3)throw new AssertionError("mode cardinality");
            reject(base,"../outside");reject(base,"/etc/passwd");reject(base,"guest-libs/extra.so");
            boolean rejected=false;try{StageTarget399.requiredMode("guest-libs/extra.so");}catch(IOException expected){rejected=true;}
            if(!rejected)throw new AssertionError("unreviewed mode");
            File real=new File(base,"wine-wow64/bin/wine");Files.delete(real.toPath());Files.createSymbolicLink(real.toPath(),new File(base,"missing").toPath());reject(base,"wine-wow64/bin/wine");
            System.out.println("PF400_EXACT_3_OWNER_EXEC_3_DATA_MODE_AND_DENIAL_CONTROLS_OK");
        }finally{try(java.util.stream.Stream<Path> st=Files.walk(base.toPath())){for(Path p:(Iterable<Path>)st.sorted(java.util.Comparator.reverseOrder())::iterator)Files.deleteIfExists(p);}}
    }
}
