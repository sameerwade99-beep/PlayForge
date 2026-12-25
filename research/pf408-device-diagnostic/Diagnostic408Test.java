package com.playforge.diagnostics.wine408;
import java.io.*;
import java.nio.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.atomic.AtomicInteger;
final class Diagnostic408Test {
    static byte[] packet(int result,int absent,int client,int server,int drain,int flags){
        ByteBuffer b=ByteBuffer.allocate(64).order(ByteOrder.BIG_ENDIAN);
        b.put("PF408ST1".getBytes(StandardCharsets.US_ASCII));
        for(int v:new int[]{1,64,456,123,10001,result,3,absent,client,server,drain,1,2,flags})b.putInt(v);
        return b.array();
    }
    static GuardianStatus408 parse(byte[] b){return GuardianStatus408.parse(b,456,123,10001);}
    static void must(boolean b){if(!b)throw new AssertionError();}
    static void negative(byte[] b){try{parse(b);throw new AssertionError("accepted malformed");}catch(IllegalArgumentException expected){}}
    static byte[] field(byte[] a,int index,int value){byte[] b=a.clone();ByteBuffer.wrap(b).order(ByteOrder.BIG_ENDIAN).putInt(8+4*index,value);return b;}
    public static void main(String[] args)throws Exception{
        byte[] normal=packet(0,1,0,0,0,0);GuardianStatus408 g=parse(normal);
        must(g.normal(0)&&g.safeToRemove(0)&&!g.normal(1)&&!g.safeToRemove(1));
        GuardianStatus408 broken=parse(packet(1,0,13,-1,-1,5));must(broken.authoritativeFor(1)&&!broken.safeToRemove(1)&&!broken.normal(1));
        GuardianStatus408 fail=parse(packet(1,1,5<<8,0,-1,1));must(fail.safeToRemove(1)&&!fail.normal(1));
        negative(Arrays.copyOf(normal,63));negative(Arrays.copyOf(normal,65));
        byte[] magic=normal.clone();magic[0]=0;negative(magic);
        for(int[] x:new int[][]{{0,2},{1,63},{2,457},{3,124},{4,10002},{5,2},{6,1},{7,2},{8,127},{9,0xffff},{10,0x10000},{11,-1},{12,4097},{13,8},{8,6},{13,1},{7,0}})negative(field(normal,x[0],x[1]));
        System.out.println("PF408_JAVA_STATUS_EXACT_PEER_WAIT_FLAGS_AND_FAIL_CLOSED_20_NEGATIVES_OK");
        ByteArrayOutputStream input=new ByteArrayOutputStream();byte[] block=new byte[8192];Arrays.fill(block,(byte)'x');block[block.length-1]='\n';
        for(int i=0;i<90;i++)input.write(block);
        input.write("PF408_MPROTECT_FAILED addr=0x123 len=0x1000 prot=0x5 errno=13\n".getBytes(StandardCharsets.US_ASCII));
        input.write("PF408_MAP_SCAN matches=1 partial=0 mount_checked=1\n".getBytes(StandardCharsets.US_ASCII));
        input.write("PF408_NL_CODESET native=ASCII verified_c=1 alias_applied=1\n".getBytes(StandardCharsets.US_ASCII));
        byte[] src=input.toByteArray();AtomicInteger stops=new AtomicInteger();
        BoundedDrain408 d=new BoundedDrain408();d.pump(new ByteArrayInputStream(src),stops::incrementAndGet);
        must(d.eof&&d.overflow&&d.total==src.length&&d.retainedHead()==BoundedDrain408.HEAD_LIMIT&&stops.get()==1);
        must(d.diagnosticLines().size()==3&&d.diagnosticLines().get(0).contains("errno=13")&&d.text().contains("PF408_OUTPUT_OVERFLOW_BOUNDED_TAIL"));
        BoundedDrain408 small=new BoundedDrain408();small.pump(new ByteArrayInputStream("PF408_X\n".getBytes(StandardCharsets.US_ASCII)),()->{throw new AssertionError();});
        must(small.eof&&!small.overflow&&small.text().equals("PF408_X\n"));
        BoundedDrain408 bad=new BoundedDrain408();
        try{bad.pump(new InputStream(){public int read()throws IOException{throw new IOException("test");}},()->{});throw new AssertionError();}catch(IOException expected){must(!bad.eof);}
        System.out.println("PF408_JAVA_DRAIN_AFTER_512K_OVERFLOW_CAPTURE_LATE_DIAGNOSTICS_AND_EOF_OK total="+src.length);
    }
}
