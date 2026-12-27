package com.playforge.playforge;

import java.io.IOException;
import java.io.InputStream;

/** Diagnostic-only disjoint parser wall spans, not game or scanout FPS.
 * First read is deliberately one byte; first-positive interval includes that
 * read. Later header/payload read spans alone are assigned to transfer.
 * No sender hash verification is claimed by PFP2. */
final class PerfReadTiming426 {
    final long start=System.nanoTime();
    private long first=-1L,transfer,reconstruct,verify;
    private int readCalls,verifyCalls;
    int read(InputStream in,byte[] b,int off,int len)throws IOException{
        long begin=System.nanoTime();int n=in.read(b,off,first<0?1:len);long end=System.nanoTime();
        if(n>0){
            readCalls++;
            if(first<0)first=end;else transfer=Math.addExact(transfer,Math.max(0L,end-begin));
        }
        return n;
    }
    long now(){return System.nanoTime();}
    void reconstruct(long since){reconstruct=Math.addExact(reconstruct,Math.max(0L,now()-since));}
    void verified(long since){verify=Math.addExact(verify,Math.max(0L,now()-since));verifyCalls++;}
    Snapshot finish(){
        long end=now();
        if(first<start||end<first)throw new IllegalStateException("Missing first positive byte");
        long wait=first-start,total=end-start;
        long used=Math.addExact(Math.addExact(wait,transfer),Math.addExact(reconstruct,verify));
        if(used>total)throw new IllegalStateException("Overlapping parser timing");
        return new Snapshot(start,first,end,wait,transfer,reconstruct,verify,total-used,readCalls,verifyCalls);
    }
    static final class Snapshot {
        final long startNs,firstByteNs,endNs,waitFirstNs,transferNs,reconstructNs,senderVerifyNs,overheadNs;
        final int positiveReads,senderVerifyCalls;
        Snapshot(long start,long first,long end,long wait,long transfer,long reconstruct,long verify,long overhead,int reads,int checks){
            startNs=start;firstByteNs=first;endNs=end;waitFirstNs=wait;transferNs=transfer;reconstructNs=reconstruct;
            senderVerifyNs=verify;overheadNs=overhead;positiveReads=reads;senderVerifyCalls=checks;
        }
    }
}
