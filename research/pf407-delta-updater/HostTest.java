package com.playforge.updater.wine407;
import java.io.*;
import java.nio.file.*;
import java.util.*;
/** Independent host fixtures and exact real signed APK reconstruction using production decoder. */
public final class HostTest {
    private static byte[] unhex(String v){byte[] b=new byte[v.length()/2];for(int i=0;i<b.length;i++)b[i]=(byte)Integer.parseInt(v.substring(i*2,i*2+2),16);return b;}
    private static byte[] ascii(String v)throws Exception{return v.getBytes("US-ASCII");}
    private static byte[] rec(char type,long n,long off,byte[] literal)throws Exception{
        ByteArrayOutputStream b=new ByteArrayOutputStream();DataOutputStream d=new DataOutputStream(b);d.writeByte(type);d.writeLong(n);
        if(type=='C'||type=='S')d.writeLong(off);else d.write(literal);return b.toByteArray();
    }
    private static byte[] patch(byte[] a,byte[] s,byte[] t,byte[]... records)throws Exception {
        ByteArrayOutputStream b=new ByteArrayOutputStream();DataOutputStream d=new DataOutputStream(b);
        d.write(Delta407.MAGIC);d.writeLong(a.length);d.writeLong(s.length);d.writeLong(t.length);
        d.write(unhex(Delta407.sha(a)));d.write(unhex(Delta407.sha(s)));d.write(unhex(Delta407.sha(t)));d.writeInt(records.length);
        for(byte[] r:records)d.write(r);return b.toByteArray();
    }
    private static Delta407.Spec spec(byte[] a,byte[] s,byte[] t,byte[] p,int records)throws Exception {
        return new Delta407.Spec(a.length,s.length,t.length,Delta407.sha(a),Delta407.sha(s),Delta407.sha(t),Delta407.sha(p),p.length,records,2,3);
    }
    private static void fail(String name,File a,File s,byte[] p,File out,Delta407.Spec spec,Delta407.Guard guard)throws Exception{
        boolean rejected=false;try{Delta407.apply(a,s,p,out,spec,guard,(x,y,z)->{});}catch(IOException ex){rejected=true;}
        if(!rejected||out.exists())throw new AssertionError(name+" not fail-closed");
        System.out.println("PF407_UPDATER_HOST_NEGATIVE_REJECTED "+name);
    }
    public static void main(String[] args)throws Exception {
        File dir=Files.createTempDirectory("pf407-decoder-test").toFile();
        byte[] a=ascii("ABCDEF"),s=ascii("abcdefgh"),t=ascii("BCDcde!");
        File af=new File(dir,"primary"),sf=new File(dir,"secondary"),out=new File(dir,"out"),badA=new File(dir,"bad-primary"),badS=new File(dir,"bad-secondary"),shortS=new File(dir,"short-secondary");
        Files.write(af.toPath(),a);Files.write(sf.toPath(),s);Files.write(badA.toPath(),ascii("BADBAD"));Files.write(badS.toPath(),ascii("BADBYTES"));Files.write(shortS.toPath(),ascii("short"));
        byte[] c=rec('C',3,1,null),sc=rec('S',3,2,null),i=rec('I',1,0,ascii("!")),p=patch(a,s,t,c,sc,i);
        Delta407.Spec good=spec(a,s,t,p,3);
        Delta407.apply(af,sf,p,out,good,()->{},(x,y,z)->{});
        if(!Arrays.equals(Files.readAllBytes(out.toPath()),t)||!out.delete())throw new AssertionError("positive fixture");
        System.out.println("PF407_UPDATER_HOST_POSITIVE_FIXTURE_OK");
        byte[] bad=p.clone();bad[0]^=1;fail("PATCH_SHA",af,sf,bad,out,good,()->{});
        fail("SOURCE_SHA",badA,sf,p,out,good,()->{});
        byte[] q=patch(a,s,t,rec('C',3,5,null),sc,i);fail("COPY_BOUNDS",af,sf,q,out,spec(a,s,t,q,3),()->{});
        q=patch(a,s,t,rec('C',8,0,null),sc,i);fail("OUTPUT_BOUNDS",af,sf,q,out,spec(a,s,t,q,3),()->{});
        q=patch(a,s,t,c,sc,rec('I',1,0,new byte[0]));fail("INSERT_SHORT",af,sf,q,out,spec(a,s,t,q,3),()->{});
        q=Arrays.copyOf(p,p.length+1);fail("TRAILING_BYTES",af,sf,q,out,spec(a,s,t,q,3),()->{});
        q=patch(a,s,ascii("BCDcde?"),c,sc,i);fail("TARGET_SHA",af,sf,q,out,spec(a,s,ascii("BCDcde?"),q,3),()->{});
        fail("CANCEL_PARTIAL",af,sf,p,out,good,()->{if(out.exists())throw new IOException("cancel");});
        fail("SECONDARY_MISSING",af,new File(dir,"absent"),p,out,good,()->{});
        fail("SECONDARY_SHA",af,badS,p,out,good,()->{});
        fail("SECONDARY_SIZE",af,shortS,p,out,good,()->{});
        q=p.clone();q[64]^=1;fail("SECONDARY_HEADER",af,sf,q,out,spec(a,s,t,q,3),()->{});
        q=patch(a,s,t,c,rec('S',3,7,null),i);fail("SECONDARY_BOUNDS",af,sf,q,out,spec(a,s,t,q,3),()->{});
        q=patch(a,s,t,c,rec('S',3,1,null),i);fail("SECONDARY_WRONG_RANGE",af,sf,q,out,spec(a,s,t,q,3),()->{});
        q=patch(a,s,t,rec('C',1,1,null),sc,sc);fail("SECONDARY_DUPLICATE",af,sf,q,out,spec(a,s,t,q,3),()->{});
        q=patch(a,s,t,c,rec('I',3,0,ascii("cde")),i);fail("SECONDARY_ABSENT",af,sf,q,out,spec(a,s,t,q,3),()->{});
        q=patch(a,s,t,c,Arrays.copyOf(sc,12));fail("SECONDARY_TRUNCATED",af,sf,q,out,spec(a,s,t,q,2),()->{});
        fail("CANCEL_SECONDARY",af,sf,p,out,good,()->{if(out.exists()&&out.length()==3)throw new IOException("cancel secondary");});
        fail("SOURCE_ALIAS",af,af,p,out,good,()->{});
        byte[] real;try(InputStream in=new FileInputStream(args[2])){real=Delta407.readAsset(in,Delta407.PATCH_BYTES);}
        Delta407.apply(new File(args[0]),new File(args[1]),real,new File(args[3]),Delta407.APPROVED,()->{},(x,y,z)->{if(y==z)System.out.println(x+" complete "+y);});
        System.out.println("PF407_UPDATER_ACTUAL_JAVA_EXACT_SIGNED_APK_RECONSTRUCTION_OK");
    }
}
