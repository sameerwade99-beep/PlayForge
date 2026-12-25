package com.playforge.diagnostics.guest387;

import android.app.*;
import android.os.Bundle;
import android.os.PowerManager;
import android.os.SystemClock;
import android.system.Os;
import android.system.OsConstants;
import android.system.StructStat;
import android.content.*;
import android.graphics.Typeface;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.zip.GZIPInputStream;

public final class MainActivity extends Activity {
    private TextView report;
    private Button start,copy,cancel;
    private volatile Process child;
    private volatile boolean active,foreground;
    private final AtomicBoolean stop=new AtomicBoolean(false);
    private final StringBuilder log=new StringBuilder();
    private static final int LIMIT=2*1024*1024;
    private static final long DEADLINE=12*60*1000L;
    private long deadline;
    @Override public void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        LinearLayout layout=new LinearLayout(this);layout.setOrientation(LinearLayout.VERTICAL);
        TextView title=new TextView(this);title.setText("PlayForge PF388 • Guest GLX\nOffline synthetic graphics only. No Wine or game files.");title.setTextSize(18);layout.addView(title);
        start=new Button(this);start.setText("Run guest graphics test • 4 GB RAM");layout.addView(start);
        cancel=new Button(this);cancel.setText("Cancel");cancel.setEnabled(false);layout.addView(cancel);
        copy=new Button(this);copy.setText("Copy report");layout.addView(copy);
        report=new TextView(this);report.setTypeface(Typeface.MONOSPACE);report.setTextIsSelectable(true);report.setTextSize(12);
        ScrollView scroll=new ScrollView(this);scroll.addView(report);layout.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));setContentView(layout);
        start.setOnClickListener(v->{if(active)return;active=true;stop.set(false);synchronized(log){log.setLength(0);}report.setText("");start.setEnabled(false);cancel.setEnabled(true);deadline=SystemClock.elapsedRealtime()+DEADLINE;new Thread(this::run,"pf388-run").start();});
        cancel.setOnClickListener(v->requestStop());
        copy.setOnClickListener(v->{String s;synchronized(log){s=log.toString();} ((android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("PF388",s));Toast.makeText(this,"Copied",Toast.LENGTH_SHORT).show();});
    }
    @Override protected void onStart(){super.onStart();foreground=true;}
    @Override protected void onStop(){foreground=false;if(active)requestStop();super.onStop();}
    @Override protected void onDestroy(){requestStop();super.onDestroy();}
    private void requestStop(){stop.set(true);Process p=child;if(p!=null)p.destroy();}
    private void emit(String s){
        synchronized(log){
            if(log.length()+s.length()+1>LIMIT){stop.set(true);Process p=child;if(p!=null)p.destroy();return;}
            log.append(s).append('\n');
        }
        runOnUiThread(()->{if(!isFinishing()){report.append(s+"\n");if(report.length()>65536)report.setText(report.getText().subSequence(report.length()-32768,report.length()));}});
    }
    private void check(boolean ok,String stage)throws IOException{if(!ok)throw new IOException(stage);}
    private void guard(boolean initial)throws IOException{
        check(!stop.get()&&foreground&&SystemClock.elapsedRealtime()<deadline,"cancel/background/deadline");
        ActivityManager.MemoryInfo mi=new ActivityManager.MemoryInfo();
        ((ActivityManager)getSystemService(ACTIVITY_SERVICE)).getMemoryInfo(mi);
        check(!mi.lowMemory&&mi.availMem >= (initial?6L:1L)*1024*1024*1024,"memory guard");
        PowerManager pm=(PowerManager)getSystemService(POWER_SERVICE);
        check(pm.getCurrentThermalStatus()<PowerManager.THERMAL_STATUS_SEVERE,"thermal guard");
    }
    private static String hex(byte[] b){StringBuilder s=new StringBuilder();for(byte v:b)s.append(String.format(Locale.US,"%02x",v&255));return s.toString();}
    private String hash(File f)throws Exception{
        MessageDigest md=MessageDigest.getInstance("SHA-256");byte[] buf=new byte[1024*1024];
        try(InputStream in=new BufferedInputStream(new FileInputStream(f))){int n;while((n=in.read(buf))!=-1){guard(false);md.update(buf,0,n);}}return hex(md.digest());
    }
    private void stage(String path,File out,long size,String expected,boolean gzip)throws Exception {
        MessageDigest md=MessageDigest.getInstance("SHA-256");long count=0;byte[] buf=new byte[1024*1024];
        try(InputStream raw=getAssets().open(path);InputStream in=gzip?new GZIPInputStream(raw,1024*1024):raw;OutputStream os=new BufferedOutputStream(new FileOutputStream(out))) {
            int n;while((n=in.read(buf))!=-1){guard(false);count+=n;check(count<=size,"asset size "+path);md.update(buf,0,n);os.write(buf,0,n);}
        }
        check(count==size&&hex(md.digest()).equals(expected),"asset pin "+path);
        check(out.setReadOnly(),"asset read-only "+path);
    }
    private static void remove(File f){if(f.isDirectory()){File[] cs=f.listFiles();if(cs!=null)for(File q:cs)remove(q);}if(!f.delete()&&f.exists())f.deleteOnExit();}
    private void run(){
        File work=new File(getCacheDir(),"guest388-"+SystemClock.elapsedRealtime());Process p=null;
        ExecutorService reader=null;
        try {
            guard(true);
            check(getCacheDir().getUsableSpace()>=Pins.MIN_FREE,"free storage guard");
            check(work.mkdir(),"private workspace");File fw=new File(work,"firmware");check(fw.mkdir(),"firmware folder");
            File nativeDir=new File(getApplicationInfo().nativeLibraryDir);
            for(String[] f:Pins.NATIVE){File n=new File(nativeDir,f[0]);check(n.isFile()&&hash(n).equals(f[1]),"native SHA "+f[0]);}
            emit("PF388_EXACT_NATIVE_SHA256_OK "+Pins.NATIVE.length);
            for(String[] f:Pins.ASSETS){File out=new File(work,f[1]);stage(f[0],out,Long.parseLong(f[2]),f[3],f[4].equals("gzip"));}
            File root=new File(work,"root.ext4");check(root.isFile(),"root absent");
            // Only the exact app-private disposable raw copy is writable to QEMU. Guest must mount ro,noload.
            // Existing protected engine fixed-sync predicate checks size, euid, link count and inode.
            Os.chmod(root.getAbsolutePath(),0600);
            StructStat st=Os.lstat(root.getAbsolutePath());
            check(OsConstants.S_ISREG(st.st_mode)&&st.st_uid==android.os.Process.myUid()&&st.st_nlink==1&&st.st_size==335544320L&&root.getCanonicalFile().getParentFile().equals(work.getCanonicalFile()),"private data inode guard");
            check(hash(root).equals(Pins.ROOT_SHA),"root pre-run SHA");
            emit("PF388_PRIVATE_DISPOSABLE_DATA_INODE_OK");
            emit("PF388_COMPACT_ROOT_PIN_OK bytes="+root.length()+"; guest RAM=4096 MiB; offline synthetic");
            guard(true);
            List<String> cmd=new ArrayList<>();
            Collections.addAll(cmd,new File(nativeDir,"libplayforge_qemu_game353.so").getAbsolutePath(),"-no-user-config","-L",fw.getAbsolutePath(),"-bios","bios-256k.bin","-machine","pc","-accel","tcg,thread=multi","-cpu","Nehalem,-vmx","-smp","8","-m","4096","-nodefaults","-device","virtio-vga-gl","-display","egl-headless,gl=es","-monitor","none","-serial","stdio","-nic","none","-no-reboot","-global","apic.vapic=off","-kernel",new File(work,"kernel").getAbsolutePath(),"-initrd",new File(work,"boot.cpio.gz").getAbsolutePath(),"-append","console=ttyS0 rdinit=/init panic=1","-drive","file="+root.getAbsolutePath()+",format=raw,if=ide,index=0,discard=ignore,detect-zeroes=off");
            ProcessBuilder pb=new ProcessBuilder(cmd).directory(work).redirectErrorStream(true);
            Map<String,String> env=pb.environment();for(String k:new String[]{"LD_PRELOAD","LD_LIBRARY_PATH","VK_ICD_FILENAMES","VK_DRIVER_FILES","VK_ADD_DRIVER_FILES","VK_LAYER_PATH","VK_ADD_LAYER_PATH","VK_INSTANCE_LAYERS","LIBGL_ALWAYS_SOFTWARE","MESA_GL_VERSION_OVERRIDE","MESA_GLES_VERSION_OVERRIDE","MESA_GLSL_VERSION_OVERRIDE","ZINK_DEBUG","MESA_LOADER_DRIVER_OVERRIDE","GALLIUM_DRIVER","EGL_PLATFORM"})env.remove(k);env.put("PATH","/system/bin");env.put("HOME",work.getAbsolutePath());env.put("TMPDIR",work.getAbsolutePath());
            env.put("LD_LIBRARY_PATH",nativeDir.getAbsolutePath());env.put("MESA_LOADER_DRIVER_OVERRIDE","zink");env.put("GALLIUM_DRIVER","zink");env.put("ZINK_DEBUG","norp");env.put("EGL_PLATFORM","surfaceless");env.put("PLAYFORGE_PF348_TRACE","1");
            env.remove("PLAYFORGE_LARGE_DISK_PATH");env.remove("PLAYFORGE_SCRATCH_DISK_PATH");
            env.put("PLAYFORGE_FIXED_SYNC_IO","1");env.put("PLAYFORGE_DATA_DISK_PATH",root.getAbsolutePath());env.put("PLAYFORGE_DATA_DISK_BYTES","335544320");
            // No global driver change, no system EGL/GLES filenames in the bundled native directory.
            check(!new File(nativeDir,"libEGL.so").exists()&&!new File(nativeDir,"libGLESv2.so").exists(),"system soname collision");
            emit("PF388_PROCESS_PRIVATE_ZINK_NORP_BEGIN");
            p=pb.start();child=p;check(p.isAlive(),"child start");
            final Process process=p;
            reader=Executors.newSingleThreadExecutor();
            Future<?> f=reader.submit(()->{
                try(InputStream input=new BufferedInputStream(process.getInputStream(),65536)){
                    StringBuilder line=new StringBuilder();int b;while((b=input.read())!=-1){
                        if(b=='\n'){emit(line.toString());line.setLength(0);}else if(b=='\t'||b>=32&&b<127){if(line.length()>=16384)throw new IOException("oversize child line");line.append((char)b);}
                    }
                    if(line.length()>0)emit(line.toString());
                }catch(IOException ex){if(!stop.get())throw new RuntimeException("child output failure",ex);}
            });
            while(p.isAlive()){guard(false);p.waitFor(250,TimeUnit.MILLISECONDS);}
            f.get(10,TimeUnit.SECONDS);int exit=p.exitValue();
            emit("PF388_CHILD_EXIT="+exit);
            check(hash(root).equals(Pins.ROOT_SHA),"root changed");
            emit("PF388_COMPACT_ROOT_UNCHANGED");
            check(exit==0,"guest exit");
            String output;synchronized(log){output=log.toString();}
            boolean host=output.matches("(?s).*PF251_ANDROID_QEMU_RENDERER=[^\\n]*zink[^\\n]*Adreno[^\\n]*.*");
            boolean guest=output.matches("(?s).*PF386_GLX_DRAW_RENDERER=virgl[^\\n]*zink[^\\n]*Adreno[^\\n]*direct=1.*");
            emit("PF388_ACTUAL_ADRENO_ZINK_HOST="+host+" GUEST_RENDERER="+guest);
            check(output.contains("PLAYFORGE_FIXED_SYNC_IO_ACTIVE")&&output.contains("PLAYFORGE_312_DATA_SYNC_IO_ACTIVE"),"fixed synchronous data route evidence");
            check(!output.contains("PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED"),"context owner rejection");
            for(String marker:Pins.REQUIRED)check(output.contains(marker),"guest marker "+marker);
            check(host&&guest,"actual hardware renderer evidence");
            emit("PF388_SYNTHETIC_GUEST_GRAPHICS_COMPLETE_NO_GAME_CERTIFICATION");
        }catch(Throwable ex){emit("PF388_FAILED="+ex.getClass().getSimpleName()+": "+String.valueOf(ex.getMessage()));}
        finally {
            if(p!=null&&p.isAlive()){p.destroy();try{if(!p.waitFor(3,TimeUnit.SECONDS)){p.destroyForcibly();p.waitFor(3,TimeUnit.SECONDS);}}catch(InterruptedException ex){Thread.currentThread().interrupt();}}
            boolean dead=p==null||!p.isAlive();child=null;if(reader!=null)reader.shutdownNow();
            if(dead)remove(work);
            emit("PF388_CHILD_STOPPED="+dead+" TEMP_CLEANUP="+!work.exists());
            active=false;runOnUiThread(()->{start.setEnabled(true);cancel.setEnabled(false);});
        }
    }
}
