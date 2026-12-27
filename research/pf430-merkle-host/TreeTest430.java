package com.playforge.playforge;
import java.io.*;
import java.nio.file.*;
import java.security.*;
import java.util.*;
public class TreeTest430{
 static byte[] key,delta,stat,old,next;
 static void ck(boolean b){if(!b)throw new AssertionError();}
 static byte[] file(Path p,String n)throws Exception{return Files.readAllBytes(p.resolve(n));}
 static byte[] mutate(byte[] b,int off,int val){byte[] x=b.clone();x[off]=(byte)val;return x;}
 static LiveDeltaTree430.Frame read(LiveDeltaTree430 p,byte[] b)throws IOException{return p.read(new ByteArrayInputStream(b));}
 static void ack(LiveDeltaTree430 p,LiveDeltaTree430.Frame f)throws IOException{ByteArrayOutputStream b=new ByteArrayOutputStream();p.respond(b,f,0,0,0);ck(b.size()==24);}
 static LiveDeltaTree430 prime()throws Exception{LiveDeltaTree430 p=new LiveDeltaTree430();ack(p,read(p,key));return p;}
 static void reject(String n,LiveDeltaTree430 p,byte[] b)throws Exception{
  try{read(p,b);throw new AssertionError(n+" accepted");}catch(IOException expected){}
  try{read(p,key);throw new AssertionError(n+" not terminal");}catch(IOException expected){}
  System.out.println("REJECT "+n);
 }
 public static void main(String[] args)throws Exception{
  Path d=Path.of(args[0]);key=file(d,"key.bin");delta=file(d,"delta.bin");stat=file(d,"static.bin");old=file(d,"key.rgb");next=file(d,"delta.rgb");
  LiveDeltaTree430 p=new LiveDeltaTree430();var f=read(p,key);ck(Arrays.equals(f.independentRgbCopy(),old));ack(p,f);
  f=read(p,delta);ck(Arrays.equals(f.independentRgbCopy(),next));ack(p,f);f=read(p,stat);ck(Arrays.equals(f.independentRgbCopy(),next));ack(p,f);
  byte[][] t=TileTree430.key(old),u=TileTree430.update(t,next,new int[]{0,21,239});
  ck(Arrays.equals(TileTree430.root(t,1,0,LiveFrame414.hash(old)),Arrays.copyOfRange(key,64,96)));ck(Arrays.equals(TileTree430.root(u,2,1,new byte[32]),Arrays.copyOfRange(delta,64,96)));
  ck(Arrays.equals(TileTree430.root(u,2,1,new byte[32]),TileTree430.root(TileTree430.key(next),2,1,new byte[32])));
  reject("key payload corruption",new LiveDeltaTree430(),mutate(key,136,old[0]^1));
  reject("PFS2 cross mode",new LiveDeltaTree430(),mutate(key,2,0x53));
  reject("PFP2 cross mode",new LiveDeltaTree430(),mutate(key,2,0x50));
  reject("wrong version",new LiveDeltaTree430(),mutate(key,5,2));
  reject("reserved",new LiveDeltaTree430(),mutate(key,103,1));
  reject("key flat mismatch",new LiveDeltaTree430(),mutate(key,104,key[104]^1));
  reject("delta nonzero flat",prime(),mutate(delta,104,1));
  reject("delta payload corruption",prime(),mutate(delta,140,delta[140]^1));
  reject("wrong leaf index",prime(),mutate(delta,137,1));
  reject("out of order duplicate leaf",prime(),mutate(delta,136+4+64*64*3+1,0));
  reject("bad base root",prime(),mutate(delta,32,delta[32]^1));
  reject("stale base sequence",prime(),mutate(delta,31,0));
  reject("wrong root",prime(),mutate(delta,64,delta[64]^1));
  reject("truncated payload",prime(),Arrays.copyOf(delta,delta.length-1));
  reject("wrong payload length",prime(),mutate(delta,23,delta[23]^1));
  byte[] omitted=Arrays.copyOf(delta,delta.length-(4+64*16*3));java.nio.ByteBuffer.wrap(omitted).putInt(20,omitted.length-136).putShort(98,(short)2);reject("omitted changed tile exact bounds",prime(),omitted);
  p=new LiveDeltaTree430();f=read(p,key);reject("unACKed base",p,delta);
  p=prime();f=read(p,delta);try{p.respond(new OutputStream(){public void write(int x)throws IOException{throw new IOException("test");}},f,0,0,0);throw new AssertionError();}catch(IOException expected){};reject("ACK failure terminal",p,stat);
  p=prime();f=read(p,delta);ack(p,f);reject("static root mismatch",p,mutate(stat,64,stat[64]^1));
  try{TileTree430.update(t,old,new int[]{0});throw new AssertionError("unchanged accepted");}catch(IOException expected){}
  p=prime();f=read(p,delta);ack(p,f);
  for(int seq=3;seq<=60;seq++)ack(p,read(p,file(d,"static-"+seq+".bin")));
  byte[] overdue=file(d,"static-61.bin");reject("periodic key missing",p,overdue);
  System.out.println("PYTHON/JAVA EXACT ROOTS AND INDEPENDENT RGB MATCH; 21 negatives");
  int[] ids={0,21,239};byte[] sink=null;
  for(int i=0;i<100;i++){LiveFrame414.hash(next);TileTree430.update(t,next,ids);}
  long a=System.nanoTime();for(int i=0;i<300;i++)sink=LiveFrame414.hash(next);long b=System.nanoTime();
  for(int i=0;i<300;i++)sink=TileTree430.root(TileTree430.update(t,next,ids),2,1,new byte[32]);long c=System.nanoTime();
  ck(Arrays.equals(sink,TileTree430.root(u,2,1,new byte[32])));
  int[] all=new int[TileTree430.TILES];byte[] dense=old.clone();for(int i=0;i<all.length;i++)all[i]=i;for(int i=0;i<dense.length;i++)dense[i]^=0x5b;
  long da=System.nanoTime();for(int i=0;i<100;i++)sink=TileTree430.root(TileTree430.update(t,dense,all),2,1,new byte[32]);long db=System.nanoTime();
  ck(Arrays.equals(sink,TileTree430.root(TileTree430.key(dense),2,1,new byte[32])));
  System.out.println("SHA-only JVM dense-all-240 avg_us="+(db-da)/100000);
  long e=System.nanoTime();for(int i=0;i<100;i++)sink=TileTree430.root(TileTree430.key(next),2,1,new byte[32]);long g=System.nanoTime();
  System.out.println("SHA-only JVM host full_avg_us="+(b-a)/300000+" sparse3_tree_avg_us="+(c-b)/300000+" key_tree_avg_us="+(g-e)/100000+" NOT device FPS");
 }
}
