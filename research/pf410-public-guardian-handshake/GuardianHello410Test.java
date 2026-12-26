package com.playforge.diagnostics.wine408;
import java.io.*;
import java.util.Arrays;
public final class GuardianHello410Test {
    static final String TOKEN="pf408-0123456789abcdef0123456789abcdef";
    static final String GOOD="PF410_HELLO pid=22 parent=11 uid=123 token="+TOKEN+"\n";
    static GuardianHello410 read(String s)throws Exception{return GuardianHello410.read(new ByteArrayInputStream(s.getBytes("US-ASCII")),TOKEN,11,123);}
    static void bad(String s)throws Exception{try{read(s);throw new AssertionError("accepted malformed hello");}catch(IOException expected){}}
    static void reject(GuardianHello410 h,int pid,int uid,boolean live)throws Exception{try{h.acknowledge(pid,uid,live);throw new AssertionError("accepted wrong peer");}catch(IOException expected){}}
    public static void main(String[] args)throws Exception{
        GuardianHello410 h=read(GOOD);
        if(!Arrays.equals(h.acknowledge(22,123,true),("PF410_ACK "+TOKEN+"\n").getBytes("US-ASCII")))throw new AssertionError();
        reject(h,23,123,true);reject(h,22,124,true);reject(h,22,123,false);
        bad("warning\n"+GOOD);bad(GOOD.replace("pid=22","pid=11"));bad(GOOD.replace("pid=22","pid=2147483648"));bad(GOOD.replace("parent=11","parent=12"));bad(GOOD.replace("uid=123","uid=124"));bad(GOOD.replace(TOKEN,"pf408-ffffffffffffffffffffffffffffffff"));bad(GOOD.trim());bad(GOOD.replace("pid=22","pid=022"));bad(GOOD.replace("pid=22","pid=22\r"));bad(GOOD.replace("pid=22","pid="+String.join("",java.util.Collections.nCopies(200,"2"))));
        ByteArrayInputStream two=new ByteArrayInputStream((GOOD+"real child output\n").getBytes("US-ASCII"));
        GuardianHello410.read(two,TOKEN,11,123);if(two.read()!='r')throw new AssertionError("output lost");
        System.out.println("PF410_JAVA_FIRST_EXCLUSIVE_HELLO_EXACT_PEER_NONCE_AND_13_NEGATIVES_PASS");
    }
}