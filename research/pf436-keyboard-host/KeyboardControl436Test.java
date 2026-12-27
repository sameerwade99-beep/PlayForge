package com.playforge.playforge;
import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.util.*;

/** Source-only exact protocol/queue tests. Independent PFA4 fixture from
 * reviewed adaptive vectors.py. No Android/guest build required to run later. */
public class KeyboardControl436Test{
    static byte[] key;
    static void ck(boolean b){if(!b)throw new AssertionError();}
    static LiveDeltaKeyboard436.Frame read(LiveDeltaKeyboard436 p)throws Exception{
        return p.read(new ByteArrayInputStream(key));
    }
    static byte[] control(int op,int x,int y)throws Exception{
        var p=new LiveDeltaKeyboard436();var f=read(p);
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        p.respond(out,f,op,x,y);
        byte[] b=out.toByteArray();ck(b.length==24);
        ByteBuffer h=ByteBuffer.wrap(b);
        ck(h.getInt()==0x50464b32&&h.getShort()==2&&h.getShort()==24&&h.getLong()==1);
        ck(h.getShort()==op&&h.getShort()==x&&h.getShort()==y&&h.getShort()==0);
        return b;
    }
    static void reject(int op,int x,int y)throws Exception{
        var p=new LiveDeltaKeyboard436();var f=read(p);var out=new ByteArrayOutputStream();
        try{p.respond(out,f,op,x,y);throw new AssertionError("invalid control");}catch(IOException expected){}
        ck(out.size()==0);
        try{read(p);throw new AssertionError("not terminal");}catch(IOException expected){}
    }
    public static void main(String[] args)throws Exception{
        key=Files.readAllBytes(Path.of(args[0]));
        for(int i=32;i<=126;i++)control(3,i,0);
        control(3,8,0);control(3,13,0);control(0,0,0);control(1,1279,719);control(2,0,0);
        for(int x:new int[]{-1,0,7,9,10,12,14,31,127,255,0x1000,65535})reject(3,x,0);
        reject(3,65,1);reject(3,65,-1);reject(4,0,0);reject(-1,0,0);
        reject(0,1,0);reject(2,0,1);reject(1,-1,0);reject(1,1280,720);
        var p=new LiveDeltaKeyboard436();var f=read(p);
        try{p.respond(new OutputStream(){public void write(int x)throws IOException{throw new IOException("test");}},f,3,65,0);throw new AssertionError();}catch(IOException expected){}
        try{read(p);throw new AssertionError();}catch(IOException expected){}
        var q=new KeyboardQueue436();Object epoch=new Object(),next=new Object();
        ck(q.offerText("Az !~",100,epoch));ck(!q.offerText("x",101,epoch));ck(!q.offerSpecial(8,101,epoch));
        for(char c:"Az !~".toCharArray())ck(q.take(101,epoch)==c);ck(q.take(101,epoch)==-1);
        ck(q.offerText("A".repeat(32),200,epoch));ck(!q.offerText("A".repeat(33),201,epoch));ck(q.take(10200,epoch)==-1);
        for(String s:new String[]{"","\n","a\r","a\t","é","العربية","A".repeat(33)})ck(!q.offerText(s,300,epoch));
        ck(q.offerSpecial(8,300,epoch));ck(q.take(301,epoch)==8);
        ck(q.offerSpecial(13,300,epoch));ck(q.take(301,epoch)==13);
        ck(!q.offerSpecial(9,300,epoch));ck(!q.offerSpecial(65,300,epoch));
        ck(q.offerText("abc",400,epoch));ck(q.take(401,next)==-1);ck(q.take(402,epoch)==-1);
        ck(q.offerText("abc",500,epoch));q.clear();ck(q.take(501,epoch)==-1);
        ck(!q.offerText("a",Long.MAX_VALUE,epoch));ck(!q.offerText("a",0,null));ck(!q.offerText("a",-1,epoch));
        System.out.println("PF436_PFK2_CONTROL_AND_QUEUE_SOURCE_TESTS_PASS");
    }
}
