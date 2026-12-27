package com.playforge.playforge;
import java.io.IOException;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Arrays;

/** Experimental PFA4 root. Fixed dimensions, ordered indexed leaves, domain-separated
 * padding, parents and root envelope. Byte arrays are never modified after hashing.
 * Receiver stores only an ACKed tree; update clones the reference array and rehashes
 * changed paths without mutating prior state. Independent observer required in tests. */
final class AdaptiveTree433 {
    static final int WIDTH=1280,HEIGHT=720,TILE=64,COLS=20,ROWS=12,TILES=240,LEAVES=256;
    static final int RGB=WIDTH*HEIGHT*3;
    private static MessageDigest sha(){try{return MessageDigest.getInstance("SHA-256");}
        catch(NoSuchAlgorithmException e){throw new AssertionError(e);}}
    private static void u16(MessageDigest m,int n){m.update((byte)(n>>>8));m.update((byte)n);}
    private static void domain(MessageDigest m,int type){m.reset();m.update((byte)type);m.update((byte)0x50);m.update((byte)0x46);m.update((byte)0x41);m.update((byte)0x34);}
    private static byte[] leaf(byte[] rgb,int id,MessageDigest m){
        int x=id%COLS*TILE,y=id/COLS*TILE,w=Math.min(TILE,WIDTH-x),h=Math.min(TILE,HEIGHT-y);
        domain(m,0);u16(m,id);u16(m,x);u16(m,y);u16(m,w);u16(m,h);
        for(int r=0;r<h;r++)m.update(rgb,((y+r)*WIDTH+x)*3,w*3);
        return m.digest();
    }
    private static byte[] pad(int id,MessageDigest m){domain(m,2);u16(m,id);return m.digest();}
    private static byte[] parent(int i,byte[] a,byte[] b,MessageDigest m){
        int depth=31-Integer.numberOfLeadingZeros(i),level=8-depth,index=i-(1<<depth);
        domain(m,1);m.update((byte)level);u16(m,index);m.update(a);m.update(b);return m.digest();
    }
    static byte[][] key(byte[] rgb){
        if(rgb.length!=RGB)throw new IllegalArgumentException("RGB bounds");
        MessageDigest m=sha();byte[][] t=new byte[LEAVES*2][];
        for(int i=0;i<LEAVES;i++)t[LEAVES+i]=i<TILES?leaf(rgb,i,m):pad(i,m);
        for(int i=LEAVES-1;i>0;i--)t[i]=parent(i,t[i*2],t[i*2+1],m);
        return t;
    }
    static byte[][] update(byte[][] base,byte[] rgb,int[] ids)throws IOException{
        if(base.length!=LEAVES*2||rgb.length!=RGB||ids.length>TILES)throw new IOException("Tree bounds");
        if(ids.length==0)return base;
        MessageDigest m=sha();byte[][] t=base.clone();boolean[] dirty=new boolean[LEAVES];int last=-1;
        for(int id:ids){
            if(id<=last||id>=TILES)throw new IOException("Noncanonical leaf order");
            last=id;int n=LEAVES+id;byte[] fresh=leaf(rgb,id,m);
            if(MessageDigest.isEqual(fresh,base[n]))throw new IOException("Noncanonical unchanged leaf");
            t[n]=fresh;for(int p=n/2;p>0;p/=2)dirty[p]=true;
        }
        for(int i=LEAVES-1;i>0;i--)if(dirty[i])t[i]=parent(i,t[i*2],t[i*2+1],m);
        return t;
    }
    static byte[] content(byte[][] t){return t[1].clone();}
    private static void u64(MessageDigest m,long n){for(int i=56;i>=0;i-=8)m.update((byte)(n>>>i));}
    static byte[] envelope(long seq,int kind,int baseType,long baseSeq,byte[] baseDigest,byte[] content){
        if(seq<=0||kind<0||kind>3||baseType<0||baseType>2||baseSeq<0||baseDigest.length!=32||content.length!=32)throw new IllegalArgumentException("Envelope bounds");
        MessageDigest m=sha();domain(m,3);u16(m,WIDTH);u16(m,HEIGHT);u16(m,TILE);u16(m,TILES);u64(m,seq);u16(m,kind);u16(m,baseType);u64(m,baseSeq);m.update(baseDigest);m.update(content);return m.digest();
    }
}
