package com.playforge.playforge;

import org.junit.Test;
import org.junit.Rule;
import org.junit.rules.TemporaryFolder;
import java.io.*;
import java.nio.file.Files;
import java.util.*;
import java.util.zip.*;
import static org.junit.Assert.*;

public class NativePrefixStagingTest {
    @Rule public TemporaryFolder temp = new TemporaryFolder();
    private static final String SHA = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";
    private Map<String,NativePrefixStaging.Pin> pins(String name) {
        return Collections.singletonMap(name,new NativePrefixStaging.Pin(3,SHA));
    }
    private File archive(String name, String content) throws Exception {
        File f=temp.newFile();
        try(ZipOutputStream z=new ZipOutputStream(new FileOutputStream(f))) {
            for(String n:new String[]{name,"manifest.jsonl","README.txt"}) {
                z.putNextEntry(new ZipEntry(n));
                z.write((n.equals(name)?content:"metadata").getBytes("UTF-8"));
                z.closeEntry();
            }
        }
        return f;
    }
    @Test public void stageAndReverifyWithoutOverwrite() throws Exception {
        String name="aarch64-windows/test.dll";
        File dest=new File(temp.getRoot(),"stage");
        File zip=archive(name,"abc");
        assertTrue(NativePrefixStaging.stage(zip,dest,pins(name)));
        assertFalse(NativePrefixStaging.stage(zip,dest,pins(name)));
        File file=new File(dest,name);
        assertFalse(file.canExecute());
        assertArrayEquals("abc".getBytes("UTF-8"),Files.readAllBytes(file.toPath()));
        Files.write(file.toPath(),"bad".getBytes("UTF-8"));
        try { NativePrefixStaging.stage(zip,dest,pins(name)); fail(); } catch(IOException expected) {}
        assertArrayEquals("bad".getBytes("UTF-8"),Files.readAllBytes(file.toPath()));
    }
    @Test public void rejectsTamperingAndCleansPartial() throws Exception {
        String name="aarch64-windows/test.dll";
        File dest=new File(temp.getRoot(),"stage");
        try { NativePrefixStaging.stage(archive(name,"bad"),dest,pins(name)); fail(); } catch(IOException expected) {}
        assertFalse(dest.exists());
        assertEquals(0,Objects.requireNonNull(temp.getRoot().listFiles((d,n)->n.startsWith("native-stage-"))).length);
    }
    @Test public void rejectsTraversal() throws Exception {
        String name="aarch64-windows/../outside.dll";
        File dest=new File(temp.getRoot(),"stage");
        try { NativePrefixStaging.stage(archive(name,"abc"),dest,pins(name)); fail(); } catch(IOException expected) {}
        assertFalse(dest.exists());
        assertFalse(new File(temp.getRoot(),"outside.dll").exists());
    }
    @Test public void rejectsExtraFile() throws Exception {
        String name="aarch64-windows/test.dll";
        File dest=new File(temp.getRoot(),"stage");
        NativePrefixStaging.stage(archive(name,"abc"),dest,pins(name));
        Files.write(new File(dest,"extra").toPath(),new byte[]{1});
        try { NativePrefixStaging.verify(dest,pins(name)); fail(); } catch(IOException expected) {}
    }
}
