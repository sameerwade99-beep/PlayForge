package com.playforge.diagnostics.wine408;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
/** Retain bounded evidence, always drain even after overflow. Status is not
 * inferred from these logs; authenticated native control record is separate. */
final class BoundedDrain408 {
    static final int HEAD_LIMIT=512*1024,TAIL_LIMIT=16*1024,TAP_LIMIT=128,LINE_LIMIT=1024;
    private final ByteArrayOutputStream head=new ByteArrayOutputStream();
    private final byte[] tail=new byte[TAIL_LIMIT],line=new byte[LINE_LIMIT];
    private int tailPos=0,tailCount=0,lineCount=0;private boolean lineLong=false;
    private final LinkedHashSet<String> taps=new LinkedHashSet<>();
    long total=0;volatile boolean overflow=false,eof=false;
    void pump(InputStream in,Runnable overflowStop)throws IOException{pump(in,overflowStop,x->{});}
    void pump(InputStream in,Runnable overflowStop,java.util.function.Consumer<String> checkpoint)throws IOException{
        byte[] b=new byte[8192];
        for(int n;(n=in.read(b))!=-1;){
            if(n==0)continue;
            if(total>Long.MAX_VALUE-n)throw new IOException("output counter overflow");total+=n;
            int keep=Math.min(n,HEAD_LIMIT-head.size());if(keep>0)head.write(b,0,keep);
            if(keep<n&&!overflow){overflow=true;overflowStop.run();}
            for(int j=0;j<n;j++){
                byte v=b[j];tail[tailPos]=v;tailPos=(tailPos+1)%tail.length;if(tailCount<tail.length)tailCount++;
                if(v=='\n'){finishLine(checkpoint);lineCount=0;lineLong=false;}
                else if(lineCount<line.length)line[lineCount++]=v;else lineLong=true;
            }
        }
        if(lineCount>0)finishLine(checkpoint);eof=true;
    }
    private void finishLine(java.util.function.Consumer<String> checkpoint){
        if(lineLong||taps.size()>=TAP_LIMIT)return;
        String s=new String(line,0,lineCount,StandardCharsets.UTF_8).trim();
        int at=s.indexOf("PF408_");
        if(at>=0){String marker=s.substring(at);if(taps.add(marker))checkpoint.accept(marker);}
        else if(s.matches("PF(?:404|405|406)_[A-Z0-9_]+(?:[ =][A-Za-z0-9_=+.,:()<> -]+)?"))checkpoint.accept(s);
    }
    String text(){
        String h=new String(head.toByteArray(),StandardCharsets.UTF_8);
        if(!overflow)return h;
        byte[] end=new byte[tailCount];int start=(tailPos-tailCount+tail.length)%tail.length;
        for(int i=0;i<tailCount;i++)end[i]=tail[(start+i)%tail.length];
        return h+"\n[PF408_OUTPUT_OVERFLOW_BOUNDED_TAIL]\n"+new String(end,StandardCharsets.UTF_8);
    }
    List<String> diagnosticLines(){return new ArrayList<>(taps);}
    int retainedHead(){return head.size();}
}
