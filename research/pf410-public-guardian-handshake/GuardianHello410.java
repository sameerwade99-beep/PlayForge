package com.playforge.diagnostics.wine408;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.*;
/** Initial message belongs to the direct ProcessBuilder stdout, not a guest stream.
 * It is consumed before guest launch and never copied into the report. */
final class GuardianHello410 {
    static final int MAX_HELLO=128;
    final int pid,parent,uid;final String token;
    GuardianHello410(int pid,int parent,int uid,String token){this.pid=pid;this.parent=parent;this.uid=uid;this.token=token;}
    static GuardianHello410 read(InputStream in,String expected,int parent,int uid)throws IOException{
        if(expected==null||!expected.matches("pf408-[0-9a-f]{32}")||parent<=1||uid<0)throw new IOException("hello expected identity");
        ByteArrayOutputStream b=new ByteArrayOutputStream(128);
        boolean ended=false;
        while(b.size()<MAX_HELLO){int c=in.read();if(c<0)break;if(c=='\n'){ended=true;break;}if(c<32||c>126)throw new IOException("hello encoding");b.write(c);}
        if(!ended)throw new IOException("hello length");
        String s=b.toString("US-ASCII");
        java.util.regex.Matcher m=java.util.regex.Pattern.compile("PF410_HELLO pid=([1-9][0-9]{0,9}) parent=([1-9][0-9]{0,9}) uid=(0|[1-9][0-9]{0,9}) token=(pf408-[0-9a-f]{32})").matcher(s);
        if(!m.matches())throw new IOException("hello exact format");
        try{
            int p=Integer.parseInt(m.group(1)),q=Integer.parseInt(m.group(2)),u=Integer.parseInt(m.group(3));
            if(p<=1||p==q||q!=parent||u!=uid||!expected.equals(m.group(4)))throw new IOException("hello identity");
            return new GuardianHello410(p,q,u,expected);
        }catch(NumberFormatException e){throw new IOException("hello numeric");}
    }
    byte[] acknowledge(int actualPeerPid,int actualPeerUid,boolean alive)throws IOException{
        if(!alive||actualPeerPid!=pid||actualPeerUid!=uid)throw new IOException("hello peer mismatch or dead child");
        return ("PF410_ACK "+token+"\n").getBytes(StandardCharsets.US_ASCII);
    }
}