package com.playforge.diagnostics.wine408;
import java.io.*;
public final class BootGate410Test {
    static void check(boolean b){if(!b)throw new AssertionError();}
    public static void main(String[] args)throws Exception{
        BootGate410 g=BootGate410.decode(new BootGate410("legacy408",5,100000).encode());
        check(!g.provesLaterBoot("legacy408",5,1000));check(!g.provesLaterBoot("legacy408",4,1000));
        check(!g.provesLaterBoot("legacy408",6,100000));check(!g.provesLaterBoot("legacy408",6,110000));
        check(!g.provesLaterBoot("55-123",6,1000));check(!g.provesLaterBoot("legacy408",6,-1));check(g.provesLaterBoot("legacy408",6,1000));
        BootGate410 next=new BootGate410("55-123",6,2000);check(!next.provesLaterBoot("55-123",6,100));
        check(next.provesLaterBoot("55-123",7,100));
        for(byte[] b:new byte[][]{new byte[129],"PF410BOOT1\nlegacy408\n5\n".getBytes("US-ASCII"),"PF410BOOT1\nlegacy408\n-1\n1\n".getBytes("US-ASCII"),"PF410BOOT1\n../../x\n1\n1\n".getBytes("US-ASCII")})try{BootGate410.decode(b);throw new AssertionError();}catch(IOException expected){}
        System.out.println("PF410_BOOT_GATE_BINDING_MONOTONIC_RESET_AND_FAIL_CLOSED_NEGATIVES_PASS");
    }
}