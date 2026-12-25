package com.playforge.diagnostics.box396;

import java.io.*;
import java.nio.file.*;
import java.util.*;
/** Only trusted framework cache roots are canonicalized. Never follow an asset target. */
final class StageTarget397 {
    private static final Set<String> NAMES=Collections.unmodifiableSet(new HashSet<>(Arrays.asList("bench.elf","pf396-dynamic.elf","libpf396_fixture.so")));
    static File freshWorkspace(File trustedCache)throws IOException{
        File root=trustedCache.getCanonicalFile();
        if(!root.isAbsolute()||!Files.isDirectory(root.toPath(),LinkOption.NOFOLLOW_LINKS))throw new IOException("trusted cache root rejected");
        Path p=Files.createTempDirectory(root.toPath(),"pf397-fixed-");
        File f=p.toFile();
        if(!f.getCanonicalFile().equals(f.getAbsoluteFile())||!root.equals(f.getParentFile())||!Files.isDirectory(p,LinkOption.NOFOLLOW_LINKS)){
            Files.deleteIfExists(p);throw new IOException("fresh private workspace rejected");
        }
        return f;
    }
    static File target(File dir,String name)throws IOException{
        if(!NAMES.contains(name))throw new IOException("fixed asset name rejected");
        if(!dir.getCanonicalFile().equals(dir.getAbsoluteFile())||!Files.isDirectory(dir.toPath(),LinkOption.NOFOLLOW_LINKS))throw new IOException("private workspace identity rejected");
        File f=new File(dir,name);
        if(!f.getAbsoluteFile().getParentFile().equals(dir)||!f.getCanonicalFile().equals(f.getAbsoluteFile()))throw new IOException("asset target redirected");
        if(Files.exists(f.toPath(),LinkOption.NOFOLLOW_LINKS))throw new IOException("asset target already exists");
        return f;
    }
    static OutputStream openNew(File dir,String name)throws IOException{
        File f=target(dir,name);
        // CREATE_NEW is atomic; a competing file or symlink never gets overwritten.
        return Files.newOutputStream(f.toPath(),StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE,LinkOption.NOFOLLOW_LINKS);
    }
}
