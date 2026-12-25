package com.playforge.diagnostics.graphics377;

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
    private static native String nativeProbe(String nativeDir,int reportFd);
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
    private final Handler handler = new Handler(Looper.getMainLooper());
    private boolean running;
    private String report = "";
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        final LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(24,24,24,24);
        final TextView title = new TextView(this);
        title.setText("PlayForge • اختبار Zink الحقيقي PF377");
        title.setTextSize(22);
        root.addView(title);
        final TextView note = new TextView(this);
        note.setText("اختبار مستقل لـ Zink على Vulkan/Adreno. لا يشغّل لعبة ولا يغيّر PlayForge أو ملفاتك.");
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
        final java.io.File previous=new java.io.File(getFilesDir(),"pf377-report.txt");
        try{if(previous.isFile()&&previous.length()<=65536){report=new String(java.nio.file.Files.readAllBytes(previous.toPath()),java.nio.charset.StandardCharsets.UTF_8);result.setText(report);copy.setEnabled(true);}}catch(Exception ignored){}
        run.setOnClickListener(v -> {
            if(running)return;
            running=true;
            run.setEnabled(false);
            copy.setEnabled(false);
            result.setText("Testing private Zink EGL + Vulkan pixels... / جاري الاختبار");
            handler.postDelayed(() -> { if(running)result.setText("الاختبار لم ينته خلال المهلة. يمكنك إغلاق التطبيق دون التأثير على PlayForge."); },60000);
            new Thread(() -> {
                String out;
                try {
                    String dir=getApplicationInfo().nativeLibraryDir;
                    verifyFixedModule(dir);
                    System.loadLibrary("pf377probe");
                    try(android.os.ParcelFileDescriptor fd=android.os.ParcelFileDescriptor.open(previous,android.os.ParcelFileDescriptor.MODE_CREATE|android.os.ParcelFileDescriptor.MODE_TRUNCATE|android.os.ParcelFileDescriptor.MODE_WRITE_ONLY)){out=nativeProbe(dir,fd.getFd());}
                } catch(Throwable e) {
                    out="PF377_NATIVE_PROBE_LOAD_FAILED type="+e.getClass().getSimpleName()+"\nPF377_REPORT_END\n";
                    try{java.nio.file.Files.write(previous.toPath(),out.getBytes(java.nio.charset.StandardCharsets.UTF_8));}catch(Exception ignored){}
                }
                final String finished=out;
                runOnUiThread(() -> {
                    report=finished;
                    running=false;
                    result.setText(report);
                    run.setEnabled(false);
                    copy.setEnabled(true);
                });
            },"PF377-fixed-native-probe").start();
        });
        copy.setOnClickListener(v -> {
            ClipboardManager cb=(ClipboardManager)getSystemService(Context.CLIPBOARD_SERVICE);
            cb.setPrimaryClip(ClipData.newPlainText("PF377 Zink hardware test report",report));
            copy.setText("Copied / تم النسخ");
        });
    }
}
