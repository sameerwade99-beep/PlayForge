package com.playforge.playforge;

import org.junit.*;
import org.junit.rules.TemporaryFolder;
import java.io.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import static org.junit.Assert.*;

public class WineInertLayoutTest {
    @Rule public TemporaryFolder tmp=new TemporaryFolder();
    private static String sha(byte[] bytes)throws Exception{
        StringBuilder s=new StringBuilder();
        for(byte b:MessageDigest.getInstance("SHA-256").digest(bytes))s.append(String.format("%02x",b&255));
        return s.toString();
    }
    private File fixture(String name,String digest,boolean doc)throws Exception{
        File root=tmp.newFolder(name);byte[] data={1,2,3};
        File f=new File(root,"arm64/a_arm64.deb/usr/lib/foo.so");
        assertTrue(f.getParentFile().mkdirs());Files.write(f.toPath(),data);
        String inventory="type\tarchive\tpath\tbytes\tsha256_or_link_target\n"+
                "file\tarm64/a_arm64.deb\tusr/lib/foo.so\t3\t"+digest+"\n"+
                "symlink_metadata\tarm64/a_arm64.deb\tusr/lib/foo-alias.so\t0\tfoo.so\n";
        if(doc)inventory+="symlink_metadata\tarm64/a_arm64.deb\tusr/share/doc/libgcc-s1\t0\tgcc-12-base\n";
        Files.write(new File(root,"inventory.tsv").toPath(),inventory.getBytes(StandardCharsets.UTF_8));
        return root;
    }
    @Test public void copiesAndRehashesWithoutMaterializingLinks()throws Exception{
        File root=fixture("source",sha(new byte[]{1,2,3}),true);
        File dest=new File(tmp.getRoot(),"layout");
        String result=WineInertLayout.copyLayout(dest,new File[]{root},1,3,1,1);
        assertTrue(result.contains("PLAYFORGE_WINE11_INERT_LAYOUT_OK"));
        File target=new File(dest,"arm64/usr/lib/foo.so");
        assertArrayEquals(new byte[]{1,2,3},Files.readAllBytes(target.toPath()));assertFalse(target.canExecute());
        assertFalse(new File(dest,"arm64/usr/lib/foo-alias.so").exists());
        assertFalse(new File(dest,"arm64/usr/share/doc/libgcc-s1").exists());
        assertTrue(new File(dest,"deferred-links.tsv").isFile());
        try{WineInertLayout.copyLayout(dest,new File[]{root},1,3,1,1);fail("Overwrote layout");}
        catch(IOException expected){assertTrue(target.exists());}
    }
    @Test public void rejectsHashMismatchWithoutPublishingPartialLayout()throws Exception{
        File root=fixture("tampered",sha(new byte[]{9,8,7}),false);
        File dest=new File(tmp.getRoot(),"layout");
        try{WineInertLayout.copyLayout(dest,new File[]{root},1,3,1,0);fail("Accepted bad hash");}
        catch(IOException expected){assertFalse(dest.exists());}
    }
    @Test public void testsHypotheticalWineModulePathWithoutHidingDirectFinding()throws Exception{
        WineVirtualLinks v=new WineVirtualLinks();
        v.add("wine","wine-wow64/lib/wine/x86_64-unix/ntdll.so","file","digest",62);
        WineLinkAudit.Elf e=new WineLinkAudit.Elf();e.machine=62;e.path="/wine-wow64/lib/wine/x86_64-unix/winevulkan.so";
        e.needed.add("ntdll.so");
        WineLinkAudit.SearchReview r=WineLinkAudit.reviewPaths(62,java.util.Collections.singletonList(e),v);
        assertEquals(0,r.matched);assertEquals(1,r.wineInternalMatched);
        assertEquals(1,r.unresolved.size());assertTrue(r.wineInternalFindings.isEmpty());
        e.path="/usr/bin/other";
        assertEquals(1,WineLinkAudit.reviewPaths(62,java.util.Collections.singletonList(e),v).wineInternalFindings.size());
    }
}
