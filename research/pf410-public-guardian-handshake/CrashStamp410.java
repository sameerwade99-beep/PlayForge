package com.playforge.diagnostics.wine408;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
/** Bounded fatal exception metadata from own app only, no exception message,
 * user data, absolute paths, OS traces, arbitrary thread names or raw stack. */
final class CrashStamp410 {
    static byte[] encode(int pid,long time,Throwable e){
        String kind=e.getClass().getName();
        if(!kind.matches("[A-Za-z0-9_.$]{1,160}"))kind="UNKNOWN";
        StringBuilder s=new StringBuilder("PF410_UNCAUGHT_JAVA pid=").append(pid).append(" time_ms=").append(time).append(" class=").append(kind).append('\n');
        int n=0;for(StackTraceElement f:e.getStackTrace()){
            if(n>=6)break;
            String cl=f.getClassName(),m=f.getMethodName();
            if(!cl.startsWith("com.playforge.diagnostics.wine408.")||!cl.matches("[A-Za-z0-9_.$]{1,160}")||!m.matches("[A-Za-z0-9_$<>-]{1,80}"))continue;
            s.append("PF410_OWN_FRAME ").append(cl).append('.').append(m).append(" line=").append(f.getLineNumber()).append('\n');n++;
        }
        byte[] b=s.toString().getBytes(StandardCharsets.US_ASCII);return b.length<=2048?b:new byte[0];
    }
    static List<String> decode(byte[] b)throws IOException{
        if(b.length==0||b.length>2048)throw new IOException("crash record size");
        String s=new String(b,StandardCharsets.US_ASCII);if(!Arrays.equals(s.getBytes(StandardCharsets.US_ASCII),b)||!s.endsWith("\n"))throw new IOException("crash record encoding");
        String[] a=s.substring(0,s.length()-1).split("\n");
        if(a.length<1||a.length>7||!a[0].matches("PF410_UNCAUGHT_JAVA pid=[0-9]+ time_ms=[0-9]+ class=[A-Za-z0-9_.$]{1,160}"))throw new IOException("crash header");
        for(int i=1;i<a.length;i++)if(!a[i].matches("PF410_OWN_FRAME com\\.playforge\\.diagnostics\\.wine408\\.[A-Za-z0-9_.$]{1,160}\\.[A-Za-z0-9_$<>-]{1,80} line=-?[0-9]+"))throw new IOException("crash frame");
        return Arrays.asList(a);
    }
}