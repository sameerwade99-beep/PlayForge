package com.playforge.playforge;

import java.io.EOFException;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

/**
 * Research PF414: strict fixed 720p local display transport. No Android I/O,
 * permission, socket creation or lifecycle assertions here. Caller owns one
 * authenticated private peer, deadline-aware bounded input and one frame worker.
 * Never ACK before surface submission; UI acceptance is not screen scan-out/FPS.
 */
final class LiveFrame414 {
    static final int WIDTH=1280, HEIGHT=720, RGB_BYTES=WIDTH*HEIGHT*3;
    static final int FRAME_HEADER=56, CONTROL_HEADER=24;
    static final int FRAME_MAGIC=0x50465331, CONTROL_MAGIC=0x50464131;
    static final int ACK=0,TAP=1,STOP=2;
    private long next=1;
    private Frame pending;
    private boolean terminal;

    static final class Frame {
        final long sequence;
        private final byte[] rgb;
        private Frame(long sequence,byte[] rgb){this.sequence=sequence;this.rgb=rgb;}
        void copyArgb(int[] argb) {
            if(argb.length!=WIDTH*HEIGHT)throw new IllegalArgumentException("Surface buffer size");
            for(int i=0;i<argb.length;i++){
                int p=i*3;
                argb[i]=0xff000000|((rgb[p]&255)<<16)|((rgb[p+1]&255)<<8)|(rgb[p+2]&255);
            }
        }
    }
    private void active() throws IOException {
        if(terminal)throw new IOException("Live stream closed");
    }
    private IOException failure(String reason){
        terminal=true;pending=null;
        return new IOException(reason);
    }
    private void readFully(InputStream in,byte[] bytes) throws IOException {
        int n=0;
        while(n<bytes.length){
            int got=in.read(bytes,n,bytes.length-n);
            if(got<0)throw new EOFException("Incomplete live frame");
            if(got==0||got>bytes.length-n)throw new IOException("Invalid live stream progress");
            n+=got;
        }
    }
    static byte[] hash(byte[] data){
        try{return MessageDigest.getInstance("SHA-256").digest(data);}
        catch(NoSuchAlgorithmException impossible){throw new AssertionError(impossible);}
    }
    Frame read(InputStream in) throws IOException {
        active();
        if(pending!=null)throw failure("Unacknowledged live frame");
        try{
            byte[] header=new byte[FRAME_HEADER];readFully(in,header);
            ByteBuffer h=ByteBuffer.wrap(header).order(ByteOrder.BIG_ENDIAN);
            if(h.getInt()!=FRAME_MAGIC || h.getShort()!=1 || h.getShort()!=FRAME_HEADER)
                throw failure("Invalid live frame header");
            long seq=h.getLong();
            if(seq!=next||seq<=0||seq==Long.MAX_VALUE)throw failure("Invalid live frame sequence");
            if((h.getShort()&65535)!=WIDTH||(h.getShort()&65535)!=HEIGHT||h.getInt()!=RGB_BYTES)
                throw failure("Invalid live frame dimensions/length");
            byte[] expected=new byte[32];h.get(expected);
            byte[] rgb=new byte[RGB_BYTES];readFully(in,rgb);
            if(!MessageDigest.isEqual(expected,hash(rgb)))throw failure("Live frame digest mismatch");
            pending=new Frame(seq,rgb);return pending;
        }catch(IOException e){terminal=true;pending=null;throw e;}
    }
    void respond(OutputStream out,Frame shown,int op,int x,int y) throws IOException {
        active();
        if(shown==null||shown!=pending)throw failure("Response frame identity mismatch");
        if(op<ACK||op>STOP)throw failure("Unknown live control");
        if(op==TAP){
            if(x<0||x>=WIDTH||y<0||y>=HEIGHT)throw failure("Tap outside live viewport");
        }else if(x!=0||y!=0)throw failure("Unexpected live control coordinates");
        try{
            ByteBuffer h=ByteBuffer.allocate(CONTROL_HEADER).order(ByteOrder.BIG_ENDIAN);
            h.putInt(CONTROL_MAGIC).putShort((short)1).putShort((short)CONTROL_HEADER);
            h.putLong(shown.sequence).putShort((short)op).putShort((short)x).putShort((short)y).putShort((short)0);
            out.write(h.array());out.flush();
            pending=null;
            if(op==STOP){terminal=true;}else{next++;}
        }catch(IOException e){terminal=true;pending=null;throw e;}
    }
    /** Map a touch only inside an explicitly aspect-fitted surface. Letterbox
     * touches are rejected (not clamped into the guest). */
    static int[] mapTap(double x,double y,int vw,int vh){
        if(vw<=0||vh<=0||!Double.isFinite(x)||!Double.isFinite(y))return null;
        double scale=Math.min((double)vw/WIDTH,(double)vh/HEIGHT);
        double width=WIDTH*scale,height=HEIGHT*scale;
        double left=(vw-width)*0.5,top=(vh-height)*0.5;
        if(x<left||y<top||x>=left+width||y>=top+height)return null;
        int gx=(int)((x-left)/scale),gy=(int)((y-top)/scale);
        if(gx<0||gx>=WIDTH||gy<0||gy>=HEIGHT)return null;
        return new int[]{gx,gy};
    }
}
