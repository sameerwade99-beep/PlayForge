package com.playforge.diagnostics.box396;

import android.app.Activity;
import android.os.Bundle;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Button;
import android.widget.ScrollView;
import android.graphics.Color;
import android.content.ClipboardManager;
import android.content.ClipData;
import android.content.Context;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import java.io.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;
import java.util.regex.*;

public final class ProbeActivity extends Activity {
    private static final String CERT="6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477";
    private static final String BOX_SHA="4ee6cb1356c038002e79f13760243ec6ed9c8d223a7ee2d5a908c80de853a46c";
    private final AtomicBoolean running=new AtomicBoolean(false),cancel=new AtomicBoolean(false);
    private final AtomicReference<java.lang.Process> active=new AtomicReference<>();
    private TextView report; private Button start,stop;
    private static final Pattern BENCH=Pattern.compile("^PF396_CPU round=([1-3]) hash=73a565af87967ad7 fp=1024539309 elapsed_ns=([1-9][0-9]{0,18})$");
    private static final String[] DYN={"PF396_X86_DYNAMIC_BEGIN","PF396_X86_DYNAMIC_TLS_PTHREAD_OK","PF396_X86_DYNAMIC_DSO_OK","PF396_X86_DYNAMIC_DATA_MAP_OK","PF396_X86_DYNAMIC_FORK_UNIX_IPC_OK","PF396_X86_DYNAMIC_COMPLETE"};
    @Override public void onCreate(Bundle b){
        super.onCreate(b);LinearLayout layout=new LinearLayout(this);layout.setOrientation(LinearLayout.VERTICAL);layout.setPadding(24,24,24,24);layout.setBackgroundColor(0xff16181c);
        TextView title=new TextView(this);title.setText("PlayForge | Box64 Android 396");title.setTextColor(Color.WHITE);title.setTextSize(22);layout.addView(title);
        TextView desc=new TextView(this);desc.setText("Fixed local CPU and dynamic-ELF tests only. No game, internet, Wine, or storage permission. Keep this app open. / اختبار محلي مستقل دون ألعاب أو إنترنت");desc.setTextColor(Color.WHITE);layout.addView(desc);
        start=new Button(this);start.setText("Start / بدء");layout.addView(start);
        stop=new Button(this);stop.setText("Stop / إيقاف");stop.setEnabled(false);layout.addView(stop);
        Button copy=new Button(this);copy.setText("Copy report / نسخ التقرير");layout.addView(copy);
        ScrollView scroll=new ScrollView(this);report=new TextView(this);report.setTextColor(Color.WHITE);report.setTextSize(14);report.setTextIsSelectable(true);report.setText("Idle / جاهز");scroll.addView(report);layout.addView(scroll,new LinearLayout.LayoutParams(-1,0,1f));setContentView(layout);
        start.setOnClickListener(v->begin()); stop.setOnClickListener(v->stopNow());
        copy.setOnClickListener(v->((ClipboardManager)getSystemService(Context.CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("PlayForge Box64 report",report.getText())));
    }
    @Override protected void onStop(){stopNow();super.onStop();}
    @Override protected void onDestroy(){stopNow();super.onDestroy();}
    private void stopNow(){cancel.set(true);java.lang.Process p=active.get();if(p!=null)p.destroyForcibly();}
    private void check() throws IOException{if(cancel.get()||Thread.currentThread().isInterrupted())throw new IOException("cancelled");}
    private static String hex(byte[] b){StringBuilder s=new StringBuilder();for(byte x:b)s.append(String.format(Locale.ROOT,"%02x",x&255));return s.toString();}
    private static String sha(File f)throws Exception{MessageDigest md=MessageDigest.getInstance("SHA-256");try(InputStream in=new FileInputStream(f)){byte[] b=new byte[65536];int n;while((n=in.read(b))!=-1)md.update(b,0,n);}return hex(md.digest());}
    private void cert()throws Exception{
        Signature[] s=getPackageManager().getPackageInfo(getPackageName(),PackageManager.GET_SIGNING_CERTIFICATES).signingInfo.getApkContentsSigners();
        if(s.length!=1||!hex(MessageDigest.getInstance("SHA-256").digest(s[0].toByteArray())).equals(CERT))throw new IOException("original signer mismatch");
    }
    private File stage(File dir,String name,long size,String digest)throws Exception{
        check();File f=new File(dir,name);
        if(!f.getCanonicalPath().equals(f.getAbsolutePath())||!f.createNewFile())throw new IOException("asset target rejected");
        try(InputStream in=getAssets().open(name);OutputStream out=new FileOutputStream(f)){
            byte[] b=new byte[8192];long total=0;int n;while((n=in.read(b))!=-1){check();total+=n;if(total>size)throw new IOException("asset size exceeded");out.write(b,0,n);}if(total!=size)throw new IOException("asset size mismatch");
        }
        if(!sha(f).equals(digest))throw new IOException("asset hash mismatch");
        // Guest x86 bytes are data interpreted by the installed native Box64; never exec directly.
        if(name.endsWith(".elf")&&!f.setExecutable(true,true))throw new IOException("guest data mode unavailable");
        return f;
    }
    private void begin(){
        if(!running.compareAndSet(false,true))return;cancel.set(false);start.setEnabled(false);stop.setEnabled(true);report.setText("PF396_ANDROID_BIONIC_BOX64_FIXED_DIAGNOSTIC\n");
        new Thread(()->runProbe(),"pf396-box-test").start();
    }
    private void add(String s){runOnUiThread(()->{if(!isDestroyed())report.append(s+"\n");});}
    private static final class Result{int exit;String output;long ms;}
    private Result run(File box,File dir,File fixture,File arg,int seconds)throws Exception{
        check();ArrayList<String> cmd=new ArrayList<>();cmd.add(box.getAbsolutePath());cmd.add(fixture.getAbsolutePath());if(arg!=null)cmd.add(arg.getAbsolutePath());
        ProcessBuilder b=new ProcessBuilder(cmd).directory(dir).redirectErrorStream(true);
        Map<String,String> env=b.environment();for(String k:new ArrayList<>(env.keySet()))if(k.startsWith("LD_")||k.startsWith("BOX64_")||k.startsWith("PROOT_")||k.startsWith("WINE")||k.equals("DISPLAY")||k.equals("WAYLAND_DISPLAY"))env.remove(k);
        env.put("HOME",dir.getAbsolutePath());env.put("TMPDIR",dir.getAbsolutePath());env.put("LC_ALL","C");env.put("BOX64_LOG","1");env.put("BOX64_DYNAREC","1");env.put("BOX64_LD_LIBRARY_PATH",dir.getAbsolutePath());
        long t=System.nanoTime();java.lang.Process p=b.start();if(!active.compareAndSet(null,p)){p.destroyForcibly();throw new IOException("process ownership");}
        AtomicBoolean bad=new AtomicBoolean(false);ByteArrayOutputStream out=new ByteArrayOutputStream();
        Thread reader=new Thread(()->{try(InputStream in=p.getInputStream()){byte[] x=new byte[1024];int n;while((n=in.read(x))!=-1){if(out.size()+n>32768){bad.set(true);p.destroyForcibly();break;}out.write(x,0,n);}}catch(IOException e){bad.set(true);}},"pf396-output");reader.setDaemon(true);
        try{
            p.getOutputStream().close();reader.start();check();boolean done=p.waitFor(seconds,TimeUnit.SECONDS);if(!done)p.destroyForcibly();reader.join(2000);check();
            if(!done||reader.isAlive()||bad.get())throw new IOException("bounded process incomplete");
            Result r=new Result();r.exit=p.exitValue();r.ms=(System.nanoTime()-t)/1000000L;r.output=out.toString("UTF-8").replace("\r","").replaceAll("\\x1b\\[[0-9;]*m","");return r;
        }finally{p.destroyForcibly();active.compareAndSet(p,null);}
    }
    private static String[] lines(String s){return s.split("\n",-1);}
    private static boolean dynarec(String s){return s.contains("Dynarec for ARM64")||s.contains("Dynarec for ARM64,");}
    private void bench(Result r){
        add("PF396_ANDROID_BENCH_EXIT="+r.exit+" wall_ms="+r.ms+" dynarec_log="+dynarec(r.output));
        ArrayList<Long> samples=new ArrayList<>();int expected=1;
        for(String l:lines(r.output)){Matcher m=BENCH.matcher(l.trim());if(m.matches()){if(Integer.parseInt(m.group(1))!=expected++){add("PF396_ANDROID_BENCH_ORDER_FAILED");return;}samples.add(Long.parseLong(m.group(2)));add(l.trim());}}
        if(r.exit==0&&samples.size()==3&&dynarec(r.output)){Collections.sort(samples);add("PF396_ANDROID_BENCH_FIXED_RESULT_OK median_ns="+samples.get(1));}
        else{add("PF396_ANDROID_BENCH_INCOMPLETE");add(r.output.substring(0,Math.min(6000,r.output.length())));}
    }
    private void dynamic(Result r){
        add("PF396_ANDROID_DYNAMIC_EXIT="+r.exit+" wall_ms="+r.ms+" dynarec_log="+dynarec(r.output));
        int n=0;boolean invalid=false;
        for(String l:lines(r.output)){String q=l.trim();for(String m:DYN)if(m.equals(q)){if(n>=DYN.length||!DYN[n].equals(q))invalid=true;else n++;add(q);break;}}
        if(r.exit==0&&n==DYN.length&&!invalid&&dynarec(r.output))add("PF396_ANDROID_DYNAMIC_FIXED_PREREQUISITES_OK");
        else{add("PF396_ANDROID_DYNAMIC_INCOMPLETE_STAGE_COUNT="+n);add(r.output.substring(0,Math.min(6000,r.output.length())));}
    }
    private boolean clean(File dir){
        if(dir==null)return true;
        try(java.util.stream.Stream<java.nio.file.Path> paths=java.nio.file.Files.walk(dir.toPath())){
            java.nio.file.Path[] all=paths.sorted(Comparator.reverseOrder()).toArray(java.nio.file.Path[]::new);
            for(java.nio.file.Path p:all)java.nio.file.Files.deleteIfExists(p);
            return !dir.exists();
        }catch(Exception ignored){return false;}
    }
    private void runProbe(){
        File dir=null;
        try{
            cert();check();File box=new File(getApplicationInfo().nativeLibraryDir,"libbox64.so");
            if(!box.isFile()||!box.getCanonicalPath().equals(box.getAbsolutePath())||box.length()!=27513208L||!sha(box).equals(BOX_SHA)||!box.canExecute())throw new IOException("exact installed Box64 identity mismatch");
            add("PF396_ANDROID_EXACT_ORIGINAL_SIGNER_AND_BOX64_SHA_OK");
            add("PF396_ANDROID_PAGE_SIZE="+android.system.Os.sysconf(android.system.OsConstants._SC_PAGESIZE));
            dir=java.nio.file.Files.createTempDirectory(getCacheDir().toPath(),"pf396-fixed-").toFile();
            File cpu=stage(dir,"bench.elf",FixturePins.BENCH_BYTES,FixturePins.BENCH_SHA);
            File de=stage(dir,"pf396-dynamic.elf",FixturePins.DYNAMIC_BYTES,FixturePins.DYNAMIC_SHA);
            File so=stage(dir,"libpf396_fixture.so",FixturePins.DSO_BYTES,FixturePins.DSO_SHA);
            add("PF396_ANDROID_EXACT_FIXED_FIXTURES_SHA_OK");
            try{add("PF396_ANDROID_BENCH_BEGIN");bench(run(box,dir,cpu,null,30));}catch(Exception e){add("PF396_ANDROID_BENCH_FAILED="+e.getClass().getSimpleName()+": "+e.getMessage());}
            check();
            try{add("PF396_ANDROID_DYNAMIC_BEGIN");dynamic(run(box,dir,de,so,30));}catch(Exception e){add("PF396_ANDROID_DYNAMIC_FAILED="+e.getClass().getSimpleName()+": "+e.getMessage());}
            check();if(!sha(box).equals(BOX_SHA)||!sha(cpu).equals(FixturePins.BENCH_SHA)||!sha(de).equals(FixturePins.DYNAMIC_SHA)||!sha(so).equals(FixturePins.DSO_SHA))throw new IOException("input identity changed");
            add("PF396_ANDROID_FIXED_INPUTS_UNCHANGED");
        }catch(Exception e){add("PF396_ANDROID_DIAGNOSTIC_STOP="+e.getClass().getSimpleName()+": "+e.getMessage());}
        finally{
            stopNow();boolean cleaned=clean(dir);
            add("PF396_ANDROID_TEMP_CLEANUP="+cleaned);add("PF396_ANDROID_DIAGNOSTIC_COMPLETE_NO_WINE_GAME_OR_FPS_CERTIFICATION");
            running.set(false);runOnUiThread(()->{if(!isDestroyed()){start.setEnabled(true);stop.setEnabled(false);}});
        }
    }
}
