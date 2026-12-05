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

    private void appendElf(File root,StringBuilder inventory,String group,String name,int machine) throws Exception {
        byte[] data=elf(machine);
        File f=new File(root,group+"/"+name);
        if(!f.getParentFile().isDirectory())assertTrue(f.getParentFile().mkdirs());
        Files.write(f.toPath(),data);
        inventory.append("file\t").append(group).append("\t").append(name).append("\t").append(data.length).append("\t").append(sha(data)).append("\n");
    }
    @Test public void combinedAuditFindsProvidersInSeparateQuarantines() throws Exception {
        String header="type\tarchive\tpath\tbytes\tsha256_or_link_target\n";
        File original=tmp.newFolder("original"),arm=tmp.newFolder("arm"),amd=tmp.newFolder("amd");
        StringBuilder o=new StringBuilder(header),a=new StringBuilder(header),x=new StringBuilder(header);
        appendElf(original,o,"arm64/p_arm64.deb","libself.so",183);
        appendElf(original,o,"wine","libself.so",62);
        appendElf(arm,a,"arm64/s_arm64.deb","libneed.so",183);
        appendElf(amd,x,"amd64/s_amd64.deb","libneed.so",62);
        for(Object[] pair:new Object[][]{{original,o},{arm,a},{amd,x}}){
            Files.write(new File((File)pair[0],"inventory.tsv").toPath(),pair[1].toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));
        }
        assertTrue(WineLinkAudit.review(original,arm,amd).contains("PLAYFORGE_WINE11_COMBINED_NAMES_OK"));
        assertFalse(new File(original,"arm64/s_arm64.deb").exists());
    }

    private static byte[] versionedElf(int machine) {
        ByteBuffer b=ByteBuffer.allocate(1024).order(ByteOrder.LITTLE_ENDIAN);
        b.put(elf(machine));
        b.putLong(64+32,1024);
        b.putLong(120+32,144);
        long[][] tags={{1,1},{5,0x1000+400},{10,64},{14,12},
                {0x6ffffffcL,0x1000+512},{0x6ffffffdL,1},
                {0x6ffffffeL,0x1000+600},{0x6fffffffL,1},{0,0}};
        b.position(192);
        for(long[] tag:tags){b.putLong(tag[0]);b.putLong(tag[1]);}
        b.position(400);
        b.put("\0libneed.so\0libself.so\0GLIBC_2.36\0GLIBC_2.34\0".getBytes(java.nio.charset.StandardCharsets.US_ASCII));
        b.putShort(512,(short)1);b.putShort(518,(short)1);b.putInt(524,20);
        b.putInt(532,23);
        b.putShort(600,(short)1);b.putShort(602,(short)1);
        b.putInt(604,1);b.putInt(608,16);b.putInt(624,34);
        return b.array();
    }
    @Test public void parsesGnuVersionTablesAndRejectsInvalidOffsets() throws Exception {
        File f=tmp.newFile();byte[] data=versionedElf(62);Files.write(f.toPath(),data);
        WineLinkAudit.Elf e=WineLinkAudit.inspect(f);
        assertTrue(e.definitions.contains("GLIBC_2.36"));
        assertTrue(e.versionNeeds.get("libneed.so").contains("GLIBC_2.34"));
        ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN).putInt(608,999999);
        Files.write(f.toPath(),data);
        try{WineLinkAudit.inspect(f);fail("Accepted unmapped version record");}catch(IOException expected){}
    }
    @Test public void requiresOneProviderAndReportsAmbiguityAndNumericMaximum() {
        WineLinkAudit.Elf e=new WineLinkAudit.Elf(),a=new WineLinkAudit.Elf(),b=new WineLinkAudit.Elf();
        e.versionNeeds.put("libc.so.6",new java.util.TreeSet<>(java.util.Arrays.asList("GLIBC_2.9","GLIBC_2.36")));
        a.definitions.add("GLIBC_2.9");a.digest="a";
        b.definitions.add("GLIBC_2.36");b.digest="b";
        java.util.Map<String,java.util.List<WineLinkAudit.Elf>> providers=new java.util.HashMap<>();
        providers.put("libc.so.6",java.util.Arrays.asList(a,b));
        WineLinkAudit.VersionResult r=WineLinkAudit.compareVersions(java.util.Collections.singletonList(e),providers);
        assertEquals(2,r.checks);assertEquals("GLIBC_2.36",r.maxGlibc);
        assertTrue(r.missing.contains("libc.so.6 : no single provider covers the version set"));
        assertTrue(r.ambiguous.contains("libc.so.6"));
        a.definitions.add("GLIBC_2.36");providers.put("libc.so.6",java.util.Collections.singletonList(a));
        r=WineLinkAudit.compareVersions(java.util.Collections.singletonList(e),providers);
        assertTrue(r.missing.isEmpty());assertTrue(r.ambiguous.isEmpty());
    }
    @Test public void parsesRealLinuxVersionMetadataWhenAvailable() throws Exception {
        File executable=new File("/bin/true"),libc=new File("/lib/x86_64-linux-gnu/libc.so.6");
        Assume.assumeTrue(executable.isFile()&&libc.isFile());
        WineLinkAudit.Elf e=WineLinkAudit.inspect(executable),p=WineLinkAudit.inspect(libc);
        assertTrue(e.versionNeeds.containsKey("libc.so.6"));
        assertTrue(p.definitions.contains("GLIBC_2.2.5"));
        assertTrue(p.definitions.containsAll(e.versionNeeds.get("libc.so.6")));
    }
}
