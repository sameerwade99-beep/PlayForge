package com.playforge.playforge;

import java.io.*;
import java.nio.*;
import java.security.MessageDigest;
import java.util.*;

/** Host-JVM experimental parser timing. PFP2 checks shape only: no integrity,
 * no device/game/scanout FPS claim. Expected pixels independently checked
 * outside timed read calls. Production PFS2 parser compiled unchanged. */
public final class PerfTimedParser426Test {
    static final int W=1280,H=720,N=W*H*3,HDR=104,PFS2=0x50465332,PFP2=0x50465032;
    static final byte[] ZERO=new byte[32];
    static byte[] hash(byte[] b)throws Exception{return MessageDigest.getInstance("SHA-256").digest(b);}
    static void check(boolean x,String why){if(!x)throw new AssertionError(why);}
    static byte[] header(int magic,long seq,int kind,int count,int length,long base,byte[] baseSha,byte[] sha){
        ByteBuffer h=ByteBuffer.allocate(HDR).order(ByteOrder.BIG_ENDIAN);
        h.putInt(magic).putShort((short)2).putShort((short)HDR).putLong(seq).putShort((short)W).putShort((short)H)
        .putInt(length).putLong(base).put(baseSha).put(sha).putShort((short)kind).putShort((short)count).putInt(0);
        return h.array();
    }
    static void tile(byte[] rgb,int id,int seed){
        int x=(id%20)*64,y=(id/20)*64,h=Math.min(64,H-y);
        for(int r=0;r<h;r++)for(int k=0;k<64*3;k++)rgb[((y+r)*W+x)*3+k]=(byte)(seed+r*11+k*3);
    }
    static byte[] payload(byte[] rgb,int[] ids)throws Exception{
        ByteArrayOutputStream out=new ByteArrayOutputStream();
        DataOutputStream d=new DataOutputStream(out);
        for(int id:ids){int x=(id%20)*64,y=(id/20)*64,h=Math.min(64,H-y);d.writeShort(id);d.writeShort(0);
            for(int r=0;r<h;r++)d.write(rgb,((y+r)*W+x)*3,64*3);}
        d.flush();return out.toByteArray();
    }
    static byte[] pack(int magic,long seq,boolean key,byte[] rgb,byte[] baseSha,byte[] fullSha,int... ids)throws Exception{
        byte[] body=key?rgb:payload(rgb,ids);
        ByteArrayOutputStream out=new ByteArrayOutputStream(HDR+body.length);
        out.write(header(magic,seq,key?0:1,key?0:ids.length,body.length,key?0:seq-1,key||magic==PFP2?ZERO:baseSha,magic==PFP2?ZERO:fullSha));
        out.write(body);return out.toByteArray();
    }
    static void expected(byte[] rgb,int[] actual){
        for(int i=0;i<actual.length;i++){int p=i*3, v=0xff000000|((rgb[p]&255)<<16)|((rgb[p+1]&255)<<8)|(rgb[p+2]&255);if(v!=actual[i])throw new AssertionError("independent expected pixel mismatch at "+i);}
    }
    static void ack(byte[] b,long seq){
        ByteBuffer a=ByteBuffer.wrap(b);check(b.length==24&&a.getInt()==0x50464131&&a.getShort()==1&&a.getShort()==24&&a.getLong()==seq&&a.getLong()==0,"ACK exact");
    }
    static void rejectPerf(byte[] b)throws Exception{
        LiveDeltaPerfTimed426 p=new LiveDeltaPerfTimed426();
        try{p.read(new ByteArrayInputStream(b));throw new AssertionError("accepted malformed PFP2");}catch(IOException expected){}
        try{p.read(new ByteArrayInputStream(b));throw new AssertionError("terminal reuse");}catch(IOException expected){}
    }
    static void rejectAfterKey(byte[] key,byte[] bad)throws Exception{
        LiveDeltaPerfTimed426 p=new LiveDeltaPerfTimed426();
        LiveDeltaPerfTimed426.Frame f=p.read(new ByteArrayInputStream(key));p.respond(new ByteArrayOutputStream(),f,0,0,0);
        try{p.read(new ByteArrayInputStream(bad));throw new AssertionError("accepted malformed delta");}catch(IOException expected){}
    }
    static byte[] mutate(byte[] b,int index,int val){byte[] x=b.clone();x[index]=(byte)val;return x;}
    static void negatives()throws Exception{
        byte[] rgb=new byte[N];for(int i=0;i<N;i++)rgb[i]=(byte)(i*17);byte[] digest=hash(rgb);
        byte[] key=pack(PFP2,1,true,rgb,ZERO,digest);
        byte[] prod=pack(PFS2,1,true,rgb,ZERO,digest);
        rejectPerf(prod); // PFS2 cannot enter PFP2
        try{new LiveDeltaCalTimed426().read(new ByteArrayInputStream(key));throw new AssertionError("production accepted PFP2");}catch(IOException expected){}
        rejectPerf(mutate(key,32,1));rejectPerf(mutate(key,64,1));rejectPerf(mutate(key,100,1));rejectPerf(mutate(key,15,2));
        rejectPerf(mutate(key,23,1)); // incorrect declared key length
        rejectPerf(Arrays.copyOf(key,key.length-1));
        byte[] updated=rgb.clone();tile(updated,1,43);tile(updated,2,44);
        byte[] delta=pack(PFP2,2,false,updated,digest,hash(updated),1,2);
        rejectAfterKey(key,mutate(delta,32,1));rejectAfterKey(key,mutate(delta,64,1));
        rejectAfterKey(key,mutate(delta,31,0)); // incorrect base sequence
        rejectAfterKey(key,mutate(delta,HDR+3,1)); // tile reserved
        rejectAfterKey(key,pack(PFP2,2,false,updated,digest,hash(updated),2,1)); // order
        rejectAfterKey(key,pack(PFP2,2,false,updated,digest,hash(updated),1,1)); // duplicate
        rejectAfterKey(key,mutate(delta,HDR,1)); // out of range tile
        rejectAfterKey(key,Arrays.copyOf(delta,delta.length-1));
        LiveDeltaPerfTimed426 p=new LiveDeltaPerfTimed426();LiveDeltaPerfTimed426.Frame f=p.read(new ByteArrayInputStream(key));
        try{p.read(new ByteArrayInputStream(delta));throw new AssertionError("accepted second pending");}catch(IOException expected){}
        p=new LiveDeltaPerfTimed426();f=p.read(new ByteArrayInputStream(key));p.respond(new ByteArrayOutputStream(),f,0,0,0);
        try{p.respond(new ByteArrayOutputStream(),f,0,0,0);throw new AssertionError("accepted duplicate ACK");}catch(IOException expected){}
        // This variant intentionally cannot detect payload tampering. Show
        // actual changed pixels are detectable by independent comparator, not parser.
        byte[] corrupt=key.clone();corrupt[HDR]^=1;p=new LiveDeltaPerfTimed426();
        f=p.read(new ByteArrayInputStream(corrupt));int[] out=new int[W*H];f.copyArgb(out);
        boolean different=false;try{expected(rgb,out);}catch(AssertionError e){different=true;}check(different,"independent comparator missed corruption");
        System.out.println("PF426_PFP2_STRUCTURAL_NEGATIVES_PASS count=18 payload_tamper_NOT_detected_by_parser=1 independent_expected_pixels_detected=1 no_integrity_certification=1");
    }
    static void timing()throws Exception{
        long[][][] ns=new long[2][3][120];int[][] count=new int[2][3];int[] pixA=new int[W*H],pixB=new int[W*H];
        for(int pass=0;pass<4;pass++){
            LiveDeltaCalTimed426 a=new LiveDeltaCalTimed426();LiveDeltaPerfTimed426 b=new LiveDeltaPerfTimed426();byte[] baseSha=ZERO;byte[] rgb=new byte[N];
            for(int seq=1;seq<=120;seq++){
                boolean key=seq==1||seq%30==0;int category=key?0:seq%5==0?2:1;int[] ids;
                if(key){for(int i=0;i<N;i++)rgb[i]=(byte)(i*17+seq*31);ids=new int[0];}
                else if(category==2){ids=new int[0];}
                else{int nt=seq%3==0?16:seq%3==1?4:1;ids=new int[nt];for(int i=0;i<nt;i++){ids[i]=(seq*7+i)%240;}Arrays.sort(ids);for(int id:ids)tile(rgb,id,seq*71+id);}
                byte[] fullSha=hash(rgb);byte[] pa=pack(PFS2,seq,key,rgb,baseSha,fullSha,ids),pb=pack(PFP2,seq,key,rgb,baseSha,fullSha,ids);
                check(pa.length==pb.length&&Arrays.equals(Arrays.copyOfRange(pa,HDR,pa.length),Arrays.copyOfRange(pb,HDR,pb.length)),"wire bodies differ");
                ByteArrayInputStream ia=new ByteArrayInputStream(pa),ib=new ByteArrayInputStream(pb);LiveDeltaCalTimed426.Frame fa;LiveDeltaPerfTimed426.Frame fb;long aNs,bNs,start;
                if((seq+pass)%2==0){start=System.nanoTime();fa=a.read(ia);aNs=System.nanoTime()-start;start=System.nanoTime();fb=b.read(ib);bNs=System.nanoTime()-start;}
                else{start=System.nanoTime();fb=b.read(ib);bNs=System.nanoTime()-start;start=System.nanoTime();fa=a.read(ia);aNs=System.nanoTime()-start;}
                check(ia.available()==0&&ib.available()==0&&fa.sequence==seq&&fb.sequence==seq&&fa.kind==fb.kind&&fa.changedTiles==fb.changedTiles,"parsed fields/consumption");
                // No timed full hash on PFP2, but independent exact pixels here.
                fa.copyArgb(pixA);fb.copyArgb(pixB);expected(rgb,pixA);expected(rgb,pixB);
                ByteArrayOutputStream oa=new ByteArrayOutputStream(),ob=new ByteArrayOutputStream();
                a.respond(oa,fa,0,0,0);b.respond(ob,fb,0,0,0);ack(oa.toByteArray(),seq);ack(ob.toByteArray(),seq);
                if(pass==3){ns[0][category][count[0][category]++]=aNs;ns[1][category][count[1][category]++]=bNs;}
                baseSha=fullSha;
            }
        }
        for(int c=0;c<3;c++){
            String label=c==0?"key":c==1?"changed":"static";check(count[0][c]==count[1][c]&&count[0][c]>0,"count");
            for(int mode=0;mode<2;mode++){int n=count[mode][c];long[] values=Arrays.copyOf(ns[mode][c],n);Arrays.sort(values);long sum=0;for(long v:values)sum+=v;
                System.out.printf(Locale.ROOT,"PF426_HOST_PARSE_ONLY mode=%s kind=%s parsed=%d mean_us=%.3f p50_us=%.3f p95_us=%.3f no_game_fps_claim=1 integrity=%s%n",mode==0?"PFS2":"PFP2",label,n,sum/(1000.0*n),values[(n-1)/2]/1000.0,values[(int)Math.ceil(n*.95)-1]/1000.0,mode==0?"full_digest":"NOT_CHECKED");
            }
        }
        System.out.println("PF426_INDEPENDENT_EXPECTED_PIXELS_EQUAL_OUTSIDE_TIMING parsed_modes=2 measured_frames_each=120 warmup_frames_each=360");
    }
    public static void main(String[] args)throws Exception{negatives();timingBounded();}
    static void timingBounded()throws Exception{
        byte[] rgb=new byte[N];for(int i=0;i<N;i++)rgb[i]=(byte)(i*17);byte[] prior=ZERO;LiveDeltaCalTimed426 cal=new LiveDeltaCalTimed426();LiveDeltaPerfTimed426 no=new LiveDeltaPerfTimed426();int[] a=new int[W*H],b=new int[W*H];
        for(int i=1;i<=3;i++){if(i==2)tile(rgb,1,47);boolean key=i==1;int[] ids=i==2?new int[]{1}:new int[0];byte[] digest=hash(rgb);
            LiveDeltaCalTimed426.Frame x=cal.read(new ByteArrayInputStream(pack(PFS2,i,key,rgb,prior,digest,ids)));LiveDeltaPerfTimed426.Frame y=no.read(new ByteArrayInputStream(pack(PFP2,i,key,rgb,prior,digest,ids)));
            check(x.timing.senderVerifyCalls==(i<3?1:0)&&y.timing.senderVerifyCalls==0&&y.timing.senderVerifyNs==0,"sender SHA only calibration");
            for(PerfReadTiming426.Snapshot t:new PerfReadTiming426.Snapshot[]{x.timing,y.timing})check(t.waitFirstNs+t.transferNs+t.reconstructNs+t.senderVerifyNs+t.overheadNs==t.endNs-t.startNs&&t.positiveReads>=2,"disjoint timing and one-byte initial read");
            x.copyArgb(a);y.copyArgb(b);expected(rgb,a);expected(rgb,b);cal.respond(new ByteArrayOutputStream(),x,0,0,0);no.respond(new ByteArrayOutputStream(),y,0,0,0);prior=digest;
        }
        System.out.println("PF426_TIMED_CLONE_STRUCTURAL_AND_DISJOINT_STAGES_PASS frames_per_mode=3 no_game_fps_claim=1");
    }
}
