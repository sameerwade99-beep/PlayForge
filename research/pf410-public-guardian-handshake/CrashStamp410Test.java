package com.playforge.diagnostics.wine408;
import java.io.*;
public final class CrashStamp410Test {
 public static void main(String[] args)throws Exception{
   NoSuchMethodError e=new NoSuchMethodError("/data/private/token");
   e.setStackTrace(new StackTraceElement[]{new StackTraceElement("com.playforge.diagnostics.wine408.ProbeActivity","session","/private/source",42),new StackTraceElement("other.private.App","secret","secret",1)});
   byte[] b=CrashStamp410.encode(123,456,e);String s=new String(b,"US-ASCII");
   if(s.contains("private")||s.contains("secret")||!s.contains("NoSuchMethodError")||CrashStamp410.decode(b).size()!=2)throw new AssertionError();
   try{CrashStamp410.decode((s+"PF410_OWN_FRAME unrelated.private.App.run line=1\n").getBytes("US-ASCII"));throw new AssertionError();}catch(IOException expected){}
   System.out.println("PF410_FATAL_JAVA_CLASS_OWN_FRAME_ONLY_NO_MESSAGE_PATH_OR_UNRELATED_STACK_PASS");
 }
}