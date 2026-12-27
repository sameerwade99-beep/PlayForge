package com.playforge.playforge;

import java.io.EOFException;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.security.MessageDigest;
import java.util.Arrays;

/** PF430 experimental PFM3: one in-flight full-resolution keyframe or exact bounded 64x64
 * tile delta from the last successfully acknowledged frame. No Android I/O,
 * sockets, process or permission claims. The caller supplies authenticated,
 * deadline-aware transports and acknowledges only after surface submission. */
final class LiveDeltaTree430 {
    static final int WIDTH=LiveFrame414.WIDTH,HEIGHT=LiveFrame414.HEIGHT,RGB=LiveFrame414.RGB_BYTES;
    static final int HEADER=136,CONTROL=24,MAGIC=0x50464d33,CONTROL_MAGIC=0x50464131;
    static final int TILE=64,COLS=20,ROWS=12,TILES=COLS*ROWS;
    static final int KEY=0,DELTA=1,ACK=0,TAP=1,STOP=2;
    private long next=1;
    private Frame base,pending;
    private boolean terminal;

    /** Immutable, bounded presentation metadata; no RGB/digest exposure. */
    static final class Region {
        final int x,y,width,height;
        private Region(int x,int y,int width,int height){
            this.x=x;this.y=y;this.width=width;this.height=height;
        }
    }
    static final class Update {
        final int convertedPixels;
        final boolean full,fallbackFull;
        private final Region[] regions;
        private Update(int convertedPixels,boolean full,boolean fallbackFull,Region[] regions){
            this.convertedPixels=convertedPixels;this.full=full;this.fallbackFull=fallbackFull;this.regions=regions;
        }
        int regionCount(){return regions.length;}
        Region region(int index){return regions[index];}
    }
    private static final Region[] FULL_REGION={new Region(0,0,WIDTH,HEIGHT)};
    private static final Update FULL_UPDATE=new Update(WIDTH*HEIGHT,true,false,FULL_REGION);
    private static final Update FULL_FALLBACK=new Update(WIDTH*HEIGHT,true,true,FULL_REGION);
    private static final Update EMPTY_UPDATE=new Update(0,false,false,new Region[0]);
    static final class Frame {
        final long sequence;
        final int wirePayload,kind,changedTiles;
        private final byte[] rgb,digest;
        private final byte[][] tree;
        // Sorted tile IDs captured by the parser after bounds/order checks.
        // The array is private and never returned; the parser never mutates
        // it after constructing this fully digest-verified Frame.
        private final int[] dirtyIds;
        private Frame(long sequence,byte[] rgb,byte[] digest,int wirePayload,int kind,int changedTiles,int[] dirtyIds,byte[][] tree){
            this.sequence=sequence;this.rgb=rgb;this.digest=digest;this.wirePayload=wirePayload;
            this.kind=kind;this.changedTiles=changedTiles;this.dirtyIds=dirtyIds;this.tree=tree;
        }
        byte[] independentRgbCopy(){return rgb.clone();}
        void copyArgb(int[] out){
            if(out.length!=WIDTH*HEIGHT)throw new IllegalArgumentException("Surface buffer size");
            for(int i=0;i<out.length;i++){
                int p=i*3;
                out[i]=0xff000000|((rgb[p]&255)<<16)|((rgb[p+1]&255)<<8)|(rgb[p+2]&255);
            }
        }
        /** Update only a worker-owned ARGB buffer known to contain the
         * immediately prior verified frame. Every reset/key/nonadjacent
         * base gets a full replay, including a verified static delta.
         * Runs merge adjacent dirty tiles only within the same tile row;
         * no clean pixels are converted on sparse deltas. Dense or highly
         * fragmented deltas use the proven complete conversion instead. */
        Update updateArgb(int[] out,long previousSequence,boolean reset){
            if(out.length!=WIDTH*HEIGHT)throw new IllegalArgumentException("Surface buffer size");
            if(reset||kind==KEY||previousSequence!=sequence-1||previousSequence<=0){
                copyArgb(out);return FULL_UPDATE;
            }
            if(dirtyIds.length==0)return EMPTY_UPDATE;
            Region[] regions=new Region[dirtyIds.length];int n=0,pixels=0;
            for(int i=0;i<dirtyIds.length;){
                int first=dirtyIds[i++],last=first;
                while(i<dirtyIds.length&&dirtyIds[i]==last+1&&dirtyIds[i]/COLS==first/COLS)last=dirtyIds[i++];
                int x=(first%COLS)*TILE,y=(first/COLS)*TILE;
                int right=Math.min(WIDTH,((last%COLS)+1)*TILE);
                int w=right-x,h=Math.min(TILE,HEIGHT-y);
                pixels+=w*h;regions[n++]=new Region(x,y,w,h);
            }
            if(pixels<=0||pixels>WIDTH*HEIGHT)throw new IllegalStateException("Dirty presentation bounds");
            // Conservative host-proven cost boundary. Many JNI bitmap calls
            // and dense writes are not useful; preserve exact full conversion.
            if(pixels>(WIDTH*HEIGHT)/3||n>64){
                copyArgb(out);return FULL_FALLBACK;
            }
            for(int i=0;i<n;i++){
                Region r=regions[i];
                for(int row=0;row<r.height;row++){
                    int start=(r.y+row)*WIDTH+r.x,end=start+r.width,p=start*3;
                    for(int dst=start;dst<end;dst++,p+=3)
                        out[dst]=0xff000000|((rgb[p]&255)<<16)|((rgb[p+1]&255)<<8)|(rgb[p+2]&255);
                }
            }
            return new Update(pixels,false,false,Arrays.copyOf(regions,n));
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
            if(h.getInt()!=MAGIC||h.getShort()!=3||h.getShort()!=HEADER)throw fail("PFM3 header invalid");
            long seq=h.getLong();
            if(seq!=next||seq<=0||seq==Long.MAX_VALUE)throw fail("Frame sequence invalid");
            if((h.getShort()&65535)!=WIDTH||(h.getShort()&65535)!=HEIGHT)throw fail("Frame dimensions invalid");
            int payload=h.getInt();
            long baseSeq=h.getLong();
            byte[] baseSha=new byte[32],fullSha=new byte[32];h.get(baseSha);h.get(fullSha);
            int kind=h.getShort()&65535,count=h.getShort()&65535;
            if(h.getInt()!=0)throw fail("Nonzero reserved header");
            byte[] flat=new byte[32];h.get(flat);
            if((seq-1)%60==0 && kind!=KEY)throw fail("Periodic keyframe required");
            if(kind==DELTA&&!allZero(flat))throw fail("Nonzero delta flat digest");
            byte[] rgb;byte[][] tree;
            int[] dirtyIds=new int[0];
            if(kind==KEY){
                if(payload!=RGB||baseSeq!=0||count!=0||!allZero(baseSha))throw fail("Malformed keyframe");
                rgb=new byte[RGB];readFully(in,rgb,0,RGB);
                tree=TileTree430.key(rgb);
                if(!MessageDigest.isEqual(fullSha,TileTree430.root(tree,seq,kind,flat)))throw fail("Keyframe tree mismatch");
                if(!MessageDigest.isEqual(flat,LiveFrame414.hash(rgb)))throw fail("Keyframe flat digest mismatch");
            }else if(kind==DELTA){
                if(base==null||baseSeq!=base.sequence||baseSeq!=seq-1||
                    !MessageDigest.isEqual(baseSha,base.digest))throw fail("Delta base mismatch");
                if(count>TILES||payload<0||payload>=RGB||(count==0)!=(payload==0)||
                    (count>0&&payload<count*(4+TILE*16*3)))throw fail("Delta length/count invalid");
                if(count==0){
                    tree=base.tree;
                    if(!MessageDigest.isEqual(fullSha,TileTree430.root(tree,seq,kind,flat)))throw fail("Static delta tree mismatch");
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
                    dirtyIds=new int[count];int last=-1;
                    for(int i=0;i<count;i++){
                        if(packet.remaining()<4)throw fail("Delta tile header exceeds frame");
                        int id=packet.getShort()&65535;
                        if(id<=last||id>=TILES||packet.getShort()!=0)throw fail("Delta tile id/order/reserved");
                        last=id;dirtyIds[i]=id;
                        int x=(id%COLS)*TILE,y=(id/COLS)*TILE;
                        int w=Math.min(TILE,WIDTH-x),ht=Math.min(TILE,HEIGHT-y);
                        int row=w*3,tileBytes=row*ht;
                        if(tileBytes>packet.remaining())throw fail("Delta tile exceeds payload");
                        for(int j=0;j<ht;j++)packet.get(rgb,((y+j)*WIDTH+x)*3,row);
                    }
                    if(packet.hasRemaining())throw fail("Trailing delta data");
                    tree=TileTree430.update(base.tree,rgb,dirtyIds);
                    if(!MessageDigest.isEqual(fullSha,TileTree430.root(tree,seq,kind,flat)))throw fail("Delta reconstruction tree mismatch");
                }
            }else throw fail("Unknown frame kind");
            // Canonical tree root validation is mandatory above before dirty metadata escapes.
            pending=new Frame(seq,rgb,fullSha,payload,kind,count,dirtyIds,tree);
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
