package com.playforge.diagnostics.graphics365;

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
    private static native String nativeProbe();
    private final Handler handler = new Handler(Looper.getMainLooper());
    private boolean running;
    private String report = "";
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        final LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(24,24,24,24);
        final TextView title = new TextView(this);
        title.setText("PlayForge • اختبار الرسوم الأصلي PF365");
        title.setTextSize(22);
        root.addView(title);
        final TextView note = new TextView(this);
        note.setText("اختبار مستقل لقدرات Adreno. لا يشغّل لعبة ولا يغيّر PlayForge أو الملفات.");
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
        run.setOnClickListener(v -> {
            if(running)return;
            running=true;
            run.setEnabled(false);
            copy.setEnabled(false);
            result.setText("Testing native EGL and Vulkan capabilities... / جاري الاختبار");
            handler.postDelayed(() -> { if(running)result.setText("الاختبار لم ينته خلال المهلة. يمكنك إغلاق التطبيق دون التأثير على PlayForge."); },20000);
            new Thread(() -> {
                String out;
                try {
                    System.loadLibrary("pf365probe");
                    out=nativeProbe();
                } catch(Throwable e) {
                    out="PF365_NATIVE_PROBE_LOAD_FAILED type="+e.getClass().getSimpleName()+"\nPF365_REPORT_END\n";
                }
                final String finished=out;
                runOnUiThread(() -> {
                    report=finished;
                    running=false;
                    result.setText(report);
                    run.setEnabled(true);
                    copy.setEnabled(true);
                });
            },"PF365-fixed-native-probe").start();
        });
        copy.setOnClickListener(v -> {
            ClipboardManager cb=(ClipboardManager)getSystemService(Context.CLIPBOARD_SERVICE);
            cb.setPrimaryClip(ClipData.newPlainText("PF365 native capability report",report));
            copy.setText("Copied / تم النسخ");
        });
    }
}
