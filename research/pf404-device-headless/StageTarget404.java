package com.playforge.diagnostics.wine404;
import java.io.*;import java.nio.file.*;import java.util.*;
final class StageTarget404 {
    private static final Set<String> EXEC=Collections.unmodifiableSet(new HashSet<>(Arrays.asList(
        "wine-wow64/bin/wine","wine-wow64/bin/wineserver","wine-wow64/lib/wine/x86_64-unix/wine","wine-wow64/lib/wine/x86_64-unix/wine-preloader")));
    static String[] parts(String n)throws IOException{
        if(n==null||n.isEmpty()||n.length()>512||n.startsWith("/")||n.endsWith("/")||n.contains("\\"))throw new IOException("path");
        String[] a=n.split("/",-1);if(a.length>20)throw new IOException("depth");
        for(String x:a)if(x.isEmpty()||x.equals(".")||x.equals("..")||!x.matches("[A-Za-z0-9._ +()\\-]+"))throw new IOException("component");
        return a;
    }
    static int modeFor(String n)throws IOException{
        parts(n);if(!n.startsWith("wine-wow64/")&&!n.startsWith("prefix/")&&!n.startsWith("guest-libs/"))throw new IOException("scope");
        return EXEC.contains(n)?0700:0600;
    }
    static File checkedTarget(File root,String n)throws IOException{
        modeFor(n);if(!root.isDirectory()||!root.getCanonicalFile().equals(root.getAbsoluteFile()))throw new IOException("root");
        File p=new File(root,n);File dir=p.getParentFile();
        if(!dir.isDirectory()||!dir.getCanonicalFile().equals(dir.getAbsoluteFile())||!p.getCanonicalFile().equals(p.getAbsoluteFile())||Files.exists(p.toPath(),LinkOption.NOFOLLOW_LINKS))throw new IOException("target");
        return p;
    }
}
