package com.playforge.diagnostics.box396;
import java.io.*;
import java.nio.file.*;
import java.util.*;
public final class StageTarget397Test {
    interface Attempt{void run()throws Exception;}
    private static void mustReject(Attempt a)throws Exception{try{a.run();}catch(IOException expected){return;}throw new AssertionError("unexpected target accepted");}
    private static void require(boolean b){if(!b)throw new AssertionError();}
    public static void main(String[] args)throws Exception{
        Path base=Files.createTempDirectory("pf397-host-test-");
        try{
            Path cache=Files.createDirectory(base.resolve("cache-real"));
            Path alias=Files.createSymbolicLink(base.resolve("cache-alias"),cache);
            File ws=StageTarget397.freshWorkspace(alias.toFile());
            require(ws.getParentFile().equals(cache.toFile().getCanonicalFile()));
            require(ws.getAbsoluteFile().equals(ws.getCanonicalFile()));
            try(OutputStream o=StageTarget397.openNew(ws,"bench.elf")){o.write(new byte[]{1,2,3});}
            require(Arrays.equals(Files.readAllBytes(ws.toPath().resolve("bench.elf")),new byte[]{1,2,3}));
            mustReject(()->StageTarget397.openNew(ws,"bench.elf"));
            require(Arrays.equals(Files.readAllBytes(ws.toPath().resolve("bench.elf")),new byte[]{1,2,3}));
            mustReject(()->StageTarget397.openNew(ws,"../bench.elf"));
            mustReject(()->StageTarget397.openNew(ws,"/etc/passwd"));
            mustReject(()->StageTarget397.openNew(ws,"other.elf"));
            Path outside=Files.write(base.resolve("outside"),new byte[]{9,8});
            Files.createSymbolicLink(ws.toPath().resolve("pf396-dynamic.elf"),outside);
            mustReject(()->StageTarget397.openNew(ws,"pf396-dynamic.elf"));
            require(Arrays.equals(Files.readAllBytes(outside),new byte[]{9,8}));
            Files.createSymbolicLink(ws.toPath().resolve("libpf396_fixture.so"),base.resolve("missing"));
            mustReject(()->StageTarget397.openNew(ws,"libpf396_fixture.so"));
            require(!Files.exists(base.resolve("missing")));
            Path badAlias=Files.createSymbolicLink(cache.resolve("workspace-alias"),ws.toPath());
            mustReject(()->StageTarget397.openNew(badAlias.toFile(),"bench.elf"));
            File ws2=StageTarget397.freshWorkspace(cache.toFile());require(!ws.equals(ws2));
            try(OutputStream o=StageTarget397.openNew(ws2,"pf396-dynamic.elf")){o.write(4);}
            try(OutputStream o=StageTarget397.openNew(ws2,"libpf396_fixture.so")){o.write(5);}
            require(Files.readAllBytes(ws2.toPath().resolve("pf396-dynamic.elf"))[0]==4);
            require(Files.readAllBytes(ws2.toPath().resolve("libpf396_fixture.so"))[0]==5);
            System.out.println("PF397_STAGE_TRUSTED_CACHE_ALIAS_CANONICAL_CHILD_OK");
            System.out.println("PF397_STAGE_FIXED_ALLOWLIST_NO_TRAVERSAL_OVERWRITE_OR_SYMLINK_OK");
            System.out.println("PF397_STAGE_ATOMIC_FRESH_TARGETS_OK");
        }finally{try(java.util.stream.Stream<Path> s=Files.walk(base)){for(Path p:s.sorted(Comparator.reverseOrder()).toArray(Path[]::new))Files.deleteIfExists(p);}}
    }
}
