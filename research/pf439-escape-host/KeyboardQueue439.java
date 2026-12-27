package com.playforge.playforge;

/** App-private bounded input queue. No key logging, persistence or automatic
 * capture. Only explicit confirmed printable ASCII or separately selected
 * Backspace/Enter/Escape. A command consumed for one response is never retried. */
final class KeyboardQueue439 {
    static final int MAX=32;
    static final long TTL_MS=10_000;
    private final int[] codes=new int[MAX];
    private int pos,count;
    private long deadline;
    private Object epoch;
    static boolean allowed(int code){return code==8||code==13||code==27||(code>=32&&code<=126);}
    private static boolean printable(int code){return code>=32&&code<=126;}
    synchronized boolean offerText(String text,long now,Object current){
        if(current==null||now<0||now>Long.MAX_VALUE-TTL_MS||text==null||text.length()<1||text.length()>MAX)return false;
        if(pending(now,current)>0)return false;
        for(int i=0;i<text.length();i++)if(!printable(text.charAt(i)))return false;
        clear();for(int i=0;i<text.length();i++)codes[i]=text.charAt(i);
        count=text.length();epoch=current;deadline=now+TTL_MS;return true;
    }
    synchronized boolean offerSpecial(int code,long now,Object current){
        if(code!=8&&code!=13&&code!=27||current==null||now<0||now>Long.MAX_VALUE-TTL_MS||pending(now,current)>0)return false;
        clear();codes[0]=code;count=1;epoch=current;deadline=now+TTL_MS;return true;
    }
    /** Current foreground epoch required. A stale/lost surface or expired
     * request clears the complete queue, never replays in another session. */
    synchronized int pending(long now,Object current){
        if(current==null||epoch!=current||now<0||now>=deadline){clear();return 0;}
        return count-pos;
    }
    synchronized int take(long now,Object current){
        if(pending(now,current)==0)return -1;
        int code=codes[pos];codes[pos++]=0;
        if(pos==count)clear();
        return code;
    }
    synchronized void clear(){
        java.util.Arrays.fill(codes,0);pos=0;count=0;deadline=0;epoch=null;
    }
}
