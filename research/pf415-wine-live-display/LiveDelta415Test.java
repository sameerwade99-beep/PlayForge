package com.playforge.playforge;

import java.io.*;
import java.nio.*;
import java.util.Arrays;

public final class LiveDelta415Test {
    private static int count;
    private interface Checked{void run()throws Exception;}
    private static void check(boolean b){if(!b)throw new AssertionError();}
    private static void ok(String name,Checked body)throws Exception{
        body.run();count++;System.out.println("PF415_DELTA_CASE_PASS "+name);
    }
    private static void bad(Checked body)throws Exception{
        try{body.run();throw new AssertionError("Expected IOException");}catch(IOException expected){}
    }
    private static final int W=1280,H=720,RGB=W*H*3;
    private static final byte[] BLACK=new byte[RGB],ZERO=new byte[32];
    private static byte[] header(long seq,long baseSeq,int kind,int tiles,int payload,byte[] base,byte[] full){
        return ByteBuffer.allocate(104).order(ByteOrder.BIG_ENDIAN).putInt(0x50465332)
            .putShort((short)2).putShort((short)104).putLong(seq)
            .putShort((short)W).putShort((short)H).putInt(payload).putLong(baseSeq)
            .put(base).put(full).putShort((short)kind).putShort((short)tiles).putInt(0).array();
    }
    private static byte[] join(byte[] a,byte[] b){
        byte[] both=Arrays.copyOf(a,a.length+b.length);System.arraycopy(b,0,both,a.length,b.length);return both;
    }
    private static byte[] key(long seq,byte[] rgb){
        return join(header(seq,0,0,0,RGB,ZERO,LiveFrame414.hash(rgb)),rgb);
    }
    private static byte[] staticDelta(long seq,byte[] base){
        byte[] h=LiveFrame414.hash(base);
        return header(seq,seq-1,1,0,0,h,h);
    }
    private static int x(int tile){return tile%20*64;}
    private static int y(int tile){return tile/20*64;}
    private static int ht(int tile){return Math.min(64,H-y(tile));}
    private static void fill(byte[] rgb,int tile,int r,int g,int b){
        for(int j=0;j<ht(tile);j++)for(int i=0;i<64;i++){
            int p=((y(tile)+j)*W+x(tile)+i)*3;
            rgb[p]=(byte)r;rgb[p+1]=(byte)g;rgb[p+2]=(byte)b;
        }
    }
    private static byte[] tiles(byte[] rgb,int... ids)throws IOException{
        ByteArrayOutputStream bytes=new ByteArrayOutputStream();
        DataOutputStream out=new DataOutputStream(bytes);
        for(int id:ids){
            out.writeShort(id);out.writeShort(0);
            for(int row=0;row<ht(id);row++)out.write(rgb,((y(id)+row)*W+x(id))*3,64*3);
        }
        return bytes.toByteArray();
    }
    private static byte[] delta(long seq,byte[] base,byte[] full,int... ids)throws IOException{
        byte[] p=tiles(full,ids);
        return join(header(seq,seq-1,1,ids.length,p.length,LiveFrame414.hash(base),LiveFrame414.hash(full)),p);
    }
    private static LiveDelta415.Frame read(LiveDelta415 s,byte[] p)throws IOException{
        return s.read(new ByteArrayInputStream(p));
    }
    private static byte[] ack(LiveDelta415 s,LiveDelta415.Frame f,int op,int x,int y)throws IOException{
        ByteArrayOutputStream out=new ByteArrayOutputStream();s.respond(out,f,op,x,y);return out.toByteArray();
    }
    private static void expectAck(byte[] a,long seq,int op,int x,int y){
        ByteBuffer h=ByteBuffer.allocate(24).order(ByteOrder.BIG_ENDIAN).putInt(0x50464131)
            .putShort((short)1).putShort((short)24).putLong(seq)
            .putShort((short)op).putShort((short)x).putShort((short)y).putShort((short)0);
        check(Arrays.equals(a,h.array()));
    }
    private static LiveDelta415 seeded()throws IOException{
        LiveDelta415 s=new LiveDelta415();ack(s,read(s,key(1,BLACK)),0,0,0);return s;
    }
    private static void reject(LiveDelta415 s,byte[] p)throws Exception{
        bad(()->read(s,p));bad(()->read(s,key(2,BLACK)));
    }
    private static void putInt(byte[] p,int o,int v){ByteBuffer.wrap(p).putInt(o,v);}
    private static void putShort(byte[] p,int o,int v){ByteBuffer.wrap(p).putShort(o,(short)v);}
    private static void putLong(byte[] p,int o,long v){ByteBuffer.wrap(p).putLong(o,v);}
    public static void main(String[] args)throws Exception{
        ok("keyframe_exact_full_color_and_ack",()->{
            LiveDelta415 s=new LiveDelta415();byte[] rgb=BLACK.clone();
            rgb[0]=(byte)255;rgb[RGB-1]=(byte)255;
            LiveDelta415.Frame f=read(s,key(1,rgb));
            int[] pixels=new int[W*H];f.copyArgb(pixels);
            check(f.sequence==1&&f.kind==0&&f.wirePayload==RGB&&pixels[0]==0xffff0000&&pixels[pixels.length-1]==0xff0000ff);
            expectAck(ack(s,f,0,0,0),1,0,0,0);
        });
        ok("exact_64x64_and_last_16px_edge_reconstruction",()->{
            LiveDelta415 s=seeded();byte[] rgb=BLACK.clone();fill(rgb,0,255,1,2);fill(rgb,239,3,254,4);
            LiveDelta415.Frame f=read(s,delta(2,BLACK,rgb,0,239));
            int[] p=new int[W*H];f.copyArgb(p);
            check(p[0]==0xffff0102&&p[64]==0xff000000&&p[p.length-1]==0xff03fe04);
            check(f.changedTiles==2&&f.wirePayload==4+64*64*3+4+64*16*3);
            expectAck(ack(s,f,1,1279,719),2,1,1279,719);
        });
        ok("static_delta_valid_and_stop",()->{
            LiveDelta415 s=seeded();LiveDelta415.Frame f=read(s,staticDelta(2,BLACK));
            check(f.kind==1&&f.changedTiles==0&&f.wirePayload==0);
            expectAck(ack(s,f,2,0,0),2,2,0,0);bad(()->read(s,key(3,BLACK)));
        });
        ok("base_advances_only_after_successful_ack",()->{
            LiveDelta415 s=seeded();byte[] rgb=BLACK.clone();fill(rgb,3,9,8,7);
            LiveDelta415.Frame f=read(s,delta(2,BLACK,rgb,3));ack(s,f,0,0,0);
            LiveDelta415.Frame h=read(s,staticDelta(3,rgb));check(h.sequence==3);ack(s,h,0,0,0);
            LiveDelta415.Frame k=read(s,key(4,BLACK));check(k.kind==0);
        });
        ok("fragmented_key_and_delta",()->{
            LiveDelta415 s=new LiveDelta415();
            InputStream chopped=new FilterInputStream(new ByteArrayInputStream(key(1,BLACK))){
                public int read(byte[] b,int o,int l)throws IOException{return super.read(b,o,Math.min(l,997));}
            };
            ack(s,s.read(chopped),0,0,0);
            byte[] rgb=BLACK.clone();fill(rgb,239,3,2,1);
            InputStream chopped2=new FilterInputStream(new ByteArrayInputStream(delta(2,BLACK,rgb,239))){
                public int read(byte[] b,int o,int l)throws IOException{return super.read(b,o,Math.min(l,11));}
            };
            check(s.read(chopped2).wirePayload==3076);
        });
        ok("delta_without_key_rejected",()->reject(new LiveDelta415(),staticDelta(1,BLACK)));
        ok("wrong_magic",()->{byte[] p=key(1,BLACK);putInt(p,0,0);reject(new LiveDelta415(),p);});
        ok("wrong_version",()->{byte[] p=key(1,BLACK);putShort(p,4,1);reject(new LiveDelta415(),p);});
        ok("wrong_header_size",()->{byte[] p=key(1,BLACK);putShort(p,6,103);reject(new LiveDelta415(),p);});
        ok("wrong_dimensions",()->{byte[] p=key(1,BLACK);putShort(p,16,1279);reject(new LiveDelta415(),p);});
        ok("keyframe_forged_base",()->{byte[] p=key(1,BLACK);putLong(p,24,1);reject(new LiveDelta415(),p);});
        ok("keyframe_wrong_declared_length",()->{byte[] p=Arrays.copyOf(key(1,BLACK),104);putInt(p,20,Integer.MAX_VALUE);reject(new LiveDelta415(),p);});
        ok("keyframe_bad_digest",()->{byte[] p=key(1,BLACK);p[p.length-1]=1;reject(new LiveDelta415(),p);});
        ok("delta_base_sequence_mismatch",()->{byte[] p=staticDelta(2,BLACK);putLong(p,24,0);reject(seeded(),p);});
        ok("delta_base_digest_mismatch",()->{byte[] p=staticDelta(2,BLACK);p[32]^=1;reject(seeded(),p);});
        ok("delta_zero_payload_bad_digest",()->{byte[] p=staticDelta(2,BLACK);p[64]^=1;reject(seeded(),p);});
        ok("delta_oversize_must_use_keyframe",()->{byte[] p=staticDelta(2,BLACK);putInt(p,20,RGB);putShort(p,98,1);reject(seeded(),p);});
        ok("delta_count_over_240",()->{byte[] p=staticDelta(2,BLACK);putInt(p,20,2000000);putShort(p,98,241);reject(seeded(),p);});
        ok("delta_nonzero_reserved_header",()->{byte[] p=staticDelta(2,BLACK);putInt(p,100,1);reject(seeded(),p);});
        ok("delta_duplicate_tile",()->{byte[] rgb=BLACK.clone();fill(rgb,1,1,2,3);reject(seeded(),delta(2,BLACK,rgb,1,1));});
        ok("delta_out_of_order_tile",()->{byte[] rgb=BLACK.clone();fill(rgb,1,1,2,3);fill(rgb,2,1,2,3);reject(seeded(),delta(2,BLACK,rgb,2,1));});
        ok("delta_out_of_range_tile",()->{byte[] rgb=BLACK.clone();fill(rgb,0,1,2,3);byte[] p=delta(2,BLACK,rgb,0);putShort(p,104,240);reject(seeded(),p);});
        ok("delta_tile_reserved_nonzero",()->{byte[] rgb=BLACK.clone();fill(rgb,0,1,2,3);byte[] p=delta(2,BLACK,rgb,0);putShort(p,106,1);reject(seeded(),p);});
        ok("delta_declared_length_too_small",()->{byte[] rgb=BLACK.clone();fill(rgb,0,1,2,3);byte[] p=delta(2,BLACK,rgb,0);putInt(p,20,3076);reject(seeded(),p);});
        ok("delta_declared_trailing_bytes",()->{byte[] rgb=BLACK.clone();fill(rgb,239,1,2,3);byte[] p=delta(2,BLACK,rgb,239);putInt(p,20,3077);reject(seeded(),p);});
        ok("delta_partial_payload",()->{byte[] rgb=BLACK.clone();fill(rgb,239,1,2,3);byte[] p=delta(2,BLACK,rgb,239);reject(seeded(),Arrays.copyOf(p,p.length-1));});
        ok("delta_bad_reconstructed_digest",()->{byte[] rgb=BLACK.clone();fill(rgb,239,1,2,3);byte[] p=delta(2,BLACK,rgb,239);p[p.length-1]^=1;reject(seeded(),p);});
        ok("replayed_sequence",()->reject(seeded(),key(1,BLACK)));
        ok("single_inflight_backpressure",()->{LiveDelta415 s=seeded();read(s,staticDelta(2,BLACK));reject(s,key(3,BLACK));});
        ok("wrong_frame_identity",()->{LiveDelta415 a=seeded(),b=seeded();read(a,staticDelta(2,BLACK));LiveDelta415.Frame f=read(b,staticDelta(2,BLACK));bad(()->ack(a,f,0,0,0));bad(()->read(a,key(3,BLACK)));});
        ok("ack_io_failure_is_terminal",()->{
            LiveDelta415 s=seeded();LiveDelta415.Frame f=read(s,staticDelta(2,BLACK));
            bad(()->s.respond(new OutputStream(){public void write(int b)throws IOException{throw new IOException("fixture");}},f,0,0,0));
            bad(()->read(s,key(3,BLACK)));
        });
        ok("tap_bounds_and_noncontrol",()->{
            LiveDelta415 s=seeded();LiveDelta415.Frame f=read(s,staticDelta(2,BLACK));bad(()->ack(s,f,1,1280,0));
            LiveDelta415 t=seeded();LiveDelta415.Frame g=read(t,staticDelta(2,BLACK));bad(()->ack(t,g,3,0,0));
            LiveDelta415 u=seeded();LiveDelta415.Frame h=read(u,staticDelta(2,BLACK));bad(()->ack(u,h,0,1,0));
        });
        System.out.println("PF415_JAVA_STRICT_KEYFRAME_DELTA_TESTS_PASS count="+count);
        check(count==32);
    }
}
