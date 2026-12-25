package com.playforge.diagnostics.graphics380;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.graphics.Typeface;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

public final class MainActivity extends Activity {
    private static native String nativeProbe(String nativeDir,int reportFd,boolean virglFallback);
    private static void verifyFixedModule(String dir) throws Exception {
        java.io.File root=new java.io.File(dir).getCanonicalFile();
        for(String[] item:ModulePins.FILES){
            java.io.File f=new java.io.File(root,item[0]).getCanonicalFile();
            if(!root.equals(f.getParentFile())||!f.isFile())throw new SecurityException("private module path");
            java.security.MessageDigest md=java.security.MessageDigest.getInstance("SHA-256");
            try(java.io.InputStream in=new java.io.FileInputStream(f)){byte[] b=new byte[65536];int n;while((n=in.read(b))!=-1)md.update(b,0,n);}
            StringBuilder h=new StringBuilder();for(byte b:md.digest())h.append(String.format(java.util.Locale.ROOT,"%02x",b&255));
            if(!h.toString().equals(item[1]))throw new SecurityException("private module SHA-256");
        }
    }
    private static String runVirglChild(String dir,java.io.File output) throws Exception {
        java.io.File root=new java.io.File(dir).getCanonicalFile();
        java.io.File exe=new java.io.File(root,"libpf380virgl.so").getCanonicalFile();
        if(!root.equals(exe.getParentFile())||!exe.isFile()||!exe.canExecute())throw new SecurityException("private child path");
        ProcessBuilder pb=new ProcessBuilder(exe.getAbsolutePath(),root.getAbsolutePath()).redirectErrorStream(true);
        java.util.Map<String,String> env=pb.environment();
        env.remove("LD_PRELOAD");env.remove("MESA_GL_VERSION_OVERRIDE");env.remove("MESA_GLSL_VERSION_OVERRIDE");env.remove("MESA_GLES_VERSION_OVERRIDE");env.remove("MESA_EXTENSION_OVERRIDE");
        env.put("LD_LIBRARY_PATH",root.getAbsolutePath());
        Process child=pb.start();
        java.util.concurrent.atomic.AtomicBoolean overflow=new java.util.concurrent.atomic.AtomicBoolean();
        Thread reader=new Thread(()->{try(java.io.InputStream in=child.getInputStream();java.io.OutputStream out=new java.io.FileOutputStream(output,false)){
            byte[] buf=new byte[4096];int count,total=0;while((count=in.read(buf))!=-1){int safe=Math.min(count,131072-total);if(safe>0){out.write(buf,0,safe);out.flush();total+=safe;}if(total>=131072){overflow.set(true);child.destroyForcibly();break;}}
        }catch(java.io.IOException e){child.destroyForcibly();}},"PF380-bounded-child-output");
        reader.start();
        boolean ended=child.waitFor(60,java.util.concurrent.TimeUnit.SECONDS);
        if(!ended){child.destroyForcibly();child.waitFor(5,java.util.concurrent.TimeUnit.SECONDS);}
        reader.join(3000);
        if(reader.isAlive()||overflow.get())throw new SecurityException("child diagnostic output bound");
        String text=new String(java.nio.file.Files.readAllBytes(output.toPath()),java.nio.charset.StandardCharsets.UTF_8);
        return text+"\nPF380_VIRGL_CHILD_EXIT="+(ended?String.valueOf(child.exitValue()):"TIMEOUT_KILLED")+"\n";
    }
    private final Handler handler = new Handler(Looper.getMainLooper());
    private boolean running;
    private String report = "";
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        final LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(24,24,24,24);
        final TextView title = new TextView(this);
        title.setText("PlayForge • اختبار VirGL + Zink PF380");
        title.setTextSize(22);
        root.addView(title);
        final TextView note = new TextView(this);
        note.setText("اختبار مستقل لـ VirGL وZink على Vulkan/Adreno. لا يشغّل لعبة ولا يغيّر PlayForge أو ملفاتك.");
        note.setTextSize(16);
        root.addView(note);
        final Button run = new Button(this);
        run.setText("Run native test / بدء الاختبار");
        root.addView(run);
        final Button copy = new Button(this);
        copy.setText("Copy report / نسخ التقرير");
        copy.setEnabled(false);
        root.addView(copy);
        final ScrollView scroll = new ScrollView(this);
        final TextView result = new TextView(this);
        result.setTypeface(Typeface.MONOSPACE);
        result.setTextIsSelectable(true);
        result.setTextSize(13);
        scroll.addView(result);
        root.addView(scroll,new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,0,1));
        setContentView(root);
        final java.io.File previous=new java.io.File(getFilesDir(),"pf380-report.txt");
        final java.io.File childReport=new java.io.File(getFilesDir(),"pf380-child-report.txt");
        try{String old="";if(childReport.isFile()&&childReport.length()<=131072)old=new String(java.nio.file.Files.readAllBytes(childReport.toPath()),java.nio.charset.StandardCharsets.UTF_8);if(previous.isFile()&&previous.length()<=65536)old+="\n"+new String(java.nio.file.Files.readAllBytes(previous.toPath()),java.nio.charset.StandardCharsets.UTF_8);if(!old.isEmpty()){report=old;result.setText(report);copy.setEnabled(true);}}catch(Exception ignored){}
        run.setOnClickListener(v -> {
            if(running)return;
            running=true;
            run.setEnabled(false);
            copy.setEnabled(false);
            result.setText("Testing private Zink EGL + Vulkan pixels... / جاري الاختبار");
            handler.postDelayed(() -> { if(running)result.setText("الاختبار لم ينته خلال المهلة. يمكنك إغلاق التطبيق دون التأثير على PlayForge."); },120000);
            new Thread(() -> {
                String out,child="";
                try {
                    String dir=getApplicationInfo().nativeLibraryDir;
                    verifyFixedModule(dir);
                    try{child=runVirglChild(dir,childReport);}catch(Exception e){child="PF380_VIRGL_CHILD_START_OR_OUTPUT_FAILURE type="+e.getClass().getSimpleName()+"\n";if(e instanceof SecurityException){java.nio.file.Files.write(childReport.toPath(),child.getBytes(java.nio.charset.StandardCharsets.UTF_8));throw e;}}
                    java.nio.file.Files.write(childReport.toPath(),child.getBytes(java.nio.charset.StandardCharsets.UTF_8));
                    if(child.contains("PF380_VIRGL_CHILD_EXIT=TIMEOUT_KILLED"))throw new IllegalStateException("child GPU timeout");
                    System.loadLibrary("pf380probe");
                    try(android.os.ParcelFileDescriptor fd=android.os.ParcelFileDescriptor.open(previous,android.os.ParcelFileDescriptor.MODE_CREATE|android.os.ParcelFileDescriptor.MODE_TRUNCATE|android.os.ParcelFileDescriptor.MODE_WRITE_ONLY)){out=nativeProbe(dir,fd.getFd(),!child.contains("PF380_REAL_VIRGL_GLES_HOST_INIT_CAPSETS_OK_NO_GUEST_CERTIFICATION")||!child.contains("PF380_VIRGL_CHILD_EXIT=0"));}
                } catch(Throwable e) {
                    out="PF380_NATIVE_PROBE_LOAD_FAILED type="+e.getClass().getSimpleName()+"\nPF380_REPORT_END\n";
                    try{java.nio.file.Files.write(previous.toPath(),out.getBytes(java.nio.charset.StandardCharsets.UTF_8));}catch(Exception ignored){}
                }
                final String finished=child+"\n"+out;
                runOnUiThread(() -> {
                    report=finished;
                    running=false;
                    result.setText(report);
                    run.setEnabled(false);
                    copy.setEnabled(true);
                });
            },"PF380-fixed-native-probe").start();
        });
        copy.setOnClickListener(v -> {
            ClipboardManager cb=(ClipboardManager)getSystemService(Context.CLIPBOARD_SERVICE);
            cb.setPrimaryClip(ClipData.newPlainText("PF380 Zink hardware test report",report));
            copy.setText("Copied / تم النسخ");
        });
    }
}
