package com.playforge.updater.delta394;

import java.io.*;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.Locale;

/** Strict bounded binary copy/insert decoder. Production accepts only the pinned PF393→394 patch. */
final class Delta394 {
    static final long OLD_BYTES=1342023575L, NEW_BYTES=1342052247L;
    static final String OLD_SHA="a502a5a2851d43cd60ce0683b1647c34735fe17010477b37211c0ad0024b7a99";
    static final String NEW_SHA="0163d4b4e8791902cc9c30856b97be32a0f986437cf709cf5833958d85b0f41b";
    static final String PATCH_SHA="b4d25d2835d5ced78fda58e93cc2630f8048ec1379f36335e7e28fd3297c0a37";
    static final int PATCH_BYTES=1368926, RECORDS=1097;
    static final byte[] MAGIC=new byte[]{'P','F','D','E','L','T','A','1'};
    interface Guard { void check() throws IOException; }
    interface Progress { void update(String stage,long done,long total); }
    static final class Spec {
        final long oldBytes,newBytes;final String oldSha,newSha,patchSha;final int patchBytes,records;
        Spec(long oldBytes,long newBytes,String oldSha,String newSha,String patchSha,int patchBytes,int records) {
            this.oldBytes=oldBytes;this.newBytes=newBytes;this.oldSha=oldSha;this.newSha=newSha;this.patchSha=patchSha;this.patchBytes=patchBytes;this.records=records;
        }
    }
    static final Spec APPROVED=new Spec(OLD_BYTES,NEW_BYTES,OLD_SHA,NEW_SHA,PATCH_SHA,PATCH_BYTES,RECORDS);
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
    static void apply(File old,byte[] patch,File output,Spec spec,Guard guard,Progress progress)throws Exception {
        require(spec.oldBytes>0&&spec.newBytes>0&&spec.oldBytes<=2L*1024*1024*1024&&spec.newBytes<=2L*1024*1024*1024,"APK size limit");
        require(spec.patchBytes>0&&spec.patchBytes<=2*1024*1024&&patch.length==spec.patchBytes&&sha(patch).equals(spec.patchSha),"patch SHA mismatch");
        require(spec.records>0&&spec.records<=8192,"record limit");
        require(!output.exists(),"destination already exists");
        boolean success=false;
        try(RandomAccessFile source=new RandomAccessFile(old,"r")) {
            require(hashOpen(source,spec.oldBytes,guard,progress,"Verify installed PF393").equals(spec.oldSha),"installed APK SHA mismatch");
            MessageDigest md=MessageDigest.getInstance("SHA-256");byte[] buf=new byte[1024*1024],digest=new byte[32],magic=new byte[8];
            DataInputStream in=new DataInputStream(new ByteArrayInputStream(patch));in.readFully(magic);
            require(Arrays.equals(magic,MAGIC),"patch magic");require(in.readLong()==spec.oldBytes&&in.readLong()==spec.newBytes,"patch size header");
            in.readFully(digest);require(hex(digest).equals(spec.oldSha),"patch source SHA header");
            in.readFully(digest);require(hex(digest).equals(spec.newSha),"patch target SHA header");
            int count=in.readInt();require(count==spec.records,"patch record count");
            long done=0,last=-1;
            try(FileOutputStream out=new FileOutputStream(output)) {
                for(int i=0;i<count;i++) {
                    guard.check();int type=in.readUnsignedByte();long n=in.readLong();
                    require((type=='C'||type=='I')&&n>0&&n<=spec.newBytes-done,"record bounds");
                    if(type=='C'){long offset=in.readLong();require(n<=spec.oldBytes&&offset>=0&&offset<=spec.oldBytes-n,"copy bounds");source.seek(offset);}
                    else require(n<=in.available(),"insert bounds");
                    long left=n;
                    while(left>0){guard.check();int k=(int)Math.min(left,buf.length);if(type=='C')source.readFully(buf,0,k);else in.readFully(buf,0,k);out.write(buf,0,k);md.update(buf,0,k);done+=k;left-=k;
                        if(done-last>=64L*1024*1024||done==spec.newBytes){progress.update("Reconstruct signed PF394",done,spec.newBytes);last=done;}
                    }
                }
                require(in.read()==-1&&done==spec.newBytes&&source.length()==spec.oldBytes,"patch total/trailing/source size");
                out.getFD().sync();
            }
            require(output.length()==spec.newBytes&&hex(md.digest()).equals(spec.newSha),"reconstructed SHA mismatch");
            require(hashFile(output,spec.newBytes,guard,progress,"Verify exact written PF394").equals(spec.newSha),"written APK SHA mismatch");
            success=true;
        }finally{if(!success&&output.exists())output.delete();}
    }
}
