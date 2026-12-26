package com.playforge.diagnostics.wine408;
import java.io.*;
import java.nio.charset.StandardCharsets;
/** No prior-session trust is manufactured. Require new system boot plus
 * monotonic elapsedRealtime reset, and bind the baseline to this interrupted session. */
final class BootGate410 {
    final String session;final int boot;final long elapsed;
    BootGate410(String session,int boot,long elapsed){
        if(session==null||!session.matches("legacy408|[1-9][0-9]{0,9}-[1-9][0-9]{0,18}")||boot<0||elapsed<0)throw new IllegalArgumentException("boot baseline");
        this.session=session;this.boot=boot;this.elapsed=elapsed;
    }
    boolean provesLaterBoot(String id,int nowBoot,long nowElapsed){
        return session.equals(id)&&nowBoot>boot&&nowElapsed>=0&&nowElapsed<elapsed;
    }
    byte[] encode(){return ("PF410BOOT1\n"+session+"\n"+boot+"\n"+elapsed+"\n").getBytes(StandardCharsets.US_ASCII);}
    static BootGate410 decode(byte[] b)throws IOException{
        if(b.length<16||b.length>128)throw new IOException("boot record bound");
        String s=new String(b,StandardCharsets.US_ASCII);
        if(!java.util.Arrays.equals(b,s.getBytes(StandardCharsets.US_ASCII)))throw new IOException("boot record encoding");
        String[] v=s.split("\n",-1);
        if(v.length!=5||!v[0].equals("PF410BOOT1")||!v[4].isEmpty()||!v[2].matches("0|[1-9][0-9]{0,9}")||!v[3].matches("0|[1-9][0-9]{0,18}"))throw new IOException("boot record format");
        try{return new BootGate410(v[1],Integer.parseInt(v[2]),Long.parseLong(v[3]));}catch(IllegalArgumentException e){throw new IOException("boot record invalid");}
    }
}