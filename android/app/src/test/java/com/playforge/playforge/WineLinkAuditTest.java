package com.playforge.playforge;

import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.security.MessageDigest;
import org.junit.*;
import org.junit.rules.TemporaryFolder;
import static org.junit.Assert.*;

public class WineLinkAuditTest {
    @Rule public TemporaryFolder tmp=new TemporaryFolder();
    private static byte[] elf(int machine) {
        ByteBuffer b=ByteBuffer.allocate(512).order(ByteOrder.LITTLE_ENDIAN);
        b.put(new byte[]{0x7f,'E','L','F',2,1,1});
        b.putShort(18,(short)machine);b.putLong(32,64);b.putShort(54,(short)56);b.putShort(56,(short)2);
        b.putInt(64,1);b.putLong(64+16,0x1000);b.putLong(64+32,512);
        b.putInt(120,2);b.putLong(120+8,192);b.putLong(120+32,80);
        b.putLong(192,1);b.putLong(200,1);
        b.putLong(208,5);b.putLong(216,0x1000+320);
        b.putLong(224,10);b.putLong(232,32);
        b.putLong(240,14);b.putLong(248,12);
        b.position(320);b.put("\0libneed.so\0libself.so\0".getBytes(java.nio.charset.StandardCharsets.US_ASCII));
        return b.array();
    }
    @Test public void parsesDependenciesAndSoname() throws Exception {
        File f=tmp.newFile();Files.write(f.toPath(),elf(62));
        WineLinkAudit.Elf e=WineLinkAudit.inspect(f);
        assertEquals(62,e.machine);assertTrue(e.needed.contains("libneed.so"));assertEquals("libself.so",e.soname);
    }
    @Test public void rejectsOutOfBoundsSegment() throws Exception {
        byte[] b=elf(183);ByteBuffer.wrap(b).order(ByteOrder.LITTLE_ENDIAN).putLong(128,99999);
        File f=tmp.newFile();Files.write(f.toPath(),b);
        try{WineLinkAudit.inspect(f);fail("Accepted invalid segment");}catch(IOException expected){}
    }
    private static String sha(byte[] b) throws Exception {
        StringBuilder out=new StringBuilder();
        for(byte x:MessageDigest.getInstance("SHA-256").digest(b))out.append(String.format("%02x",x&255));
        return out.toString();
    }
    @Test public void rehashesAndSeparatesArchitecturesAndRejectsTampering() throws Exception {
        File root=tmp.newFolder("quarantine");
        StringBuilder inventory=new StringBuilder("type\tarchive\tpath\tbytes\tsha256_or_link_target\n");
        for(String group:new String[]{"arm64/p_arm64.deb","wine"}){
            byte[] data=elf(group.equals("wine")?62:183);
            File f=new File(root,group+"/libself.so");assertTrue(f.getParentFile().mkdirs());
            Files.write(f.toPath(),data);
            inventory.append("file\t").append(group).append("\tlibself.so\t").append(data.length).append("\t").append(sha(data)).append("\n");
        }
        inventory.append("symlink_metadata\twine\talias.so\t0\tlibself.so\n");
        inventory.append("symlink_metadata\twine\tlibneed.so\t0\tlibself.so\n");
        Files.write(new File(root,"inventory.tsv").toPath(),inventory.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));
        String report=WineLinkAudit.review(root);
        assertTrue(report.contains("PLAYFORGE_WINE11_LINK_AUDIT_OK"));
        assertTrue(report.contains("Regular files rehashed: 2"));
        assertTrue(report.contains("unmatched names: 1"));
        assertTrue(report.contains("PLAYFORGE_WINE11_VIRTUAL_LINKS_OK"));
        assertTrue(report.contains("Names matched via virtual links: 1 [libneed.so]"));
        assertTrue(report.contains("Still unmatched names: 0 []"));
        assertTrue(report.contains("Still unmatched names: 1 [libneed.so]"));
        assertFalse(new File(root,"wine/alias.so").exists());
        byte[] changed=elf(62);changed[500]=1;
        Files.write(new File(root,"wine/libself.so").toPath(),changed);
        try{WineLinkAudit.review(root);fail("Accepted changed file");}catch(IOException expected){assertTrue(expected.getMessage().contains("SHA256 mismatch"));}
    }
}
