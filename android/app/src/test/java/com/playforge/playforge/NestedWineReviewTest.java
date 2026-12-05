package com.playforge.playforge;

import java.io.*;
import java.nio.file.Files;
import java.util.zip.GZIPOutputStream;
import org.apache.commons.compress.archivers.tar.*;
import org.apache.commons.compress.archivers.ar.*;
import org.junit.*;
import org.junit.rules.TemporaryFolder;
import static org.junit.Assert.*;

public class NestedWineReviewTest {
    @Rule public TemporaryFolder tmp = new TemporaryFolder();

    @Test public void rejectsTraversalAndAbsolutePaths() throws Exception {
        for(String s:new String[]{"../escape","a/../escape","/absolute","a\\escape","a//b","a/\tfile"}) {
            try { NestedWineReview.safePath(s); fail("Accepted "+s); }
            catch(IOException expected) {}
        }
        assertEquals("usr/lib/a.so",NestedWineReview.safePath("./usr/lib/a.so"));
    }

    private static byte[] elf(int machine) {
        byte[] h=new byte[64];h[0]=0x7f;h[1]='E';h[2]='L';h[3]='F';h[4]=2;h[5]=1;
        h[18]=(byte)machine;h[19]=(byte)(machine>>8);return h;
    }

    private static byte[] pe(int machine) {
        byte[] h=new byte[128];h[0]='M';h[1]='Z';h[60]=64;h[64]='P';h[65]='E';
        h[68]=(byte)machine;h[69]=(byte)(machine>>8);return h;
    }

    @Test public void detectsElfArchitecture() throws Exception {
        assertEquals(183,NestedWineReview.elfMachine(elf(183),64));
        assertEquals(62,NestedWineReview.elfMachine(elf(62),64));
        assertEquals(0,NestedWineReview.elfMachine(pe(0x8664),128));
    }

    private static void entry(TarArchiveOutputStream t,String name,byte[] bytes) throws IOException {
        TarArchiveEntry e=new TarArchiveEntry(name);
        e.setSize(bytes.length); e.setMode(0755);
        t.putArchiveEntry(e);t.write(bytes);t.closeArchiveEntry();
    }

    private static byte[] payload(int machine,boolean wine) throws IOException {
        ByteArrayOutputStream bytes=new ByteArrayOutputStream();
        try(TarArchiveOutputStream t=new TarArchiveOutputStream(new GZIPOutputStream(bytes))) {
            if(wine) {
                entry(t,"wine-wow64/bin/wine",elf(62));
                entry(t,"wine-wow64/32.dll",pe(0x14c));
                entry(t,"wine-wow64/64.dll",pe(0x8664));
                TarArchiveEntry link=new TarArchiveEntry("wine-wow64/link",TarConstants.LF_SYMLINK);
                link.setLinkName("/outside");t.putArchiveEntry(link);t.closeArchiveEntry();
            } else entry(t,"./usr/lib/example.so",elf(machine));
            t.finish();
        }
        return bytes.toByteArray();
    }

    private static void arEntry(ArArchiveOutputStream ar,String name,byte[] b) throws IOException {
        ar.putArchiveEntry(new ArArchiveEntry(name,b.length));ar.write(b);ar.closeArchiveEntry();
    }

    @Test public void stagesRegularFilesWithoutCreatingLinksOrExecutingPackages() throws Exception {
        File base=tmp.newFolder("components");
        File wine=new File(base,"wine");assertTrue(wine.mkdir());
        Files.write(new File(wine,"wine-bookworm.tar.gz").toPath(),payload(62,true));
        for(String arch:new String[]{"arm64","amd64"}) {
            File d=new File(base,"libraries/"+arch+"/debs");assertTrue(d.mkdirs());
            byte[] p=payload(arch.equals("arm64")?183:62,false);
            for(int i=0;i<(arch.equals("arm64")?93:95);i++) {
                try(ArArchiveOutputStream ar=new ArArchiveOutputStream(new FileOutputStream(new File(d,"p"+i+"_"+arch+".deb")))) {
                    arEntry(ar,"debian-binary",new byte[]{'2','.','0','\n'});
                    arEntry(ar,"data.tar.gz",p);
                }
            }
        }
        File dest=new File(base.getParentFile(),"quarantine");
        String result=NestedWineReview.stage(base,dest);
        assertTrue(result.contains("PLAYFORGE_WINE11_NESTED_OK"));
        assertTrue(result.contains("Debian packages reviewed: 188"));
        assertTrue(result.contains("Links recorded only: 1"));
        assertFalse(Files.exists(new File(dest,"wine/wine-wow64/link").toPath(),java.nio.file.LinkOption.NOFOLLOW_LINKS));
        assertFalse(new File(dest,"wine/wine-wow64/bin/wine").canExecute());
        assertTrue(new File(dest,"inventory.tsv").isFile());
        try {NestedWineReview.stage(base,dest);fail("Overwrote quarantine");} catch(IOException expected){}
    }

    @Test public void stagesPinnedSupplementAndRejectsIncorrectDigest() throws Exception {
        File deb=tmp.newFile("sample_arm64.deb");
        try(ArArchiveOutputStream ar=new ArArchiveOutputStream(new FileOutputStream(deb))){
            arEntry(ar,"debian-binary",new byte[]{'2','.','0','\n'});
            arEntry(ar,"data.tar.gz",payload(183,false));
        }
        File zip=tmp.newFile("supplement.zip");
        try(java.util.zip.ZipOutputStream out=new java.util.zip.ZipOutputStream(new FileOutputStream(zip))){
            out.putNextEntry(new java.util.zip.ZipEntry("debs/sample_arm64.deb"));
            Files.copy(deb.toPath(),out);out.closeEntry();
        }
        StringBuilder sha=new StringBuilder();
        for(byte b:java.security.MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(zip.toPath())))sha.append(String.format("%02x",b&255));
        File dest=new File(zip.getParentFile(),"supplement-quarantine");
        try{NestedWineReview.stageSupplement(zip,dest,"arm64",zip.length(),"wrong",1);fail("Accepted incorrect hash");}
        catch(IOException expected){assertFalse(dest.exists());}
        String report=NestedWineReview.stageSupplement(zip,dest,"arm64",zip.length(),sha.toString(),1);
        assertTrue(report.contains("PLAYFORGE_WINE11_BASE_SUPPLEMENT_OK"));
        assertTrue(report.contains("Packages reviewed: 1"));
        File file=new File(dest,"arm64/sample_arm64.deb/usr/lib/example.so");
        assertTrue(file.isFile());assertFalse(file.canExecute());
        assertTrue(new File(dest,"inventory.tsv").isFile());
        try{NestedWineReview.stageSupplement(zip,dest,"arm64",zip.length(),sha.toString(),1);fail("Overwrote existing supplement");}
        catch(IOException expected){assertTrue(file.isFile());}
    }
}
