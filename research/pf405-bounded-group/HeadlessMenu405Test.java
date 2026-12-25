package com.playforge.diagnostics.wine404;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.Arrays;
final class HeadlessMenu405Test {
    static void reject(byte[] b)throws Exception{try{HeadlessMenu405.derive(b);throw new AssertionError("invalid source accepted");}catch(IllegalArgumentException expected){}}
    public static void main(String[] a)throws Exception{
        byte[] original=Files.readAllBytes(Paths.get(a[0]));
        byte[] out=HeadlessMenu405.derive(original);
        if(!HeadlessMenu405.sha(original).equals(HeadlessMenu405.SOURCE_SHA)||!HeadlessMenu405.sha(out).equals(HeadlessMenu405.DERIVED_SHA))throw new AssertionError("identity");
        byte[] changed=original.clone();changed[33]^=1;reject(changed);reject(Arrays.copyOf(original,original.length-1));reject(out);reject(new byte[original.length]);
        if(!HeadlessMenu405.sha(original).equals(HeadlessMenu405.SOURCE_SHA))throw new AssertionError("original modified");
        System.out.println("PF405_EXACT_SYNTHETIC_MENU_JAVA_SOURCE_DERIVED_NEGATIVES_OK");
    }
}
