package com.playforge.diagnostics.wine408;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
/** Bounded independent checkpoint codec. It never records arbitrary diagnostic strings. */
final class Checkpoint409 {
    static final int MAX_BYTES=32768,MAX_LINES=96,MAX_LINE=320;
    static final String HEADER="PF409-CHECKPOINT-1";
    final long started;final int pid;final boolean complete;final List<String> lines;
    Checkpoint409(long started,int pid,boolean complete,List<String> lines){
        if(started<=0||pid<=1||lines.size()>MAX_LINES)throw new IllegalArgumentException("checkpoint header");
        this.started=started;this.pid=pid;this.complete=complete;this.lines=Collections.unmodifiableList(new ArrayList<>(lines));
        for(String s:lines)if(!allowed(s))throw new IllegalArgumentException("checkpoint marker");
    }
    static boolean allowed(String s){
        if(s==null||s.length()>MAX_LINE||!s.matches("[A-Za-z0-9_=+.,:()<> -]+"))return false;
        return s.matches("PF(?:404|405|406|407|408|409|410)_[A-Z0-9_]+(?:[ =][A-Za-z0-9_=+.,:()<> -]+)?")
            && !s.contains("workspace")&&!s.contains("native>")&&!s.contains("Exception:");
    }
    Checkpoint409 append(String s){
        if(complete||!allowed(s)||lines.contains(s))return this;
        ArrayList<String> n=new ArrayList<>(lines);
        boolean critical=s.startsWith("PF410_")||s.startsWith("PF408_MPROTECT_")||s.startsWith("PF408_MAP")||s.startsWith("PF408_MOUNT")||s.startsWith("PF408_AUTHENTIC_")||s.startsWith("PF408_KERNEL_")||s.startsWith("PF408_TEMP_")||s.startsWith("PF408_ANDROID_DIAGNOSTIC_RESULT");
        if(n.size()>=MAX_LINES){if(!critical)return this;int evict=-1;for(int k=0;k<n.size();k++)if(!n.get(k).startsWith("PF408_MPROTECT_")&&!n.get(k).startsWith("PF408_MAP")&&!n.get(k).startsWith("PF408_MOUNT")){evict=k;break;}if(evict<0)return this;n.remove(evict);}
        n.add(s);return new Checkpoint409(started,pid,false,n);
    }
    Checkpoint409 finish(){return new Checkpoint409(started,pid,true,lines);}
    private static String digest(byte[] b)throws Exception{StringBuilder s=new StringBuilder();for(byte v:MessageDigest.getInstance("SHA-256").digest(b))s.append(String.format(Locale.ROOT,"%02x",v&255));return s.toString();}
    byte[] encode()throws Exception{
        StringBuilder s=new StringBuilder(HEADER).append('\n').append(started).append('\n').append(pid).append('\n').append(complete?"COMPLETE":"RUNNING").append('\n');
        for(String line:lines)s.append(line).append('\n');
        byte[] body=s.toString().getBytes(StandardCharsets.US_ASCII);byte[] all=(s.toString()+digest(body)+"\n").getBytes(StandardCharsets.US_ASCII);
        if(all.length>MAX_BYTES)throw new IOException("checkpoint bound");return all;
    }
    static Checkpoint409 decode(byte[] data)throws Exception{
        if(data.length<80||data.length>MAX_BYTES)throw new IOException("checkpoint length");
        String s=new String(data,StandardCharsets.US_ASCII);if(!Arrays.equals(data,s.getBytes(StandardCharsets.US_ASCII))||!s.endsWith("\n"))throw new IOException("checkpoint encoding");
        int i=s.lastIndexOf('\n',s.length()-2);if(i<0||!digest(s.substring(0,i+1).getBytes(StandardCharsets.US_ASCII)).equals(s.substring(i+1,s.length()-1)))throw new IOException("checkpoint checksum");
        String[] t=s.substring(0,i).split("\n",-1);if(t.length<4||t.length>MAX_LINES+4||!t[0].equals(HEADER)||(!t[3].equals("RUNNING")&&!t[3].equals("COMPLETE")))throw new IOException("checkpoint format");
        return new Checkpoint409(Long.parseLong(t[1]),Integer.parseInt(t[2]),t[3].equals("COMPLETE"),Arrays.asList(t).subList(4,t.length));
    }
    static byte[] readBounded(InputStream in)throws IOException{
        ByteArrayOutputStream b=new ByteArrayOutputStream();byte[] buf=new byte[4096];for(int n;(n=in.read(buf))!=-1;){if(b.size()+n>MAX_BYTES)throw new IOException("checkpoint overflow");b.write(buf,0,n);}return b.toByteArray();
    }
}