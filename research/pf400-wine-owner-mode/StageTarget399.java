package com.playforge.diagnostics.wine399;
import java.io.*;
import java.nio.file.*;
import java.util.*;
final class StageTarget399 {
    static final Set<String> ALLOWED=Collections.unmodifiableSet(new HashSet<String>(Arrays.asList(
        "wine-wow64/bin/wine","wine-wow64/bin/wineserver","wine-wow64/lib/wine/x86_64-unix/wine",
        "wine-wow64/lib/wine/x86_64-unix/ntdll.so","guest-libs/libunwind.so.8","guest-libs/liblzma.so.5")));
    static int requiredMode(String name)throws IOException{
        if(!ALLOWED.contains(name))throw new IOException("asset target scope");
        return name.equals("wine-wow64/bin/wine")||name.equals("wine-wow64/bin/wineserver")||name.equals("wine-wow64/lib/wine/x86_64-unix/wine")?0700:0600;
    }
    static boolean modeMatches(String name,int actual,boolean owner,boolean regular)throws IOException{
        return owner&&regular&&(actual&07777)==requiredMode(name);
    }
    static File checkedTarget(File root,String name)throws IOException{
        if(!ALLOWED.contains(name)||!root.isDirectory()||!root.getCanonicalFile().equals(root.getAbsoluteFile()))throw new IOException("asset target scope");
        File f=new File(root,name),dir=f.getParentFile();
        if(!dir.isDirectory()||!dir.getCanonicalFile().equals(dir.getAbsoluteFile())||!f.getCanonicalFile().equals(f.getAbsoluteFile())||
           Files.exists(f.toPath(),LinkOption.NOFOLLOW_LINKS))throw new IOException("asset target identity");
        return f;
    }
}
