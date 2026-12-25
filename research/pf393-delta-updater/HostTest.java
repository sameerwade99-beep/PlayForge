package com.playforge.updater.delta393;

import java.io.*;
import java.nio.file.Files;
import java.util.Arrays;
import java.util.concurrent.atomic.AtomicInteger;
import java.nio.charset.StandardCharsets;

final class HostTest {
    private static byte[] b(String s){return s.getBytes(StandardCharsets.US_ASCII);}
    private static byte[] unhex(String s){byte[] x=new byte[s.length()/2];for(int i=0;i<x.length;i++)x[i]=(byte)Integer.parseInt(s.substring(2*i,2*i+2),16);return x;}
    private static byte[] fixture(byte[] old,byte[] target,long copyOffset,long copyLen,long insertLen,byte[] insert,boolean trailing)throws Exception{
        ByteArrayOutputStream out=new ByteArrayOutputStream();DataOutputStream d=new DataOutputStream(out);
        d.write(Delta393.MAGIC);d.writeLong(old.length);d.writeLong(target.length);
        d.write(unhex(Delta393.sha(old)));d.write(unhex(Delta393.sha(target)));d.writeInt(2);
        d.writeByte('C');d.writeLong(copyLen);d.writeLong(copyOffset);
        d.writeByte('I');d.writeLong(insertLen);d.write(insert);if(trailing)d.writeByte(7);d.close();return out.toByteArray();
    }
    private static Delta393.Spec spec(byte[] old,byte[] target,byte[] patch)throws Exception{return new Delta393.Spec(old.length,target.length,Delta393.sha(old),Delta393.sha(target),Delta393.sha(patch),patch.length,2);}
    private static void expectFailure(String name,File old,byte[] patch,File out,Delta393.Spec spec,Delta393.Guard guard)throws Exception{
        boolean rejected=false;try{Delta393.apply(old,patch,out,spec,guard,(s,x,y)->{});}catch(IOException ex){rejected=true;}
        if(!rejected||out.exists())throw new AssertionError(name+" failed closed");System.out.println("PF393_UPDATER_HOST_NEGATIVE_REJECTED "+name);
    }
    public static void main(String[] args)throws Exception{
        File dir=Files.createTempDirectory("pf393-decoder-test").toFile();
        byte[] old=b("abcdef"),target=b("bcdXY"),patch=fixture(old,target,1,3,2,b("XY"),false);
        File base=new File(dir,"old"),out=new File(dir,"result");
        Files.write(base.toPath(),old);
        Delta393.Spec good=spec(old,target,patch);
        Delta393.apply(base,patch,out,good,()->{},(s,x,y)->{});
        if(!Arrays.equals(Files.readAllBytes(out.toPath()),target)||!out.delete())throw new AssertionError("valid fixture");
        System.out.println("PF393_UPDATER_HOST_POSITIVE_FIXTURE_OK");
        byte[] tampered=patch.clone();tampered[tampered.length-1]^=1;
        expectFailure("PATCH_SHA",base,tampered,out,good,()->{});
        File wrong=new File(dir,"wrong");Files.write(wrong.toPath(),b("abcdeg"));
        expectFailure("SOURCE_SHA",wrong,patch,out,good,()->{});
        byte[] bad=fixture(old,target,5,3,2,b("XY"),false);
        expectFailure("COPY_BOUNDS",base,bad,out,spec(old,target,bad),()->{});
        bad=fixture(old,target,1,3,3,b("XYZ"),false);
        expectFailure("OUTPUT_BOUNDS",base,bad,out,spec(old,target,bad),()->{});
        bad=fixture(old,target,1,3,2,b("X"),false);
        expectFailure("INSERT_SHORT",base,bad,out,spec(old,target,bad),()->{});
        bad=fixture(old,target,1,3,2,b("XY"),true);
        expectFailure("TRAILING_BYTES",base,bad,out,spec(old,target,bad),()->{});
        bad=fixture(old,target,1,3,2,b("ZZ"),false);
        expectFailure("TARGET_SHA",base,bad,out,spec(old,target,bad),()->{});
        AtomicInteger c=new AtomicInteger();
        expectFailure("CANCEL_PARTIAL",base,patch,out,good,()->{if(c.incrementAndGet()>=4)throw new IOException("cancel");});
        Files.delete(base.toPath());Files.delete(wrong.toPath());Files.delete(dir.toPath());
        byte[] real;try(InputStream in=new FileInputStream(args[1])){real=Delta393.readAsset(in,Delta393.PATCH_BYTES);}
        Delta393.apply(new File(args[0]),real,new File(args[2]),Delta393.APPROVED,()->{},(s,x,y)->{if(x==y)System.out.println(s+" complete "+x);});
        System.out.println("PF393_UPDATER_ACTUAL_JAVA_EXACT_SIGNED_APK_RECONSTRUCTION_OK");
    }
}
