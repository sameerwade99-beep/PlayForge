package com.playforge.playforge;

import java.io.*;
import java.nio.*;
import java.util.*;

public final class DirtyArgb424Test {
    static final int W=1280,H=720,PIX=W*H,RGB=PIX*3;
    static final byte[] ZERO=new byte[32];
    static int passes;
    static volatile int sink;
    interface Checked{void go()throws Exception;}
    static void check(boolean b,String why){if(!b)throw new AssertionError(why);}
    static void pass(String n,Checked c)throws Exception{c.go();passes++;System.out.println("PF424_DIRTY_CASE_PASS "+n);}
    static byte[] packet(long seq,int kind,byte[] base,byte[] rgb,int...ids)throws IOException{
        ByteArrayOutputStream payload=new ByteArrayOutputStream();
        if(kind==LiveDelta415.KEY)payload.write(rgb);
        else{
            DataOutputStream out=new DataOutputStream(payload);
            for(int id:ids){
                out.writeShort(id);out.writeShort(0);
                int x=(id%20)*64,y=(id/20)*64,h=Math.min(64,H-y);
                for(int j=0;j<h;j++)out.write(rgb,((y+j)*W+x)*3,64*3);
            }
        }
        byte[] body=payload.toByteArray();
        ByteBuffer h=ByteBuffer.allocate(104).order(ByteOrder.BIG_ENDIAN);
        h.putInt(0x50465332).putShort((short)2).putShort((short)104).putLong(seq)
            .putShort((short)W).putShort((short)H).putInt(body.length).putLong(kind==0?0:seq-1)
            .put(kind==0?ZERO:LiveFrame414.hash(base)).put(LiveFrame414.hash(rgb))
            .putShort((short)kind).putShort((short)ids.length).putInt(0);
        ByteArrayOutputStream p=new ByteArrayOutputStream();p.write(h.array());p.write(body);return p.toByteArray();
    }
    static LiveDelta415.Frame read(LiveDelta415 parser,byte[] p)throws IOException{return parser.read(new ByteArrayInputStream(p));}
    static void ack(LiveDelta415 s,LiveDelta415.Frame f)throws IOException{
        ByteArrayOutputStream o=new ByteArrayOutputStream();s.respond(o,f,0,0,0);
        ByteBuffer b=ByteBuffer.wrap(o.toByteArray()).order(ByteOrder.BIG_ENDIAN);
        check(b.remaining()==24&&b.getInt()==0x50464131&&b.getShort()==1&&b.getShort()==24&&b.getLong()==f.sequence
            &&b.getShort()==0&&b.getShort()==0&&b.getShort()==0&&b.getShort()==0,"exact ACK");
    }
    static void fill(byte[] rgb,int id,int color){
        int x=(id%20)*64,y=(id/20)*64,h=Math.min(64,H-y);
        for(int j=0;j<h;j++)for(int i=0;i<64;i++){
            int p=((y+j)*W+x+i)*3;
            rgb[p]=(byte)(color>>>16);rgb[p+1]=(byte)(color>>>8);rgb[p+2]=(byte)color;
        }
    }
    static void copyRegions(int[] argb,int[] bitmap,LiveDelta415.Update update){
        int count=0;
        for(int i=0;i<update.regionCount();i++){
            LiveDelta415.Region r=update.region(i);
            check(r.width>0&&r.height>0&&r.x>=0&&r.y>=0&&r.x+r.width<=W&&r.y+r.height<=H,"region bounds");
            count+=r.width*r.height;
            if(r.width==W){System.arraycopy(argb,r.y*W,bitmap,r.y*W,r.width*r.height);}
            else for(int row=0;row<r.height;row++){
                int off=(r.y+row)*W+r.x;System.arraycopy(argb,off,bitmap,off,r.width);
            }
        }
        check(count==update.convertedPixels,"exact converted area");
    }
    static class State{
        final LiveDelta415 p=new LiveDelta415();
        byte[] rgb=new byte[RGB];long seq=0;
        final int[] argb=new int[PIX],bitmap=new int[PIX],ref=new int[PIX];
        State()throws Exception{new Random(42).nextBytes(rgb);key();}
        void key()throws Exception{
            LiveDelta415.Frame f=read(p,packet(++seq,0,null,rgb));
            LiveDelta415.Update u=f.updateArgb(argb,seq-1,false);
            check(u.full&&u.convertedPixels==PIX&&u.regionCount()==1,"key full");
            copyRegions(argb,bitmap,u);eq(f);ack(p,f);
        }
        void eq(LiveDelta415.Frame f){
            f.copyArgb(ref);
            check(Arrays.equals(argb,ref)&&Arrays.equals(bitmap,ref),"full exact pixel equality");
        }
        LiveDelta415.Update change(boolean reset,long prior,int...ids)throws Exception{
            byte[] next=rgb.clone();
            for(int i:ids)fill(next,i,0xff000000 | ((int)(seq*1234567+i*47377)&0xffffff));
            LiveDelta415.Frame f=read(p,packet(++seq,1,rgb,next,ids));
            LiveDelta415.Update u=f.updateArgb(argb,prior,reset);
            copyRegions(argb,bitmap,u);
            eq(f);ack(p,f);rgb=next;return u;
        }
    }
    static int[] ids(int count,int seed){
        ArrayList<Integer> list=new ArrayList<>();for(int i=0;i<240;i++)list.add(i);
        Collections.shuffle(list,new Random(seed));
        return list.subList(0,count).stream().mapToInt(Integer::intValue).sorted().toArray();
    }
    static void benchmark(int count)throws Exception{
        State s=new State();byte[] full=s.rgb.clone();int[] ids=ids(count,123+count);
        for(int id:ids)fill(full,id,0xffe34a19+id);
        LiveDelta415.Frame f=read(s.p,packet(2,1,s.rgb,full,ids));
        int[] a=s.argb.clone(),ab=s.bitmap.clone(),whole=new int[PIX],wholeBitmap=new int[PIX];
        long[] fullTimes=new long[41],dirtyTimes=new long[41],fullConvert=new long[41],dirtyConvert=new long[41];
        int area=0,regions=0;
        for(int i=-25;i<41;i++){
            // Alternate order to reduce hot-cache/order bias. Full RGB SHA
            // and parser are outside timing and remain mandatory on both paths.
            for(int j=0;j<2;j++){
                if(((i+j)&1)==0){
                    long start=System.nanoTime();f.copyArgb(whole);long mid=System.nanoTime();
                    System.arraycopy(whole,0,wholeBitmap,0,PIX);long end=System.nanoTime();
                    if(i>=0){fullTimes[i]=end-start;fullConvert[i]=mid-start;}
                    sink^=wholeBitmap[(i+25)*997%PIX];
                }else{
                    long start=System.nanoTime();LiveDelta415.Update u=f.updateArgb(a,1,false);long mid=System.nanoTime();
                    copyRegions(a,ab,u);long end=System.nanoTime();
                    if(i>=0){dirtyTimes[i]=end-start;dirtyConvert[i]=mid-start;}
                    area=u.convertedPixels;regions=u.regionCount();sink^=ab[(i+25)*997%PIX];
                }
            }
        }
        check(Arrays.equals(a,whole)&&Arrays.equals(ab,wholeBitmap),"benchmark exact equality");
        Arrays.sort(fullTimes);Arrays.sort(dirtyTimes);Arrays.sort(fullConvert);Arrays.sort(dirtyConvert);
        System.out.printf(Locale.ROOT,"PF424_HOST_CPU_ONLY tiles=%d pixels=%d regions=%d full_convert_us=%.1f dirty_convert_us=%.1f full_copy_us=%.1f dirty_copy_us=%.1f full_p95_copy_us=%.1f dirty_p95_copy_us=%.1f%n",
            count,area,regions,fullConvert[20]/1000.0,dirtyConvert[20]/1000.0,fullTimes[20]/1000.0,dirtyTimes[20]/1000.0,fullTimes[38]/1000.0,dirtyTimes[38]/1000.0);
    }
    public static void main(String[] a)throws Exception{
        pass("full_key_and_reference",()->{new State();});
        pass("single_tile_exact",()->{State s=new State();LiveDelta415.Update u=s.change(false,s.seq,0);check(!u.full&&u.convertedPixels==4096&&u.regionCount()==1,"one tile");});
        pass("bottom_edge_partial",()->{State s=new State();LiveDelta415.Update u=s.change(false,s.seq,239);check(u.convertedPixels==1024&&u.region(0).x==1216&&u.region(0).y==704&&u.region(0).height==16,"edge");});
        pass("horizontal_merge_and_no_cross_row",()->{State s=new State();LiveDelta415.Update u=s.change(false,s.seq,0,1,19,20,21,238,239);check(u.regionCount()==4&&u.region(0).width==128&&u.region(1).width==64&&u.region(2).width==128&&u.region(3).height==16,"runs");});
        pass("static_skip_same_verified_base",()->{State s=new State();LiveDelta415.Update u=s.change(false,s.seq);check(!u.full&&u.regionCount()==0&&u.convertedPixels==0,"static");});
        pass("static_reset_replays_full",()->{State s=new State();Arrays.fill(s.argb,0);Arrays.fill(s.bitmap,0);LiveDelta415.Update u=s.change(true,s.seq);check(u.full&&u.convertedPixels==PIX,"reset");});
        pass("nonadjacent_base_replays_full",()->{State s=new State();Arrays.fill(s.argb,0);Arrays.fill(s.bitmap,0);LiveDelta415.Update u=s.change(false,0,1);check(u.full&&u.convertedPixels==PIX,"wrong base");});
        pass("key_after_changed_delta_replays_full",()->{State s=new State();s.change(false,s.seq,42,99);new Random(43).nextBytes(s.rgb);s.key();});
        pass("random_mixed_sequence_exact_pixels",()->{
            State s=new State();Random r=new Random(424);
            for(int i=0;i<60;i++){
                if(i%13==0){new Random(i).nextBytes(s.rgb);s.key();}
                else {int count=i%9==0?0:1+r.nextInt(80);int[] ids=ids(count,i);LiveDelta415.Update u=s.change(i%11==0,s.seq,ids);if(i%11!=0&&count<=64)check(!u.full,"sparse dirty");}
            }
        });
        pass("dense_delta_adaptive_full",()->{State s=new State();LiveDelta415.Update u=s.change(false,s.seq,ids(200,42));check(u.full&&u.fallbackFull&&u.convertedPixels==PIX,"dense fallback");});
        pass("fragmented_delta_adaptive_full",()->{State s=new State();int[] ids=new int[65];for(int i=0;i<65;i++)ids[i]=i*2;LiveDelta415.Update u=s.change(false,s.seq,ids);check(u.full&&u.fallbackFull&&u.convertedPixels==PIX,"fragment fallback");});
        pass("malformed_digest_never_exposes_dirty_frame",()->{
            State s=new State();byte[] next=s.rgb.clone();fill(next,3,123);byte[] p=packet(2,1,s.rgb,next,3);p[p.length-1]^=1;
            int[] snapshot=s.argb.clone();
            try{read(s.p,p);throw new AssertionError("bad digest accepted");}catch(IOException expected){}
            check(Arrays.equals(snapshot,s.argb),"no presentation mutation");
            try{read(s.p,packet(2,1,s.rgb,next,3));throw new AssertionError("terminal parser reused");}catch(IOException expected){}
        });
        pass("invalid_argb_buffer_rejected",()->{
            State s=new State();LiveDelta415.Frame f=read(s.p,packet(2,1,s.rgb,s.rgb));
            try{f.updateArgb(new int[1],1,false);throw new AssertionError("size accepted");}catch(IllegalArgumentException expected){}
        });
        System.out.println("PF424_DIRTY_PIXEL_TESTS_PASS count="+passes);
        check(passes==13,"test count");
        for(int n:new int[]{1,4,16,64,120,200})benchmark(n);
    }
}
