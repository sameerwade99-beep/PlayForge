package com.playforge.playforge;

import java.io.EOFException;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.security.MessageDigest;
import java.util.Arrays;

/** PF433 experimental PFA4: one in-flight full-resolution keyframe or exact bounded 64x64
 * tile delta from the last successfully acknowledged frame. No Android I/O,
 * sockets, process or permission claims. The caller supplies authenticated,
 * deadline-aware transports and acknowledges only after surface submission. */
final class LiveDeltaKeyboard436 {
    static final int WIDTH=LiveFrame414.WIDTH,HEIGHT=LiveFrame414.HEIGHT,RGB=LiveFrame414.RGB_BYTES;
    static final int HEADER=136,CONTROL=24,MAGIC=0x50464134,CONTROL_MAGIC=0x50464b32;
    static final int TILE=64,COLS=20,ROWS=12,TILES=COLS*ROWS;
    static final int KEY=0,FLAT_DELTA=1,TREE_DELTA=2,TREE_REBUILD=3,ACK=0,TAP=1,STOP=2,KEY_INPUT=3;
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
        private final int streak;
        private final byte[] flatContent;
        // Sorted tile IDs captured by the parser after bounds/order checks.
        // The array is private and never returned; the parser never mutates
        // it after constructing this fully digest-verified Frame.
        private final int[] dirtyIds;
        private Frame(long sequence,byte[] rgb,byte[] digest,int wirePayload,int kind,int changedTiles,int[] dirtyIds,byte[][] tree,int streak,byte[] flatContent){
            this.sequence=sequence;this.rgb=rgb;this.digest=digest;this.wirePayload=wirePayload;
            this.kind=kind;this.changedTiles=changedTiles;this.dirtyIds=dirtyIds;this.tree=tree;this.streak=streak;this.flatContent=flatContent;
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
    private static long changedWireBytes(byte[] before,byte[] after){
        long n=0;
        for(int id=0;id<TILES;id++){
            int x=(id%COLS)*TILE,y=(id/COLS)*TILE,w=Math.min(TILE,WIDTH-x),ht=Math.min(TILE,HEIGHT-y),row=w*3;
            boolean changed=false;
            for(int r=0;r<ht&&!changed;r++){int at=((y+r)*WIDTH+x)*3;for(int k=at;k<at+row;k++)if(before[k]!=after[k]){changed=true;break;}}
            if(changed)n+=4L+(long)row*ht;
        }
        return n;
    }
    Frame read(InputStream in)throws IOException{
        active();if(pending!=null)throw fail("Unacknowledged live delta frame");
        try{
            byte[] header=new byte[HEADER];readFully(in,header,0,HEADER);
            ByteBuffer h=ByteBuffer.wrap(header).order(ByteOrder.BIG_ENDIAN);
            if(h.getInt()!=MAGIC||h.getShort()!=4||h.getShort()!=HEADER)throw fail("PFA4 header invalid");
            long seq=h.getLong();
            if(seq!=next||seq<=0||seq==Long.MAX_VALUE)throw fail("Frame sequence invalid");
            if((h.getShort()&65535)!=WIDTH||(h.getShort()&65535)!=HEIGHT)throw fail("Frame dimensions invalid");
            int payload=h.getInt();
            long baseSeq=h.getLong();
            byte[] baseSha=new byte[32],fullSha=new byte[32];h.get(baseSha);h.get(fullSha);
            int kind=h.getShort()&65535,count=h.getShort()&65535,baseType=h.getShort()&65535;
            if(h.getShort()!=0)throw fail("Nonzero reserved header");
            byte[] flat=new byte[32];h.get(flat);
            boolean periodic=(seq-1)%60==0;
            if(periodic&&kind!=KEY)throw fail("Periodic key required");
            if(base==null){if(seq!=1||kind!=KEY||baseType!=0||baseSeq!=0||!allZero(baseSha))throw fail("Initial base mismatch");}
            else if(baseType!=(base.tree==null?1:2)||baseSeq!=base.sequence||baseSeq!=seq-1||!MessageDigest.isEqual(baseSha,base.digest))throw fail("ACKed base mode/seq/root mismatch");
            byte[] rgb;byte[][] tree=null;int streak=0;int[] dirtyIds=new int[0];
            if(kind==KEY){
                if(payload!=RGB||count!=0)throw fail("Malformed flat key");
                rgb=new byte[RGB];readFully(in,rgb,0,RGB);
                if(!periodic&&base!=null&&changedWireBytes(base.rgb,rgb)<RGB)throw fail("Unnecessary early key");
            }else if(kind>=FLAT_DELTA&&kind<=TREE_REBUILD){
                if(base==null||count>TILES||payload<0||payload>=RGB||(count==0)!=(payload==0)||(count>0&&payload<count*(4+TILE*16*3)))throw fail("Delta length/count invalid");
                int expected;
                if(base.tree==null){
                    streak=count==0?base.streak:(count<=16?base.streak+1:0);
                    expected=count>0&&streak>=3?TREE_REBUILD:FLAT_DELTA;
                }else expected=count<=95?TREE_DELTA:FLAT_DELTA;
                if(kind!=expected)throw fail("Noncanonical adaptive transition");
                if(count==0)rgb=base.rgb;
                else{
                    rgb=Arrays.copyOf(base.rgb,RGB);byte[] packed=new byte[payload];readFully(in,packed,0,payload);
                    ByteBuffer packet=ByteBuffer.wrap(packed).order(ByteOrder.BIG_ENDIAN);
                    dirtyIds=new int[count];int last=-1;
                    for(int i=0;i<count;i++){
                        if(packet.remaining()<4)throw fail("Delta tile header exceeds frame");
                        int id=packet.getShort()&65535;
                        if(id<=last||id>=TILES||packet.getShort()!=0)throw fail("Delta tile id/order/reserved");
                        last=id;dirtyIds[i]=id;
                        int x=(id%COLS)*TILE,y=(id/COLS)*TILE;
                        int w=Math.min(TILE,WIDTH-x),ht=Math.min(TILE,HEIGHT-y),row=w*3;
                        if(row*ht>packet.remaining())throw fail("Delta tile exceeds payload");
                        boolean changed=false;
                        for(int j=0;j<ht;j++){
                            int at=((y+j)*WIDTH+x)*3;packet.get(rgb,at,row);
                            if(!changed)for(int k=at;k<at+row;k++)if(rgb[k]!=base.rgb[k]){changed=true;break;}
                        }
                        if(!changed)throw fail("Noncanonical unchanged tile");
                    }
                    if(packet.hasRemaining())throw fail("Trailing delta data");
                }
                if(kind==TREE_REBUILD){tree=AdaptiveTree433.key(rgb);streak=0;}
                else if(kind==TREE_DELTA){tree=AdaptiveTree433.update(base.tree,rgb,dirtyIds);streak=0;}
                else if(base.tree!=null)streak=0; // committed flat has no old tree
            }else throw fail("Unknown adaptive kind");
            byte[] content;
            if(tree==null){
                // Exact immutable zero-dirty flat only. New frame envelope is
                // independent, fresh, binds prior ACKed mode, sequence and digest.
                if(kind==FLAT_DELTA&&count==0){
                    if(base==null||base.tree!=null||base.flatContent==null||rgb!=base.rgb)throw fail("Static flat reuse without ACKed flat base");
                    content=base.flatContent;
                }else content=LiveFrame414.hash(rgb);
                if(!MessageDigest.isEqual(flat,content))throw fail("Flat frame SHA mismatch");
            }else{
                if(!allZero(flat))throw fail("Nonzero flat field on tree frame");
                content=AdaptiveTree433.content(tree);
            }
            if(!MessageDigest.isEqual(fullSha,AdaptiveTree433.envelope(seq,kind,baseType,baseSeq,baseSha,content)))throw fail("Adaptive frame envelope mismatch");
            pending=new Frame(seq,rgb,fullSha,payload,kind,count,dirtyIds,tree,streak,tree==null?content:null);
            return pending;
        }catch(IOException e){closeState();throw e;}
    }
    void respond(OutputStream out,Frame shown,int op,int x,int y)throws IOException{
        active();
        if(shown==null||shown!=pending)throw fail("Response frame identity mismatch");
        if(op<ACK||op>KEY_INPUT)throw fail("Unknown live control");
        if(op==TAP){
            if(x<0||x>=WIDTH||y<0||y>=HEIGHT)throw fail("Tap outside viewport");
        }else if(op==KEY_INPUT){
            if(!KeyboardQueue436.allowed(x)||y!=0)throw fail("Unsupported keyboard code");
        }else if(x!=0||y!=0)throw fail("Unexpected control coordinates");
        try{
            ByteBuffer h=ByteBuffer.allocate(CONTROL).order(ByteOrder.BIG_ENDIAN);
            h.putInt(CONTROL_MAGIC).putShort((short)2).putShort((short)CONTROL).putLong(shown.sequence)
                .putShort((short)op).putShort((short)x).putShort((short)y).putShort((short)0);
            out.write(h.array());out.flush();
            if(op==STOP){closeState();}
            else{base=pending;pending=null;next++;}
        }catch(IOException e){closeState();throw e;}
    }
}
