package com.playforge.playforge;

import org.junit.Test;
import org.junit.Rule;
import org.junit.rules.TemporaryFolder;
import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.security.MessageDigest;
import java.util.Locale;
import static org.junit.Assert.*;

public class WineVersionWorkspaceTest {
    @Rule public TemporaryFolder temp=new TemporaryFolder();
    private String sha(byte[] b)throws Exception{
        StringBuilder out=new StringBuilder();
        for(byte x:MessageDigest.getInstance("SHA-256").digest(b))out.append(String.format(Locale.ROOT,"%02x",x&255));
        return out.toString();
    }
    @Test public void dataCopyKeepsSourceInertAndRejectsTamper()throws Exception{
        File from=temp.newFile("source.dll");
        byte[] bytes={77,90,1,2,3};
        Files.write(from.toPath(),bytes);
        assertTrue(from.setExecutable(false,false));
        File to=new File(temp.getRoot(),"guest/lib/ntdll.dll");
        WineVersionWorkspace.copyVerified(from,to,sha(bytes),bytes.length,false);
        assertArrayEquals(bytes,Files.readAllBytes(to.toPath()));
        assertFalse(to.canExecute());
        assertFalse(from.canExecute());
        Files.write(from.toPath(),new byte[]{77,90,1,2,4});
        File bad=new File(temp.getRoot(),"bad.dll");
        try{
            WineVersionWorkspace.copyVerified(from,bad,sha(bytes),bytes.length,false);
            fail("tampered source accepted");
        }catch(IOException expected){assertFalse(bad.exists());}
    }
    @Test public void selectsRuntimeNotDevelopmentFiles(){
        assertTrue(WineVersionWorkspace.prefixRuntimePath("wine-wow64/lib/wine/x86_64-windows/ntdll.dll"));
        assertTrue(WineVersionWorkspace.prefixRuntimePath("wine-wow64/lib/wine/i386-windows/cmd.exe"));
        assertTrue(WineVersionWorkspace.prefixRuntimePath("wine-wow64/share/wine/wine.inf"));
        assertFalse(WineVersionWorkspace.prefixRuntimePath("wine-wow64/include/windows.h"));
        assertFalse(WineVersionWorkspace.prefixRuntimePath("wine-wow64/lib/wine/x86_64-windows/libfoo.a"));
        assertFalse(WineVersionWorkspace.prefixRuntimePath("usr/bin/bash"));
    }
    @Test public void virtualDirectoryAliasesAndFileAliasesAreDistinct()throws Exception{
        WineVirtualLinks graph=new WineVirtualLinks();
        graph.add("wine","wine-wow64/lib/wine","directory","",0);
        graph.add("wine","wine-wow64/lib/wine/ntdll.dll","file","abc",62);
        graph.add("wine","wine-wow64/lib/alias","symlink_metadata","wine",0);
        assertTrue(graph.directoryAt(62,"/wine-wow64/lib/alias"));
        assertFalse(graph.directoryAt(62,"/wine-wow64/lib/alias/ntdll.dll"));
        assertEquals("abc",graph.elfDigestAt(62,"/wine-wow64/lib/alias/ntdll.dll"));
        assertFalse(graph.directoryAt(62,"/missing"));
    }
}
