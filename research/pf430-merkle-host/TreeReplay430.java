package com.playforge.playforge;
import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.HexFormat;
public class TreeReplay430 {
 public static void main(String[] args)throws Exception{
  var lines=Files.readAllLines(Path.of(args[1]));if(lines.size()!=65)throw new AssertionError("wire count");
  var p=new LiveDeltaTree430();int keys=0,dynamic=0,zero=0;
  try(var in=new BufferedInputStream(Files.newInputStream(Path.of(args[0])))){
   for(String line:lines){
    var a=line.split(" ");long seq=Long.parseLong(a[0]);var frame=p.read(in);
    if(frame.sequence!=seq||!MessageDigest.isEqual(LiveFrame414.hash(frame.independentRgbCopy()),HexFormat.of().parseHex(a[1])))throw new AssertionError("independent RGB observer mismatch "+seq);
    if(frame.kind==0)keys++;else if(frame.changedTiles>0)dynamic++;else zero++;
    if(seq==61&&frame.kind!=0)throw new AssertionError("periodic full key required");
    p.respond(OutputStream.nullOutputStream(),frame,0,0,0);
   }
   if(in.read()!=-1)throw new AssertionError("wire trailing data");
  }
  if(keys<2||dynamic<1||zero<1)throw new AssertionError("actual wire coverage");
  System.out.printf("PF430_ACTUAL_C_GUEST_JAVA_WIRE_ORACLE_PASS frames=65 keys=%d dynamic=%d zero=%d%n",keys,dynamic,zero);
 }
}
