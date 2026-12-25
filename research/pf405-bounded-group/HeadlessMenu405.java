package com.playforge.diagnostics.wine404;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.Locale;

/** Exact disposable synthetic prefix transformation. Never used on imported or
 * user-managed Windows data. One optional desktop menu builder autostart only. */
final class HeadlessMenu405 {
    static final int SOURCE_BYTES=3214158, DERIVED_BYTES=3214089;
    static final String SOURCE_SHA="424e4210c8f9743b940f6f79a5f8af34434640a4b881b0bd5bbd0a9f962c815a";
    static final String DERIVED_SHA="685356335f8f4d0a26edda234cc9e0154693b278a5ee2ca4d568f9fd4fd2b386";
    private static final String SEP="\\\\";
    private static final byte[] LINE=("\"winemenubuilder\"=\"C:"+SEP+"windows"+SEP+"system32"+SEP+"winemenubuilder.exe -a -r\"\n").getBytes(StandardCharsets.US_ASCII);
    private static final byte[] SECTION=("[Software"+SEP+"Microsoft"+SEP+"Windows"+SEP+"CurrentVersion"+SEP+"RunServices]").getBytes(StandardCharsets.US_ASCII);
    private static void require(boolean yes)throws Exception{if(!yes)throw new IllegalArgumentException("exact synthetic menu source rejected");}
    static String sha(byte[] a)throws Exception{byte[] h=MessageDigest.getInstance("SHA-256").digest(a);StringBuilder b=new StringBuilder();for(byte v:h)b.append(String.format(Locale.ROOT,"%02x",v&255));return b.toString();}
    private static int find(byte[] a,byte[] needle,int from){
        outer:for(int i=Math.max(0,from);i<=a.length-needle.length;i++){for(int j=0;j<needle.length;j++)if(a[i+j]!=needle[j])continue outer;return i;}return -1;
    }
    static byte[] derive(byte[] raw)throws Exception{
        require(raw.length==SOURCE_BYTES&&sha(raw).equals(SOURCE_SHA)&&LINE.length==69);
        int at=find(raw,LINE,0),section=find(raw,SECTION,0);
        require(at>=0&&section>0&&section<at&&find(raw,LINE,at+1)<0&&find(raw,SECTION,section+1)<0&&raw[section-1]=='\n');
        byte[] boundary={'\n','['};int next=find(raw,boundary,section+1);require(next>at);
        byte[] out=new byte[raw.length-LINE.length];
        System.arraycopy(raw,0,out,0,at);System.arraycopy(raw,at+LINE.length,out,at,raw.length-at-LINE.length);
        require(out.length==DERIVED_BYTES&&sha(out).equals(DERIVED_SHA));
        // Exact inverse, not a general registry rewriter.
        byte[] rebuilt=new byte[raw.length];System.arraycopy(out,0,rebuilt,0,at);System.arraycopy(LINE,0,rebuilt,at,LINE.length);System.arraycopy(out,at,rebuilt,at+LINE.length,out.length-at);
        require(Arrays.equals(rebuilt,raw));return out;
    }
}
