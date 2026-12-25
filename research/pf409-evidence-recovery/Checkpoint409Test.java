package com.playforge.diagnostics.wine408;
import java.io.*;
import java.nio.file.*;
import java.util.*;
public final class Checkpoint409Test {
    static void check(boolean b){if(!b)throw new AssertionError();}
    static void bad(byte[] b)throws Exception{try{Checkpoint409.decode(b);throw new AssertionError();}catch(IOException|IllegalArgumentException expected){}}
    static void write(Path to,byte[] b)throws Exception{try(FileOutputStream f=new FileOutputStream(to.toFile())){f.write(b);f.getFD().sync();}}
    public static void main(String[] args)throws Exception{
        Checkpoint409 a=new Checkpoint409(1000,42,false,Collections.emptyList()).append("PF409_BEFORE_CHILD_SPAWN pe64");
        byte[] old=a.encode();check(!Checkpoint409.decode(old).complete&&Checkpoint409.decode(old).pid==42);
        Checkpoint409 b=a.append("PF408_MPROTECT_FAILED addr=7 len=4096 prot=5 errno=13");
        byte[] next=b.encode();check(Checkpoint409.decode(next).lines.size()==2);
        bad(Arrays.copyOf(next,next.length-1));byte[] corrupt=next.clone();corrupt[20]^=1;bad(corrupt);bad(new byte[32769]);
        check(!Checkpoint409.allowed("PF408_MAP /data/private/path"));check(!Checkpoint409.allowed("PF408_MAP x\nother"));check(!Checkpoint409.allowed("PF408_MAP "+String.join("",Collections.nCopies(400,"x"))));
        Checkpoint409 many=a;for(int i=0;i<200;i++)many=many.append("PF404_TEST "+i);
        check(many.lines.size()==Checkpoint409.MAX_LINES);
        many=many.append("PF408_MPROTECT_FAILED errno=13");check(many.lines.contains("PF408_MPROTECT_FAILED errno=13"));
        check(many.encode().length<=Checkpoint409.MAX_BYTES);check(Checkpoint409.decode(b.finish().encode()).complete);
        Path dir=Files.createTempDirectory("pf409-test-"),base=dir.resolve("cp"),pending=dir.resolve("cp.new");
        try{
            write(base,old);write(pending,Arrays.copyOf(next,next.length/2)); // interrupted before commit
            check(Checkpoint409.decode(Files.readAllBytes(base)).lines.size()==1);bad(Files.readAllBytes(pending));
            write(pending,next);Files.move(pending,base,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
            check(Checkpoint409.decode(Files.readAllBytes(base)).lines.size()==2);
        }finally{Files.deleteIfExists(pending);Files.deleteIfExists(base);Files.deleteIfExists(dir);}
        ArrayList<String> tapped=new ArrayList<>();ByteArrayOutputStream raw=new ByteArrayOutputStream();
        for(int k=0;k<700000;k++)raw.write('x');raw.write('\n');raw.write("PF408_MPROTECT_FAILED addr=7 len=4096 prot=5 errno=13\n".getBytes("UTF-8"));
        BoundedDrain408 d=new BoundedDrain408();d.pump(new ByteArrayInputStream(raw.toByteArray()),()->{},tapped::add);
        check(d.overflow&&d.eof&&tapped.size()==1&&tapped.get(0).endsWith("errno=13"));
        System.out.println("PF409_CHECKPOINT_CODEC_REAL_ATOMIC_REPLACE_INTERRUPTION_BOUNDS_AND_LIVE_MARKER_PASS_HOST_ONLY");
    }
}