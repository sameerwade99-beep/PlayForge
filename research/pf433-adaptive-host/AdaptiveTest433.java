package com.playforge.playforge;
import java.io.*;import java.nio.*;import java.nio.file.*;import java.security.*;import java.util.*;
public class AdaptiveTest433{
 static Path d;
 static byte[] f(int n)throws Exception{return Files.readAllBytes(d.resolve("frame"+n+".bin"));}
 static byte[] mut(byte[] b,int off,int val){byte[] x=b.clone();x[off]=(byte)val;return x;}
 static LiveDeltaAdaptive433.Frame read(LiveDeltaAdaptive433 p,byte[] b)throws IOException{return p.read(new ByteArrayInputStream(b));}
 static void ck(boolean b){if(!b)throw new AssertionError();}
 static void ack(LiveDeltaAdaptive433 p,LiveDeltaAdaptive433.Frame x)throws IOException{ByteArrayOutputStream b=new ByteArrayOutputStream();p.respond(b,x,0,0,0);ck(b.size()==24);}
 static LiveDeltaAdaptive433 through(int n)throws Exception{LiveDeltaAdaptive433 p=new LiveDeltaAdaptive433();for(int i=1;i<=n;i++)ack(p,read(p,f(i)));return p;}
 static void neg(String name,int n,byte[] b)throws Exception{var p=through(n);try{read(p,b);throw new AssertionError(name);}catch(IOException e){System.out.println("REJECT "+name+": "+e.getMessage());}try{read(p,f(1));throw new AssertionError("not terminal");}catch(IOException expected){}}
 public static void main(String[] a)throws Exception{
  d=Path.of(a[0]);var p=new LiveDeltaAdaptive433();
  for(int i=1;i<=61;i++){var x=read(p,f(i));String actual=HexFormat.of().formatHex(LiveFrame414.hash(x.independentRgbCopy()));ck(actual.equals(Files.readString(d.resolve("frame"+i+".rgb.sha"))));ack(p,x);}
  System.out.println("61 cross-language frame roots / independent full RGB SHA PASS");
  neg("PFS2 mode",0,mut(f(1),2,0x53));neg("PFP2 mode",0,mut(f(1),2,0x50));neg("PFM3 mode",0,mut(f(1),2,0x4d));
  neg("wrong version",0,mut(f(1),5,3));neg("reserved",0,mut(f(1),103,1));neg("key corrupt",0,mut(f(1),136,f(1)[136]^1));
  neg("flat hash corrupt",0,mut(f(1),104,f(1)[104]^1));neg("base type",1,mut(f(2),101,2));
  neg("base seq",1,mut(f(2),31,0));neg("base digest",1,mut(f(2),32,f(2)[32]^1));neg("root envelope",1,mut(f(2),64,f(2)[64]^1));
  byte[] replay=f(4).clone();System.arraycopy(f(3),64,replay,64,32);neg("flat static stale prior envelope",3,replay);
  neg("flat static wrong cached raw content",3,mut(f(4),104,f(4)[104]^1));
  neg("flat static wrong mode",3,mut(f(4),97,2));neg("static does not trigger rebuild",3,mut(f(4),97,3));
  neg("premature tree rebuild",1,mut(f(2),97,3));neg("skip rebuild after static preserved streak",4,mut(f(5),97,1));neg("tree flat field",4,mut(f(5),104,1));
  neg("tree incremental before tree",4,mut(f(5),97,2));neg("tree static wrong root",7,mut(f(8),64,f(8)[64]^1));
  neg("retain stale tree after dense",9,mut(f(10),97,2));neg("stale tree reentry",10,mut(f(11),97,2));neg("dense key wrong base",13,mut(f(14),101,1));
  neg("tree delta wrong index/order",8,mut(f(9),137,1));neg("tree payload corrupt",8,mut(f(9),140,f(9)[140]^1));
  byte[] omit=Arrays.copyOf(f(9),f(9).length-(4+64*64*3));ByteBuffer.wrap(omit).putInt(20,omit.length-136).putShort(98,(short)94);neg("omitted tile exact bounds",8,omit);
  neg("delta truncated",8,Arrays.copyOf(f(9),f(9).length-1));neg("periodic key missing",60,mut(f(61),97,1));neg("periodic key fresh payload SHA",60,mut(f(61),136,f(61)[136]^1));
  byte[] early=f(14).clone();ByteBuffer.wrap(early).putLong(8,15).putLong(24,14).putShort(100,(short)1);System.arraycopy(f(14),64,early,32,32);neg("unnecessary early key",14,early);
  p=through(1);var shown=read(p,f(2));try{read(p,f(3));throw new AssertionError();}catch(IOException expected){System.out.println("REJECT unACKed");}
  p=through(1);shown=read(p,f(2));try{p.respond(new OutputStream(){public void write(int x)throws IOException{throw new IOException("test");}},shown,0,0,0);throw new AssertionError();}catch(IOException expected){}try{read(p,f(3));throw new AssertionError();}catch(IOException expected){System.out.println("REJECT ACK failed terminal");}
  System.out.println("32 negatives PASS");
  byte[] old=new byte[AdaptiveTree433.RGB],next=old.clone();for(int i=0;i<3;i++)next[i]=(byte)(i+1);int[] ids={0};byte[][] base=AdaptiveTree433.key(old);byte[] sink=null;
  for(int i=0;i<100;i++){LiveFrame414.hash(next);AdaptiveTree433.update(base,next,ids);}
  long t=System.nanoTime();for(int i=0;i<300;i++)sink=LiveFrame414.hash(next);long u=System.nanoTime();
  for(int i=0;i<300;i++)sink=AdaptiveTree433.content(AdaptiveTree433.update(base,next,ids));long v=System.nanoTime();
  for(int i=0;i<100;i++)sink=AdaptiveTree433.content(AdaptiveTree433.key(next));long w=System.nanoTime();
  ck(sink.length==32);System.out.println("JVM host SHA-only flat_avg_us="+(u-t)/300000+" sparse1_avg_us="+(v-u)/300000+" tree_rebuild_avg_us="+(w-v)/100000+" NOT tablet/FPS");
 }
}
