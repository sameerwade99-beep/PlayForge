package com.playforge.playforge;

import java.io.*;
import java.nio.*;
import java.util.Arrays;

public final class LiveFrame414Test {
    private static int passes;
    private interface Checked { void run() throws Exception; }
    private static void check(boolean b){if(!b)throw new AssertionError();}
    private static void ok(String name,Checked c)throws Exception{c.run();passes++;System.out.println("PF414_JAVA_CASE_PASS "+name);}
    private static void bad(Checked c)throws Exception{
        try{c.run();throw new AssertionError("Expected IOException");}catch(IOException expected){}
    }
    private static final byte[] RGB=new byte[LiveFrame414.RGB_BYTES];
    static {
        RGB[0]=(byte)255;RGB[1]=0;RGB[2]=0;
        int end=RGB.length-3;RGB[end]=0;RGB[end+1]=(byte)255;RGB[end+2]=(byte)255;
    }
    private static byte[] packet(long seq){
        ByteBuffer b=ByteBuffer.allocate(LiveFrame414.FRAME_HEADER+RGB.length).order(ByteOrder.BIG_ENDIAN);
        b.putInt(0x50465331).putShort((short)1).putShort((short)56).putLong(seq);
        b.putShort((short)1280).putShort((short)720).putInt(RGB.length);
        b.put(LiveFrame414.hash(RGB)).put(RGB);
        return b.array();
    }
    private static InputStream in(long seq){return new ByteArrayInputStream(packet(seq));}
    private static void alter(byte[] packet,int offset,int value){ByteBuffer.wrap(packet).putInt(offset,value);}
    private static LiveFrame414.Frame read(LiveFrame414 s,long seq)throws IOException{return s.read(in(seq));}
    private static void rejection(byte[] fixture)throws Exception{
        LiveFrame414 s=new LiveFrame414();
        bad(()->s.read(new ByteArrayInputStream(fixture)));
        bad(()->read(s,1)); // terminal never accepts a later valid frame
    }
    private static void response(byte[] actual,long seq,int op,int x,int y){
        ByteBuffer b=ByteBuffer.allocate(24).order(ByteOrder.BIG_ENDIAN);
        b.putInt(0x50464131).putShort((short)1).putShort((short)24).putLong(seq);
        b.putShort((short)op).putShort((short)x).putShort((short)y).putShort((short)0);
        check(Arrays.equals(actual,b.array()));
    }
    public static void main(String[] args)throws Exception{
        ok("fragmented_full_frame_real_rgb_conversion",()->{
            LiveFrame414 s=new LiveFrame414();
            InputStream slow=new FilterInputStream(in(1)){
                public int read(byte[] b,int off,int len)throws IOException{return super.read(b,off,Math.min(len,4093));}
            };
            LiveFrame414.Frame f=s.read(slow);
            int[] argb=new int[1280*720];f.copyArgb(argb);
            check(argb[0]==0xffff0000&&argb[1]==0xff000000&&argb[argb.length-1]==0xff00ffff);
            ByteArrayOutputStream out=new ByteArrayOutputStream();
            s.respond(out,f,LiveFrame414.ACK,0,0);response(out.toByteArray(),1,0,0,0);
        });
        ok("unchanged_desktop_allowed_and_exact_tap",()->{
            LiveFrame414 s=new LiveFrame414();ByteArrayOutputStream out=new ByteArrayOutputStream();
            s.respond(out,read(s,1),LiveFrame414.ACK,0,0);out.reset();
            LiveFrame414.Frame f=read(s,2);
            s.respond(out,f,LiveFrame414.TAP,1279,719);response(out.toByteArray(),2,1,1279,719);
        });
        ok("stop_terminal",()->{
            LiveFrame414 s=new LiveFrame414();ByteArrayOutputStream out=new ByteArrayOutputStream();
            s.respond(out,read(s,1),LiveFrame414.STOP,0,0);response(out.toByteArray(),1,2,0,0);
            bad(()->read(s,2));
        });
        ok("invalid_magic",()->{byte[] p=packet(1);alter(p,0,0);rejection(p);});
        ok("invalid_protocol_version",()->{byte[] p=packet(1);p[5]=2;rejection(p);});
        ok("invalid_header_size",()->{byte[] p=packet(1);p[7]=55;rejection(p);});
        ok("invalid_initial_sequence",()->rejection(packet(2)));
        ok("negative_sequence",()->rejection(packet(-1)));
        ok("forged_dimension",()->{byte[] p=packet(1);p[16]=4;rejection(p);});
        ok("oversized_payload",()->{byte[] p=Arrays.copyOf(packet(1),56);alter(p,20,Integer.MAX_VALUE);rejection(p);});
        ok("short_payload",()->{byte[] p=Arrays.copyOf(packet(1),56);alter(p,20,3);rejection(p);});
        ok("digest_corruption",()->{byte[] p=packet(1);p[p.length-1]^=1;rejection(p);});
        ok("partial_header",()->rejection(Arrays.copyOf(packet(1),55)));
        ok("partial_payload",()->rejection(Arrays.copyOf(packet(1),56+1024)));
        ok("zero_progress",()->{
            LiveFrame414 s=new LiveFrame414();
            bad(()->s.read(new InputStream(){public int read(){return 0;} public int read(byte[] b,int o,int l){return 0;}}));
            bad(()->read(s,1));
        });
        ok("single_frame_backpressure",()->{
            LiveFrame414 s=new LiveFrame414();read(s,1);bad(()->read(s,2));
            bad(()->read(s,1));
        });
        ok("same_sequence_replay_rejected",()->{
            LiveFrame414 s=new LiveFrame414();s.respond(new ByteArrayOutputStream(),read(s,1),0,0,0);
            bad(()->read(s,1));bad(()->read(s,2));
        });
        ok("wrong_frame_identity_rejected",()->{
            LiveFrame414 a=new LiveFrame414(),b=new LiveFrame414();
            read(a,1);LiveFrame414.Frame fb=read(b,1);
            bad(()->a.respond(new ByteArrayOutputStream(),fb,0,0,0));bad(()->read(a,2));
        });
        ok("unknown_control",()->{LiveFrame414 s=new LiveFrame414();LiveFrame414.Frame f=read(s,1);bad(()->s.respond(new ByteArrayOutputStream(),f,3,0,0));});
        ok("illegal_ack_coordinates",()->{LiveFrame414 s=new LiveFrame414();LiveFrame414.Frame f=read(s,1);bad(()->s.respond(new ByteArrayOutputStream(),f,0,1,0));});
        ok("tap_outside_guest",()->{LiveFrame414 s=new LiveFrame414();LiveFrame414.Frame f=read(s,1);bad(()->s.respond(new ByteArrayOutputStream(),f,1,1280,719));});
        ok("write_failure_terminal",()->{
            LiveFrame414 s=new LiveFrame414();LiveFrame414.Frame f=read(s,1);
            bad(()->s.respond(new OutputStream(){public void write(int b)throws IOException{throw new IOException("fixture");}},f,0,0,0));
            bad(()->read(s,2));
        });
        ok("viewport_letterbox_and_precise_coords",()->{
            check(Arrays.equals(LiveFrame414.mapTap(0,60,1920,1200),new int[]{0,0}));
            check(Arrays.equals(LiveFrame414.mapTap(960,600,1920,1200),new int[]{640,360}));
            check(Arrays.equals(LiveFrame414.mapTap(1919.9,1139.9,1920,1200),new int[]{1279,719}));
            check(LiveFrame414.mapTap(0,59.9,1920,1200)==null);
            check(LiveFrame414.mapTap(0,1140,1920,1200)==null);
            check(LiveFrame414.mapTap(1919.9,1141,1920,1200)==null);
            check(LiveFrame414.mapTap(1920,600,1920,1200)==null);
            check(LiveFrame414.mapTap(-1,600,1920,1200)==null);
            check(LiveFrame414.mapTap(Double.NaN,0,1920,1200)==null);
            check(LiveFrame414.mapTap(0,0,0,720)==null);
            check(Arrays.equals(LiveFrame414.mapTap(640,360,1280,720),new int[]{640,360}));
        });
        System.out.println("PF414_JAVA_STRICT_FRAME_AND_VIEWPORT_TESTS_PASS count="+passes);
        check(passes==23);
    }
}
