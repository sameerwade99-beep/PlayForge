package com.playforge.playforge;

import java.io.EOFException;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.security.MessageDigest;
import java.util.Arrays;

/** PF415: one in-flight full-resolution keyframe or exact bounded 64x64
 * tile delta from the last successfully acknowledged frame. No Android I/O,
 * sockets, process or permission claims. The caller supplies authenticated,
 * deadline-aware transports and acknowledges only after surface submission. */
final class LiveDelta415 {
    static final int WIDTH=LiveFrame414.WIDTH,HEIGHT=LiveFrame414.HEIGHT,RGB=LiveFrame414.RGB_BYTES;
    static final int HEADER=104,CONTROL=24,MAGIC=0x50465332,CONTROL_MAGIC=0x50464131;
    static final int TILE=64,COLS=20,ROWS=12,TILES=COLS*ROWS;
    static final int KEY=0,DELTA=1,ACK=0,TAP=1,STOP=2;
    private long next=1;
    private Frame base,pending;
    private boolean terminal;

    static final class Frame {
        final long sequence;
        final int wirePayload,kind,changedTiles;
        private final byte[] rgb,digest;
        private Frame(long sequence,byte[] rgb,byte[] digest,int wirePayload,int kind,int changedTiles){
            this.sequence=sequence;this.rgb=rgb;this.digest=digest;this.wirePayload=wirePayload;
            this.kind=kind;this.changedTiles=changedTiles;
        }
        void copyArgb(int[] out){
            if(out.length!=WIDTH*HEIGHT)throw new IllegalArgumentException("Surface buffer size");
            for(int i=0;i<out.length;i++){
                int p=i*3;
                out[i]=0xff000000|((rgb[p]&255)<<16)|((rgb[p+1]&255)<<8)|(rgb[p+2]&255);
            }
        }
    }
    private void closeState(){terminal=true;base=null;pending=null;}
    private IOException fail(String why){closeState();return new IOException(why);}
    private void active() throws IOException{if(terminal)throw new IOException("Live delta stream closed");}
    private static void readFully(InputStream in,byte[] b,int offset,int count)throws IOException{
        int end=offset+count;
        if(offset<0||count<0||end<offset||end>b.length)throw new IOException("Internal buffer bounds");
        while(offset<end){
            int n=in.read(b,offset,end-offset);
            if(n<0)throw new EOFException("Incomplete live delta frame");
            if(n==0||n>end-offset)throw new IOException("Invalid stream progress");
            offset+=n;
        }
    }
    private static boolean allZero(byte[] bytes){
        for(byte b:bytes)if(b!=0)return false;
        return true;
    }
    Frame read(InputStream in)throws IOException{
        active();if(pending!=null)throw fail("Unacknowledged live delta frame");
        try{
            byte[] header=new byte[HEADER];readFully(in,header,0,HEADER);
            ByteBuffer h=ByteBuffer.wrap(header).order(ByteOrder.BIG_ENDIAN);
            if(h.getInt()!=MAGIC||h.getShort()!=2||h.getShort()!=HEADER)throw fail("PFS2 header invalid");
            long seq=h.getLong();
            if(seq!=next||seq<=0||seq==Long.MAX_VALUE)throw fail("Frame sequence invalid");
            if((h.getShort()&65535)!=WIDTH||(h.getShort()&65535)!=HEIGHT)throw fail("Frame dimensions invalid");
            int payload=h.getInt();
            long baseSeq=h.getLong();
            byte[] baseSha=new byte[32],fullSha=new byte[32];h.get(baseSha);h.get(fullSha);
            int kind=h.getShort()&65535,count=h.getShort()&65535;
            if(h.getInt()!=0)throw fail("Nonzero reserved header");
            byte[] rgb;
            if(kind==KEY){
                if(payload!=RGB||baseSeq!=0||count!=0||!allZero(baseSha))throw fail("Malformed keyframe");
                rgb=new byte[RGB];readFully(in,rgb,0,RGB);
                if(!MessageDigest.isEqual(fullSha,LiveFrame414.hash(rgb)))throw fail("Keyframe digest mismatch");
            }else if(kind==DELTA){
                if(base==null||baseSeq!=base.sequence||baseSeq!=seq-1||
                    !MessageDigest.isEqual(baseSha,base.digest))throw fail("Delta base mismatch");
                if(count>TILES||payload<0||payload>=RGB||(count==0)!=(payload==0)||
                    (count>0&&payload<count*(4+TILE*16*3)))throw fail("Delta length/count invalid");
                if(count==0){
                    if(!MessageDigest.isEqual(fullSha,base.digest))throw fail("Static delta digest mismatch");
                    rgb=base.rgb; // Immutable internal array; a legal unchanged frame needs no copy.
                }else{
                    rgb=Arrays.copyOf(base.rgb,RGB);
                    // One bounded transfer for the exact declared delta. Avoid
                    // one Android poll/read per 192-byte tile row. The additional
                    // transient buffer is strictly smaller than one full RGB frame;
                    // never read past the frame, never retain another pending frame.
                    byte[] packed=new byte[payload];
                    readFully(in,packed,0,payload);
                    ByteBuffer packet=ByteBuffer.wrap(packed).order(ByteOrder.BIG_ENDIAN);
                    int last=-1;
                    for(int i=0;i<count;i++){
                        if(packet.remaining()<4)throw fail("Delta tile header exceeds frame");
                        int id=packet.getShort()&65535;
                        if(id<=last||id>=TILES||packet.getShort()!=0)throw fail("Delta tile id/order/reserved");
                        last=id;
                        int x=(id%COLS)*TILE,y=(id/COLS)*TILE;
                        int w=Math.min(TILE,WIDTH-x),ht=Math.min(TILE,HEIGHT-y);
                        int row=w*3,tileBytes=row*ht;
                        if(tileBytes>packet.remaining())throw fail("Delta tile exceeds payload");
                        for(int j=0;j<ht;j++)packet.get(rgb,((y+j)*WIDTH+x)*3,row);
                    }
                    if(packet.hasRemaining())throw fail("Trailing delta data");
                    if(!MessageDigest.isEqual(fullSha,LiveFrame414.hash(rgb)))throw fail("Delta reconstruction digest mismatch");
                }
            }else throw fail("Unknown frame kind");
            pending=new Frame(seq,rgb,fullSha,payload,kind,count);
            return pending;
        }catch(IOException e){closeState();throw e;}
    }
    void respond(OutputStream out,Frame shown,int op,int x,int y)throws IOException{
        active();
        if(shown==null||shown!=pending)throw fail("Response frame identity mismatch");
        if(op<ACK||op>STOP)throw fail("Unknown live control");
        if(op==TAP){
            if(x<0||x>=WIDTH||y<0||y>=HEIGHT)throw fail("Tap outside viewport");
        }else if(x!=0||y!=0)throw fail("Unexpected control coordinates");
        try{
            ByteBuffer h=ByteBuffer.allocate(CONTROL).order(ByteOrder.BIG_ENDIAN);
            h.putInt(CONTROL_MAGIC).putShort((short)1).putShort((short)CONTROL).putLong(shown.sequence)
                .putShort((short)op).putShort((short)x).putShort((short)y).putShort((short)0);
            out.write(h.array());out.flush();
            if(op==STOP){closeState();}
            else{base=pending;pending=null;next++;}
        }catch(IOException e){closeState();throw e;}
    }
}
