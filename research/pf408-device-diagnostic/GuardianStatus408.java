package com.playforge.diagnostics.wine408;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
final class GuardianStatus408 {
    static final int SIZE=64;
    static final long ABSENT=0xffffffffL;
    final int result,cleanFlags,socketAbsent,flags,adopted,cleanup;
    final long client,server,drain;
    private GuardianStatus408(int r,int c,int a,int f,long cw,long sw,long dw,int ad,int cl){result=r;cleanFlags=c;socketAbsent=a;flags=f;client=cw;server=sw;drain=dw;adopted=ad;cleanup=cl;}
    private static void need(boolean b){if(!b)throw new IllegalArgumentException("invalid guardian status");}
    private static boolean waitSane(long w){
        if(w==ABSENT)return true;
        if(w>0xffffL||w==0xffffL)return false;
        int low=(int)(w&127);if(low==0)return (w&255)==0; // normal exit
        return low<=64&&w<=255; // signal, possible core flag
    }
    static GuardianStatus408 parse(byte[] data,int guardian,int parent,int uid){
        need(data!=null&&data.length==SIZE&&guardian>1&&parent>1&&uid>=0);
        ByteBuffer b=ByteBuffer.wrap(data).order(ByteOrder.BIG_ENDIAN);byte[] magic=new byte[8];b.get(magic);
        need(Arrays.equals(magic,"PF408ST1".getBytes(StandardCharsets.US_ASCII)));
        need(b.getInt()==1&&b.getInt()==SIZE&&b.getInt()==guardian&&b.getInt()==parent&&b.getInt()==uid);
        int result=b.getInt(),clean=b.getInt(),absent=b.getInt();
        long cw=Integer.toUnsignedLong(b.getInt()),sw=Integer.toUnsignedLong(b.getInt()),dw=Integer.toUnsignedLong(b.getInt());
        int adopted=b.getInt(),cleanup=b.getInt(),flags=b.getInt();
        need(!b.hasRemaining()&&(result==0||result==1)&&clean==3&&(absent==0||absent==1)&&flags>=0&&flags<=7&&adopted>=0&&adopted<=4096&&cleanup>=0&&cleanup<=4096);
        need(waitSane(cw)&&waitSane(sw)&&waitSane(dw));
        if(result==0)need(cw==0&&sw==0&&dw==0&&absent==1&&flags==0);
        return new GuardianStatus408(result,clean,absent,flags,cw,sw,dw,adopted,cleanup);
    }
    boolean authoritativeFor(int exit){return exit==result&&cleanFlags==3;}
    boolean safeToRemove(int exit){return authoritativeFor(exit)&&socketAbsent==1;}
    boolean normal(int exit){return authoritativeFor(exit)&&result==0&&socketAbsent==1&&flags==0;}
}
