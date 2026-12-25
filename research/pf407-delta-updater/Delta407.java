package com.playforge.updater.wine407;
import java.io.*;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.Locale;

/** Exact bounded PF405+PF406 to PF407 dual-source decoder. Secondary permits one pinned compressed Box64 range. */
final class Delta407 {
    static final long OLD_BYTES=92125187L, SECONDARY_BYTES=14927199L, NEW_BYTES=92129374L;
    static final String OLD_SHA="2c790c4f8d8fdc0ea84cb9a2e0f8ca6e32531c4b6154dc64d9fcdb89d7a34c82";
    static final String SECONDARY_SHA="f9ba97abf0ca89bb61564fe7b0862e70b39871559bbe7024592b900c70e95b3f";
    static final String NEW_SHA="427f47945c0b6f156626e857de60b6ba5a1ac3e5c6bac9875310af67ed7fbb0d";
    static final String PATCH_SHA="97fe0de69fdbe12dd5d7fdc55e397f8a4529b74b122e6af534cfa7c7d819742d";
    static final int PATCH_BYTES=102619, RECORDS=467;
    static final long SECONDARY_OFFSET=11745L, SECONDARY_LENGTH=14888427L;
    static final byte[] MAGIC={'P','F','D','E','L','T','A','2'};
    interface Guard { void check() throws IOException; }
    interface Progress { void update(String stage,long done,long total); }
    static final class Spec {
        final long oldBytes,secondaryBytes,newBytes,secondaryOffset,secondaryLength;
        final String oldSha,secondarySha,newSha,patchSha;
        final int patchBytes,records;
        Spec(long oldBytes,long secondaryBytes,long newBytes,String oldSha,String secondarySha,String newSha,String patchSha,int patchBytes,int records,long secondaryOffset,long secondaryLength) {
            this.oldBytes=oldBytes;this.secondaryBytes=secondaryBytes;this.newBytes=newBytes;this.oldSha=oldSha;this.secondarySha=secondarySha;this.newSha=newSha;this.patchSha=patchSha;this.patchBytes=patchBytes;this.records=records;this.secondaryOffset=secondaryOffset;this.secondaryLength=secondaryLength;
        }
    }
    static final Spec APPROVED=new Spec(OLD_BYTES,SECONDARY_BYTES,NEW_BYTES,OLD_SHA,SECONDARY_SHA,NEW_SHA,PATCH_SHA,PATCH_BYTES,RECORDS,SECONDARY_OFFSET,SECONDARY_LENGTH);
    static void require(boolean v,String reason)throws IOException{if(!v)throw new IOException(reason);}
    static String hex(byte[] bytes){StringBuilder s=new StringBuilder(bytes.length*2);for(byte v:bytes)s.append(String.format(Locale.US,"%02x",v&255));return s.toString();}
    static String sha(byte[] bytes)throws Exception{return hex(MessageDigest.getInstance("SHA-256").digest(bytes));}
    static byte[] readAsset(InputStream in,int exact)throws IOException {
        require(exact>0&&exact<=2*1024*1024,"patch bound");
        byte[] bytes=new byte[exact];DataInputStream d=new DataInputStream(in);d.readFully(bytes);require(d.read()==-1,"patch trailing bytes");return bytes;
    }
    static String hashFile(File file,long exact,Guard guard,Progress progress,String stage)throws Exception {
        try(RandomAccessFile in=new RandomAccessFile(file,"r")){return hashOpen(in,exact,guard,progress,stage);}
    }
    private static String hashOpen(RandomAccessFile in,long exact,Guard guard,Progress progress,String stage)throws Exception {
        require(in.length()==exact,"file size mismatch");
        MessageDigest md=MessageDigest.getInstance("SHA-256");byte[] buf=new byte[1024*1024];long done=0,last=-1;
        in.seek(0);while(done<exact){guard.check();int n=in.read(buf,0,(int)Math.min(buf.length,exact-done));require(n>0,"short file");md.update(buf,0,n);done+=n;if(done-last>=64L*1024*1024||done==exact){progress.update(stage,done,exact);last=done;}}
        require(in.read()==-1&&in.length()==exact,"file grew while reading");return hex(md.digest());
    }
    static void apply(File old,File secondary,byte[] patch,File output,Spec spec,Guard guard,Progress progress)throws Exception {
        long max=2L*1024*1024*1024;
        require(spec.oldBytes>0&&spec.secondaryBytes>0&&spec.newBytes>0&&spec.oldBytes<=max&&spec.secondaryBytes<=max&&spec.newBytes<=max,"APK size limit");
        require(spec.secondaryLength>0&&spec.secondaryLength<=spec.secondaryBytes&&spec.secondaryOffset>=0&&spec.secondaryOffset<=spec.secondaryBytes-spec.secondaryLength,"secondary spec range");
        require(spec.patchBytes>0&&spec.patchBytes<=2*1024*1024&&patch.length==spec.patchBytes&&sha(patch).equals(spec.patchSha),"patch SHA mismatch");
        require(spec.records>0&&spec.records<=8192,"record limit");
        require(!output.exists()&&!old.getCanonicalFile().equals(secondary.getCanonicalFile()),"destination or source identity rejected");
        boolean success=false,created=false;
        try(RandomAccessFile source=new RandomAccessFile(old,"r");RandomAccessFile second=new RandomAccessFile(secondary,"r")) {
            require(hashOpen(source,spec.oldBytes,guard,progress,"Verify installed PF405").equals(spec.oldSha),"primary APK SHA mismatch");
            require(hashOpen(second,spec.secondaryBytes,guard,progress,"Verify installed PF406").equals(spec.secondarySha),"secondary APK SHA mismatch");
            MessageDigest md=MessageDigest.getInstance("SHA-256");byte[] buf=new byte[1024*1024],digest=new byte[32],magic=new byte[8];
            DataInputStream in=new DataInputStream(new ByteArrayInputStream(patch));in.readFully(magic);
            require(Arrays.equals(magic,MAGIC),"patch magic");require(in.readLong()==spec.oldBytes&&in.readLong()==spec.secondaryBytes&&in.readLong()==spec.newBytes,"patch size header");
            in.readFully(digest);require(hex(digest).equals(spec.oldSha),"patch primary SHA header");
            in.readFully(digest);require(hex(digest).equals(spec.secondarySha),"patch secondary SHA header");
            in.readFully(digest);require(hex(digest).equals(spec.newSha),"patch target SHA header");
            int count=in.readInt();require(count==spec.records,"patch record count");
            long done=0,last=-1;int secondaryCount=0;
            guard.check();require(output.createNewFile(),"exclusive destination creation failed");created=true;
            try(FileOutputStream out=new FileOutputStream(output)) {
                for(int i=0;i<count;i++) {
                    guard.check();int type=in.readUnsignedByte();long n=in.readLong();
                    require((type=='C'||type=='S'||type=='I')&&n>0&&n<=spec.newBytes-done,"record bounds");
                    if(type=='C'||type=='S'){
                        long offset=in.readLong(),size=type=='C'?spec.oldBytes:spec.secondaryBytes;
                        require(n<=size&&offset>=0&&offset<=size-n,"copy bounds");
                        if(type=='S'){require(++secondaryCount==1&&offset==spec.secondaryOffset&&n==spec.secondaryLength,"secondary range or count");second.seek(offset);}
                        else source.seek(offset);
                    } else require(n<=in.available(),"insert bounds");
                    long left=n;
                    while(left>0){
                        guard.check();int k=(int)Math.min(left,buf.length);
                        if(type=='C')source.readFully(buf,0,k);else if(type=='S')second.readFully(buf,0,k);else in.readFully(buf,0,k);
                        out.write(buf,0,k);md.update(buf,0,k);done+=k;left-=k;
                        if(done-last>=64L*1024*1024||done==spec.newBytes){progress.update("Reconstruct signed PF407",done,spec.newBytes);last=done;}
                    }
                }
                require(in.read()==-1&&done==spec.newBytes&&secondaryCount==1&&source.length()==spec.oldBytes&&second.length()==spec.secondaryBytes,"patch total/trailing/secondary count/source size");
                out.getFD().sync();
            }
            require(output.length()==spec.newBytes&&hex(md.digest()).equals(spec.newSha),"reconstructed SHA mismatch");
            require(hashFile(output,spec.newBytes,guard,progress,"Verify exact written PF407").equals(spec.newSha),"written APK SHA mismatch");
            success=true;
        }finally{if(!success&&created&&output.exists())require(output.delete(),"partial cleanup failed");}
    }
}
