package com.playforge.diagnostics.desktop394;

import android.app.*;
import android.os.Bundle;
import android.os.PowerManager;
import android.os.SystemClock;
import android.system.Os;
import android.system.OsConstants;
import android.system.StructStat;
import android.content.*;
import android.content.pm.*;
import java.util.zip.ZipFile;
import java.util.zip.ZipEntry;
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
    private Button start,copy,cancel,copyResult;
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
        TextView title=new TextView(this);title.setText("PlayForge PF394 • Desktop callback diagnostic\nUses verified installed PF388 compact guest. No Wine or game files.");title.setTextSize(18);layout.addView(title);
        start=new Button(this);start.setText("Run desktop graphics test • 4 GB RAM");layout.addView(start);
        cancel=new Button(this);cancel.setText("Cancel");cancel.setEnabled(false);layout.addView(cancel);
        copy=new Button(this);copy.setText("Copy full report");layout.addView(copy);
        copyResult=new Button(this);copyResult.setText("Copy short result");layout.addView(copyResult);
        report=new TextView(this);report.setTypeface(Typeface.MONOSPACE);report.setTextIsSelectable(true);report.setTextSize(12);
        ScrollView scroll=new ScrollView(this);scroll.addView(report);layout.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));setContentView(layout);
        start.setOnClickListener(v->{if(active)return;active=true;stop.set(false);synchronized(log){log.setLength(0);}report.setText("");start.setEnabled(false);cancel.setEnabled(true);deadline=SystemClock.elapsedRealtime()+DEADLINE;new Thread(this::run,"pf394-run").start();});
        cancel.setOnClickListener(v->requestStop());
        copy.setOnClickListener(v->{String s;synchronized(log){s=log.toString();} ((android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("PF394",s));Toast.makeText(this,"Copied",Toast.LENGTH_SHORT).show();});
        copyResult.setOnClickListener(v->{String s;synchronized(log){s=shortResult(log.toString());} ((android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("PF394 short result",s));Toast.makeText(this,"Result copied",Toast.LENGTH_SHORT).show();});
    }
    private static String shortResult(String raw) {
        StringBuilder out=new StringBuilder("PF394 SHORT RESULT — not game certification\n");
        int callbacks=0, count=0; StringBuilder tail=new StringBuilder();
        for(String line:raw.split("\\n")) {
            if(line.startsWith("PF394_CHILD_")||line.startsWith("PF394_FAILED=")||line.startsWith("PF394_ACTUAL_")||line.startsWith("PF394_SYNTHETIC_GUEST_")) {
                if(tail.length()<2000)tail.append(line,0,Math.min(line.length(),240)).append('\n');
                continue;
            }
            if(line.startsWith("PF394_DESKTOP_CREATE_")||line.startsWith("PF394_DESKTOP_CURRENT_RESULT")) {
                if(callbacks++<16)out.append(line,0,Math.min(line.length(),240)).append('\n');
                continue;
            }
            if (line.startsWith("PF394_EXACT_") || line.startsWith("PF394_PROCESS_") ||
                line.startsWith("PF394_COMPACT_ROOT") || line.startsWith("PF394_CHILD_") ||
                line.startsWith("PF394_FAILED=") || line.startsWith("PF394_ACTUAL_") ||
                line.startsWith("PF394_SYNTHETIC_GUEST_") ||
                line.startsWith("PF394_DESKTOP_OWNER_BOUND") ||
                line.startsWith("PF394_DESKTOP_CREATE_") ||
                line.startsWith("PF394_DESKTOP_CURRENT_RESULT") ||
                line.startsWith("PF394_DESKTOP_VIRGL_INIT_") ||
                line.contains("PF394_DESKTOP_") && line.contains("REJECT") ||
                line.contains("PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED") ||
                line.startsWith("PF251_ANDROID_QEMU_RENDERER=") ||
                line.startsWith("PF251_ANDROID_QEMU_GL_VERSION=") ||
                line.startsWith("PF251C_VIRGL_CALLBACK_INIT_RESULT=") ||
                line.startsWith("PF392_ANDROID_DESKTOP_") ||
                line.startsWith("PF391_DERIVATIVE_CAP") ||
                line.startsWith("PF391_PIXEL") ||
                line.startsWith("PF391_FINE_COARSE_") ||
                line.startsWith("PF392_BOOT_AUGMENTATION_PASS") ||
                line.startsWith("PF386_SYNTHETIC_GUEST_PASS")) {
                // No arbitrary log forwarding; always retain final results under normal bounded fixture.
                if(count++<36)out.append(line,0,Math.min(line.length(),240)).append('\n');
            }
        }
        if(count>36||callbacks>16)out.append("Additional callback details in full report.\n");
        return out.append(tail).toString();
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
    private static final String BASE_PACKAGE="com.playforge.diagnostics.guest387";
    private static final long BASE_BYTES=122184612L;
    private static final String BASE_SHA="39efb55f8363a42fbe6795919ccc6155b6f46a29477550d86a2df454e23d6c74";
    private static final String CERT="6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477";
    private File approvedPublicBase()throws Exception {
        PackageInfo pi=getPackageManager().getPackageInfo(BASE_PACKAGE,PackageManager.PackageInfoFlags.of(PackageManager.GET_SIGNING_CERTIFICATES|PackageManager.GET_PERMISSIONS));
        check(BASE_PACKAGE.equals(pi.packageName)&&pi.getLongVersionCode()==388L&&pi.applicationInfo!=null,"Keep exact approved PF388 installed");
        SigningInfo si=pi.signingInfo;
        check(si!=null&&!si.hasMultipleSigners()&&si.getApkContentsSigners().length==1&&
              hex(MessageDigest.getInstance("SHA-256").digest(si.getApkContentsSigners()[0].toByteArray())).equals(CERT),"PF388 original signer rejected");
        check(pi.requestedPermissions==null||pi.requestedPermissions.length==0,"PF388 permissions mismatch");
        ApplicationInfo ai=pi.applicationInfo;
        check((ai.flags&ApplicationInfo.FLAG_DEBUGGABLE)==0&&(ai.splitSourceDirs==null||ai.splitSourceDirs.length==0),"PF388 installed code shape rejected");
        File base=new File(ai.sourceDir).getCanonicalFile();
        check(base.equals(new File(ai.sourceDir).getAbsoluteFile())&&base.getPath().startsWith("/data/app/")&&
              base.getName().equals("base.apk")&&base.isFile()&&base.canRead()&&base.length()==BASE_BYTES,"PF388 public installed APK unavailable");
        StructStat st=Os.lstat(base.getAbsolutePath());
        check(OsConstants.S_ISREG(st.st_mode)&&st.st_nlink==1&&st.st_size==BASE_BYTES,"PF388 code inode rejected");
        check(hash(base).equals(BASE_SHA),"PF388 installed APK SHA mismatch");
        return base;
    }
    private void stage(ZipFile base,String path,File out,long size,String expected,boolean gzip,boolean own)throws Exception {
        MessageDigest md=MessageDigest.getInstance("SHA-256");long count=0;byte[] buf=new byte[1024*1024];
        ZipEntry entry=own?null:base.getEntry("assets/"+path);
        if(!own)check(entry!=null&&!entry.isDirectory()&&entry.getSize()==(gzip?80083811L:size),"PF388 public asset pin");
        try(InputStream raw=own?getAssets().open(path):base.getInputStream(entry);
            InputStream in=gzip?new GZIPInputStream(raw,1024*1024):raw;
            OutputStream os=new BufferedOutputStream(new FileOutputStream(out))) {
            int n;while((n=in.read(buf))!=-1){guard(false);count+=n;check(count<=size,"asset size "+path);md.update(buf,0,n);os.write(buf,0,n);}
        }
        check(count==size&&hex(md.digest()).equals(expected),"asset pin "+path);
        check(out.setReadOnly(),"asset read-only "+path);
    }
    private static void remove(File f){if(f.isDirectory()){File[] cs=f.listFiles();if(cs!=null)for(File q:cs)remove(q);}if(!f.delete()&&f.exists())f.deleteOnExit();}
    private void run(){
        File work=new File(getCacheDir(),"desktop394-"+SystemClock.elapsedRealtime());Process p=null;
        ExecutorService reader=null;
        try {
            guard(true);
            check(getCacheDir().getUsableSpace()>=Pins.MIN_FREE,"free storage guard");
            check(work.mkdir(),"private workspace");File fw=new File(work,"firmware");check(fw.mkdir(),"firmware folder");
            File nativeDir=new File(getApplicationInfo().nativeLibraryDir);
            Set<String> names=new HashSet<>();for(String[] f:Pins.NATIVE){File n=new File(nativeDir,f[0]);names.add(f[0]);check(n.isFile()&&n.getCanonicalFile().equals(n.getAbsoluteFile())&&n.length()>0&&n.length()<=100000000L&&hash(n).equals(f[1]),"native SHA "+f[0]);}
            check(names.equals(new HashSet<>(Arrays.asList(Objects.requireNonNull(nativeDir.list())))),"exact native directory entries");
            emit("PF394_EXACT_NATIVE_SHA256_OK "+Pins.NATIVE.length);
            File publicBase=approvedPublicBase();
            StructStat publicBefore=Os.lstat(publicBase.getAbsolutePath());
            emit("PF394_EXACT_PF388_PUBLIC_CODE_CERT_SHA_OK");
            try(ZipFile base=new ZipFile(publicBase)){
                for(String[] f:Pins.ASSETS){
                    File out=new File(work,f[1]);stage(base,f[0],out,Long.parseLong(f[2]),f[3],f[4].equals("gzip"),f[5].equals("own"));
                }
            }
            File afterBase=approvedPublicBase();StructStat publicAfter=Os.lstat(afterBase.getAbsolutePath());
            check(afterBase.equals(publicBase)&&publicBefore.st_dev==publicAfter.st_dev&&publicBefore.st_ino==publicAfter.st_ino&&publicBefore.st_size==publicAfter.st_size,"PF388 public code changed during staging");
            emit("PF394_PF388_PUBLIC_CODE_UNCHANGED_NO_PRIVATE_ACCESS");
            File root=new File(work,"root.ext4");check(root.isFile(),"root absent");
            // Only the exact app-private disposable raw copy is writable to QEMU. Guest must mount ro,noload.
            // Existing protected engine fixed-sync predicate checks size, euid, link count and inode.
            Os.chmod(root.getAbsolutePath(),0600);
            StructStat st=Os.lstat(root.getAbsolutePath());
            check(OsConstants.S_ISREG(st.st_mode)&&st.st_uid==android.os.Process.myUid()&&st.st_nlink==1&&st.st_size==335544320L&&root.getCanonicalFile().getParentFile().equals(work.getCanonicalFile()),"private data inode guard");
            check(hash(root).equals(Pins.ROOT_SHA),"root pre-run SHA");
            emit("PF394_PRIVATE_DISPOSABLE_DATA_INODE_OK");
            emit("PF394_COMPACT_ROOT_PIN_OK bytes="+root.length()+"; guest RAM=4096 MiB; offline synthetic");
            guard(true);
            List<String> cmd=new ArrayList<>();
            Collections.addAll(cmd,new File(nativeDir,"libplayforge_qemu_desktop394.so").getAbsolutePath(),"-no-user-config","-L",fw.getAbsolutePath(),"-bios","bios-256k.bin","-machine","pc","-accel","tcg,thread=multi","-cpu","Nehalem,-vmx","-smp","8","-m","4096","-nodefaults","-device","virtio-vga-gl","-display","egl-headless,gl=core","-monitor","none","-serial","stdio","-nic","none","-no-reboot","-global","apic.vapic=off","-kernel",new File(work,"kernel").getAbsolutePath(),"-initrd",new File(work,"boot.cpio.gz").getAbsolutePath(),"-append","console=ttyS0 rdinit=/init panic=1","-drive","file="+root.getAbsolutePath()+",format=raw,if=ide,index=0,discard=ignore,detect-zeroes=off");
            ProcessBuilder pb=new ProcessBuilder(cmd).directory(work).redirectErrorStream(true);
            Map<String,String> env=pb.environment();for(String k:new String[]{"LD_PRELOAD","LD_LIBRARY_PATH","VK_ICD_FILENAMES","VK_DRIVER_FILES","VK_ADD_DRIVER_FILES","VK_LAYER_PATH","VK_ADD_LAYER_PATH","VK_INSTANCE_LAYERS","LIBGL_ALWAYS_SOFTWARE","MESA_GL_VERSION_OVERRIDE","MESA_GLES_VERSION_OVERRIDE","MESA_GLSL_VERSION_OVERRIDE","ZINK_DEBUG","MESA_LOADER_DRIVER_OVERRIDE","GALLIUM_DRIVER","EGL_PLATFORM"})env.remove(k);env.put("PATH","/system/bin");env.put("HOME",work.getAbsolutePath());env.put("TMPDIR",work.getAbsolutePath());
            env.put("LD_LIBRARY_PATH",nativeDir.getAbsolutePath());env.put("MESA_LOADER_DRIVER_OVERRIDE","zink");env.put("GALLIUM_DRIVER","zink");env.put("ZINK_DEBUG","norp");env.put("EGL_PLATFORM","surfaceless");env.put("PLAYFORGE_PF348_TRACE","1");
            env.remove("PLAYFORGE_LARGE_DISK_PATH");env.remove("PLAYFORGE_SCRATCH_DISK_PATH");
            env.put("PLAYFORGE_FIXED_SYNC_IO","1");env.put("PLAYFORGE_DATA_DISK_PATH",root.getAbsolutePath());env.put("PLAYFORGE_DATA_DISK_BYTES","335544320");
            // No global driver change, no system EGL/GLES filenames in the bundled native directory.
            check(!new File(nativeDir,"libEGL.so").exists()&&!new File(nativeDir,"libGLESv2.so").exists(),"system soname collision");
            emit("PF394_PROCESS_PRIVATE_ZINK_NORP_BEGIN");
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
            emit("PF394_CHILD_EXIT="+exit);
            check(hash(root).equals(Pins.ROOT_SHA),"root changed");
            emit("PF394_COMPACT_ROOT_UNCHANGED");
            check(exit==0,"guest exit");
            String output;synchronized(log){output=log.toString();}
            boolean host=output.matches("(?s).*PF251_ANDROID_QEMU_RENDERER=[^\\n]*zink[^\\n]*Adreno[^\\n]*.*");
            boolean guest=false;
            for(String line:output.split("\\n"))if(line.startsWith(Pins.GUEST_RENDERER_PREFIX)&&line.contains("virgl")&&line.contains("zink")&&line.contains("Adreno (TM) 830")&&line.contains("direct=1"))guest=true;
            emit("PF394_ACTUAL_ADRENO_ZINK_HOST="+host+" GUEST_RENDERER="+guest);
            check(output.contains("PLAYFORGE_FIXED_SYNC_IO_ACTIVE")&&output.contains("PLAYFORGE_312_DATA_SYNC_IO_ACTIVE"),"fixed synchronous data route evidence");
            check(!output.contains("PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED"),"context owner rejection");
            for(String marker:Pins.REQUIRED)check(output.contains(marker),"guest marker "+marker);
            check(host&&guest,"actual hardware renderer evidence");
            check(output.contains("PF394_DESKTOP_VIRGL_INIT_RETURN ret=0")&&output.contains("PF394_DESKTOP_CURRENT_RESULT")&&output.contains("PF394_DESKTOP_CREATE_RESULT")&&!output.contains("PF394_DESKTOP_CALLBACK_REJECT")&&!output.contains("PF394_DESKTOP_INIT_NO_VALID_CONTEXT_REJECTED"),"desktop callback proof");
            check(output.contains("PF392_ANDROID_DESKTOP_GL_VERIFIED glsl=4.60 profile=core actual_arb_derivative=1")&&output.contains("PF392_ANDROID_DESKTOP_DERIVATIVE_PIXEL_OK green=196 other=0")&&output.contains("PF392_ANDROID_VIRGL_DESKTOP_CALLBACK_SELECTED")&&output.contains("PF251C_VIRGL_CALLBACK_INIT_RESULT=0"),"actual desktop host and derivative evidence");
            emit("PF394_SYNTHETIC_GUEST_GRAPHICS_COMPLETE_NO_GAME_CERTIFICATION");
        }catch(Throwable ex){emit("PF394_FAILED="+ex.getClass().getSimpleName()+": "+String.valueOf(ex.getMessage()));}
        finally {
            if(p!=null&&p.isAlive()){p.destroy();try{if(!p.waitFor(3,TimeUnit.SECONDS)){p.destroyForcibly();p.waitFor(3,TimeUnit.SECONDS);}}catch(InterruptedException ex){Thread.currentThread().interrupt();}}
            boolean dead=p==null||!p.isAlive();child=null;if(reader!=null)reader.shutdownNow();
            if(dead)remove(work);
            emit("PF394_CHILD_STOPPED="+dead+" TEMP_CLEANUP="+!work.exists());
            active=false;runOnUiThread(()->{start.setEnabled(true);cancel.setEnabled(false);});
        }
    }
}
