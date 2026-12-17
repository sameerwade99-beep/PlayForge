package com.playforge.playforge;
import java.io.*;
import java.util.Arrays;
public final class SessionConfig313Test {
    static final String SHA = "a".repeat(64);
    static final String ENTRY = "Nested $ Data/Probe 'Two'.exe";
    static String row(String path) { return SHA+"  "+path+"\n"; }
    static byte[] encode(String entry,long bytes,String sha,String sums) throws IOException {
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        SessionConfig313.write(out,entry,bytes,sha,sums);
        return out.toByteArray();
    }
    static void reject(String entry,long bytes,String sha,String sums) throws IOException {
        try { encode(entry,bytes,sha,sums); }
        catch (IllegalArgumentException expected) { return; }
        throw new AssertionError("invalid config accepted");
    }
    public static void main(String[] args) throws IOException {
        long n=128L<<20;
        String sums=row(ENTRY)+row("Nested $ Data/asset.dat");
        if (!Arrays.equals(encode(ENTRY,n,SHA,sums),encode(ENTRY,n,SHA,sums))) throw new AssertionError("nondeterministic");
        reject("../probe.exe",n,SHA,row("../probe.exe"));
        reject(ENTRY,n+1,SHA,sums);
        reject(ENTRY,n,"invalid",sums);
        reject(ENTRY,n,SHA,row("wrong.exe"));
        reject(ENTRY,n,SHA,sums+row(ENTRY.toUpperCase(java.util.Locale.ROOT)));
        reject(ENTRY,n,SHA,sums+row("Nested $ Data"));
        reject(ENTRY,n,SHA,sums+row("bad\\file"));
        reject(ENTRY,n,SHA,sums+row("/absolute"));
        System.out.println("PF313B_JAVA_CONFIG_VALIDATION_OK");
    }
}
