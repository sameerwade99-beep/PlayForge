package com.playforge.diagnostics.ctype406;
import android.app.*;
import android.content.*;
import android.content.pm.*;
import android.os.*;
import android.system.*;
import android.widget.*;
import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.*;

public final class ProbeActivity extends Activity {
    private static final String CERT="6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477";
    private static final String OLD="com.playforge.diagnostics.wine404";
    private static final String OLD_SHA="e068db85a7aa78c379263760039bea91a23a536c2c31659e75e8753c5a007624";
    private static final String HASHES=" b=3134c1fc11716757 lower=616dd7933922fce6 upper=68eee399b5d4dfe6";
    private static final int LIMIT=64*1024;
    private final AtomicBoolean busy=new AtomicBoolean(),cancel=new AtomicBoolean();
    private final AtomicReference<java.lang.Process> active=new AtomicReference<>();
    private final StringBuilder summary=new StringBuilder(),logs=new StringBuilder();
    private TextView output;private Button run,stop;private boolean safe=true;
    private synchronized String snapshot(){return summary.toString()+"\n--- Bounded own process stdout/stderr ---\n"+logs;}
    private synchronized void line(String s){summary.append(s).append('\n');String x=summary.toString();runOnUiThread(()->output.setText(x));}
    private synchronized void log(String title,String raw){logs.append("\n[").append(title).append("]\n").append(raw);String x=snapshot();runOnUiThread(()->output.setText(x));}
    @Override public void onCreate(Bundle state){
        super.onCreate(state);LinearLayout p=new LinearLayout(this);p.setOrientation(LinearLayout.VERTICAL);p.setPadding(20,20,20,20);
        TextView title=new TextView(this);title.setText("PlayForge | C/POSIX diagnostic 406\nTiny fixed x86-64 ctype test. No Wine, game, network or HDD.");title.setTextSize(19);p.addView(title);
        run=new Button(this);run.setText("Run C locale test");p.addView(run);stop=new Button(this);stop.setText("Stop");stop.setEnabled(false);p.addView(stop);
        Button copy=new Button(this);copy.setText("Copy report");p.addView(copy);output=new TextView(this);output.setTextSize(13);output.setTextIsSelectable(true);
        ScrollView sc=new ScrollView(this);sc.addView(output);p.addView(sc,new LinearLayout.LayoutParams(-1,0,1));setContentView(p);
        run.setOnClickListener(v->{if(!busy.compareAndSet(false,true))return;cancel.set(false);safe=true;synchronized(this){summary.setLength(0);logs.setLength(0);}run.setEnabled(false);stop.setEnabled(true);new Thread(this::test,"ctype406").start();});
        stop.setOnClickListener(v->requestStop());
        copy.setOnClickListener(v->((ClipboardManager)getSystemService(Context.CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("Ctype406",snapshot())));
    }
    private void requestStop(){cancel.set(true);java.lang.Process p=active.get();if(p!=null)p.destroy();}
    @Override protected void onStop(){requestStop();super.onStop();}
    private static void require(boolean b,String why)throws IOException{if(!b)throw new IOException(why);}
    private void resourceCheck()throws IOException{
        if(cancel.get())throw new IOException("cancelled");
        ActivityManager am=getSystemService(ActivityManager.class);ActivityManager.MemoryInfo m=new ActivityManager.MemoryInfo();am.getMemoryInfo(m);
        require(!m.lowMemory&&m.availMem>=2L*1024*1024*1024,"memory guard");
        PowerManager pm=getSystemService(PowerManager.class);require(pm.getCurrentThermalStatus()<PowerManager.THERMAL_STATUS_SEVERE,"thermal guard");
    }
    private static String hex(byte[] a){StringBuilder s=new StringBuilder();for(byte v:a)s.append(String.format(Locale.ROOT,"%02x",v&255));return s.toString();}
    private static String sha(File f)throws Exception{MessageDigest d=MessageDigest.getInstance("SHA-256");try(InputStream in=new FileInputStream(f)){byte[] b=new byte[65536];for(int n;(n=in.read(b))!=-1;)d.update(b,0,n);}return hex(d.digest());}
    private static boolean signer(PackageInfo p)throws Exception{
        if(p.signingInfo==null)return false;android.content.pm.Signature[] a=p.signingInfo.getApkContentsSigners();
        return a.length==1&&CERT.equals(hex(MessageDigest.getInstance("SHA-256").digest(a[0].toByteArray())));
    }
    private File nativeFile(String dir,String n,long bytes,String hash)throws Exception{
        File f=new File(dir,n);require(f.getCanonicalFile().equals(f.getAbsoluteFile())&&f.isFile()&&f.canExecute()&&f.length()==bytes&&sha(f).equals(hash),"native identity");return f;
    }
    private File oldNative(){
        try{
            PackageInfo p=getPackageManager().getPackageInfo(OLD,PackageManager.GET_SIGNING_CERTIFICATES);
            require(p.getLongVersionCode()==405&&signer(p)&&p.applicationInfo!=null,"previous package");
            // Only public installed executable resource metadata. No old private cache or prefix.
            File f=nativeFile(p.applicationInfo.nativeLibraryDir,"libbox64.so",69178264L,OLD_SHA);
            line("PF406_PREVIOUS_PUBLIC_INSTALLED_NATIVE_EXACT_CERT_SHA_OK");return f;
        }catch(Exception e){line("PF406_PREVIOUS_COMPARISON_SKIPPED_UNAVAILABLE_OR_IDENTITY_MISMATCH");return null;}
    }
    private static File dir(File root,String name)throws Exception{File f=new File(root,name);require(f.mkdir()&&f.getCanonicalFile().equals(f.getAbsoluteFile()),"directory");Os.chmod(f.getPath(),0700);StructStat s=Os.lstat(f.getPath());require(OsConstants.S_ISDIR(s.st_mode)&&s.st_uid==android.os.Process.myUid()&&(s.st_mode&07777)==0700,"directory owner");return f;}
    private File fixture(File root)throws Exception{
        File f=new File(root,"guest-ctype406");require(f.getCanonicalFile().equals(f.getAbsoluteFile())&&!Files.exists(f.toPath(),LinkOption.NOFOLLOW_LINKS),"fixture target");
        try(InputStream in=getAssets().open("guest-ctype406");OutputStream out=Files.newOutputStream(f.toPath(),StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE)){
            byte[] buf=new byte[8192];long n=0;for(int x;(x=in.read(buf))!=-1;){resourceCheck();n+=x;require(n<=Pins406.FIX_BYTES,"fixture bounds");out.write(buf,0,x);}require(n==Pins406.FIX_BYTES,"fixture size");
        }
        Os.chmod(f.getPath(),0700);StructStat st=Os.lstat(f.getPath());require(OsConstants.S_ISREG(st.st_mode)&&st.st_uid==android.os.Process.myUid()&&(st.st_mode&07777)==0700&&sha(f).equals(Pins406.FIX_SHA),"fixture identity/mode");return f;
    }
    private static boolean delete(File f){if(Files.isSymbolicLink(f.toPath()))return f.delete();if(!f.exists())return true;boolean okay=true;if(f.isDirectory()){File[] list=f.listFiles();if(list==null)return false;for(File k:list)okay=delete(k)&&okay;}return f.delete()&&okay;}
    private static final class Result {int exit;String raw;boolean complete;Map<String,Integer> count=new HashMap<>();int count(String s){return count.getOrDefault(s,0);}boolean has(String s){return raw.contains(s);} }
    private Result execute(File root,File box,File supervisor,File home,File tmp,String mode,boolean dyn,String label)throws Exception{
        resourceCheck();line("PF406_CASE_BEGIN="+label);
        ProcessBuilder pb=new ProcessBuilder(supervisor.getPath(),box.getPath(),root.getPath(),mode);pb.directory(root);pb.redirectErrorStream(true);Map<String,String> env=pb.environment();env.clear();
        env.put("PATH","/system/bin");env.put("HOME",home.getPath());env.put("TMPDIR",tmp.getPath());env.put("LC_ALL","C");env.put("BOX64_LOG","1");env.put("BOX64_DYNAREC",dyn?"1":"0");
        java.lang.Process p=pb.start();active.set(p);safe=false;long started=SystemClock.elapsedRealtime();
        ByteArrayOutputStream data=new ByteArrayOutputStream();AtomicBoolean overflow=new AtomicBoolean(),readFail=new AtomicBoolean();
        Thread reader=new Thread(()->{try(InputStream in=p.getInputStream()){byte[] b=new byte[4096];for(int n;(n=in.read(b))!=-1;){if(data.size()+n>LIMIT){overflow.set(true);p.destroy();break;}data.write(b,0,n);}}catch(IOException e){readFail.set(true);}},"ctype406-stderr-stdout");reader.start();
        boolean done=false;int exit=-1;
        try{
            while(!(done=p.waitFor(200,TimeUnit.MILLISECONDS))){
                if(cancel.get()||overflow.get()||SystemClock.elapsedRealtime()-started>30000){p.destroy();break;}
                try{resourceCheck();}catch(IOException guard){cancel.set(true);p.destroy();break;}
            }
            if(!done)done=p.waitFor(5,TimeUnit.SECONDS);if(!done){p.destroyForcibly();done=p.waitFor(3,TimeUnit.SECONDS);}
            if(done)exit=p.exitValue();
        }finally{
            if(p.isAlive()){p.destroy();if(!p.waitFor(5,TimeUnit.SECONDS)){p.destroyForcibly();p.waitFor(3,TimeUnit.SECONDS);}}
            active.compareAndSet(p,null);reader.join(2000);if(reader.isAlive()){p.getInputStream().close();reader.join(1000);}
        }
        require(!p.isAlive()&&!reader.isAlive(),"bounded process cleanup");
        Result r=new Result();r.exit=exit;r.raw=data.toString("UTF-8").replace("\u001b","").replace(root.getPath(),"<workspace>").replace(box.getParent(),"<native>").replace(supervisor.getParent(),"<native>");
        for(String x:r.raw.split("\\r?\\n")){String v=x.trim();r.count.put(v,r.count.getOrDefault(v,0)+1);}
        safe=r.count("PF406_KERNEL_NO_CHILDREN")==1||r.count("PF406_SUPERVISOR_INPUT_REJECTED")==1||r.count("PF406_SUPERVISOR_LAYOUT_REJECTED")==1||r.count("PF406_SUPERVISOR_LIFECYCLE_REJECTED")==1||r.count("PF406_SUPERVISOR_FORK_FAILED")==1;
        r.complete=done&&!cancel.get()&&!overflow.get()&&!readFail.get()&&safe&&r.count("PF406_SCOPE_THREAD_ONLY_ACTIVE")==1;
        line("PF406_CASE_RESULT "+label+" exit="+exit+" complete="+r.complete+" kernel_no_children="+safe+" dynarec_requested="+dyn+" elapsed_ms="+(SystemClock.elapsedRealtime()-started)+" log_bytes="+data.size()+" overflow="+overflow.get());
        log(label,r.raw);return r;
    }
    private static boolean positive(Result r){
        if(!r.complete||r.exit!=0||r.count("PF406_SUPERVISOR_CHILD_EXIT=0")!=1||
           r.count("PF406_LOCALE stage=startup_c_verified global=C thread_global=1 mb_cur_max=1 explicit_c_env=1")!=1||
           r.count("PF406_GUEST_INITIAL locale=C thread_global=1 mb_cur_max=1")!=1||
           r.count("PF406_GUEST_CTYPE_POSITIVE_COMPLETE")!=1)return false;
        for(String name:new String[]{"initial","env_empty","pthread"})if(r.count("PF406_GUEST_CTYPE_TABLES stage="+name+HASHES)!=1)return false;
        int empty=r.count("PF406_LOCALE stage=guest_empty_c result=C thread_global=1 mb_cur_max=1");return empty>=2&&empty<=8;
    }
    private static boolean negative(Result r,String mode){
        if(!r.complete||r.exit!=134||r.count("PF406_SUPERVISOR_CHILD_SIGNAL=6")!=1||r.has("PF406_NEGATIVE_UNEXPECTED_RETURN"))return false;
        if(mode.equals("utf8"))return r.count("PF406_GUEST_EXPLICIT_UTF8_SELECTED")==1&&r.count("PF399_GLIBC_CTYPE_LOCALE_UNSUPPORTED_FAIL_CLOSED")==1&&r.count.keySet().stream().anyMatch(x->x.matches("PF406_LOCALE stage=ctype_b_or_lower_rejected global=C\\.UTF-8 thread_global=1 mb_cur_max=([2-9]|[1-9][0-9]+) explicit_c_env=1"));
        return r.count("PF406_GUEST_EXPLICIT_THREAD_LOCALE_SELECTED")==1&&r.count("PF403_CTYPE_UPPER_UNSUPPORTED_LOCALE_FAIL_CLOSED")==1&&r.count("PF406_LOCALE stage=ctype_upper_rejected global=C thread_global=0 mb_cur_max=1 explicit_c_env=1")==1;
    }
    private void test(){
        File root=null;boolean pass=false,clean=false;
        try{
            line("PF406_ANDROID_TINY_CTYPE_ONLY_NO_WINE_GAME_NETWORK");resourceCheck();
            PackageInfo p=getPackageManager().getPackageInfo(getPackageName(),PackageManager.GET_SIGNING_CERTIFICATES);require(getPackageName().equals("com.playforge.diagnostics.ctype406")&&p.getLongVersionCode()==406&&signer(p),"package signer");
            File box=nativeFile(getApplicationInfo().nativeLibraryDir,"libbox64.so",Pins406.BOX_BYTES,Pins406.BOX_SHA),sup=nativeFile(getApplicationInfo().nativeLibraryDir,"libpf406-supervisor.so",Pins406.SUP_BYTES,Pins406.SUP_SHA);
            line("PF406_EXACT_SIGNER_AND_NATIVE_SHA_OK");line("PF406_ANDROID_PAGE_SIZE="+Os.sysconf(OsConstants._SC_PAGESIZE));require(getCacheDir().getUsableSpace()>=64L*1024*1024,"free space");
            root=Files.createTempDirectory(getCacheDir().getCanonicalFile().toPath(),"pf406-ctype-").toFile().getCanonicalFile();Os.chmod(root.getPath(),0700);
            File home=dir(root,"home"),tmp=dir(root,"tmp"),f=fixture(root);line("PF406_EXACT_PRIVATE_X86_FIXTURE_OK");
            File old=oldNative();
            if(old!=null){
                Result a=execute(root,old,sup,home,tmp,"positive",true,"previous");
                boolean refused=a.complete&&a.exit==134&&a.count("PF406_SUPERVISOR_CHILD_SIGNAL=6")==1&&a.has("PF399_GLIBC_CTYPE_LOCALE_UNSUPPORTED_FAIL_CLOSED");
                line("PF406_PREVIOUS_BASELINE_REFUSAL="+refused);require(safe,"previous cleanup");require(sha(old).equals(OLD_SHA),"previous native changed");
            }
            Result pos=execute(root,box,sup,home,tmp,"positive",true,"corrected_dynarec");
            boolean good=positive(pos)&&pos.has("Dynarec for ARM64");line("PF406_CORRECTED_DYNAREC_POSITIVE="+good);
            if(!good&&safe&&!cancel.get()){
                Result alt=execute(root,box,sup,home,tmp,"positive",false,"corrected_interpreter_fallback");
                line("PF406_INTERPRETER_FALLBACK_POSITIVE="+positive(alt)+" (separate diagnostic only)");
            }
            if(good&&safe&&!cancel.get()){
                Result u=execute(root,box,sup,home,tmp,"utf8",true,"negative_utf8");boolean un=negative(u,"utf8");line("PF406_EXPLICIT_UTF8_REFUSED="+un);
                if(un&&safe&&!cancel.get()){Result t=execute(root,box,sup,home,tmp,"thread",true,"negative_thread");boolean tn=negative(t,"thread");line("PF406_EXPLICIT_THREAD_LOCALE_REFUSED="+tn);pass=tn;}
            }
            if(safe){require(sha(f).equals(Pins406.FIX_SHA)&&sha(box).equals(Pins406.BOX_SHA)&&sha(sup).equals(Pins406.SUP_SHA),"inputs changed");line("PF406_ALL_INPUTS_UNCHANGED");}
        }catch(Exception e){pass=false;String reason=e.getMessage();if(reason==null||reason.contains("/")||reason.length()>100)reason="see stage";line("PF406_STOP="+e.getClass().getSimpleName()+": "+reason);}
        finally{
            java.lang.Process p=active.getAndSet(null);if(p!=null){p.destroy();try{if(!p.waitFor(5,TimeUnit.SECONDS))p.destroyForcibly();}catch(Exception ignored){}safe=false;}
            if(safe)clean=root==null||delete(root);
            line("PF406_TEMP_CLEANUP="+clean);line("PF406_ANDROID_CTYPE_RESULT="+(pass&&clean&&!cancel.get()?"PASS":"FAIL")+" NO_WINE_GAME_OR_FPS_CERTIFICATION");
            busy.set(false);runOnUiThread(()->{run.setEnabled(safe);stop.setEnabled(false);output.setText(snapshot());});
        }
    }
}
