package com.playforge.glesdiag;
import android.app.Activity;import android.os.Bundle;import android.content.ClipboardManager;import android.content.ClipData;import android.content.Context;import android.widget.*;import android.view.ViewGroup;
public class MainActivity extends Activity {
 static { System.loadLibrary("pf350gles"); }
 private static native String nativeRun();
 private TextView result; private Button run,copy; private String report="";
 @Override public void onCreate(Bundle b){super.onCreate(b);LinearLayout root=new LinearLayout(this);root.setOrientation(LinearLayout.VERTICAL);root.setPadding(18,18,18,18);
 TextView title=new TextView(this);title.setText("PF350 | Native GLES only\nفحص مستقل للرسوميات لا يغيّر PlayForge أو ملفاته");title.setTextSize(20);root.addView(title);
 run=new Button(this);run.setText("Run diagnostic / تشغيل الفحص");root.addView(run);copy=new Button(this);copy.setText("Copy report / نسخ التقرير");copy.setEnabled(false);root.addView(copy);
 ScrollView scroll=new ScrollView(this);result=new TextView(this);result.setTextIsSelectable(true);result.setText("Press Run to test 22 independent EGL contexts.");scroll.addView(result);root.addView(scroll,new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,0,1));setContentView(root);
 run.setOnClickListener(v->{run.setEnabled(false);copy.setEnabled(false);result.setText("Running...");
 new Thread(()->{String r;try{r=nativeRun();}catch(Throwable e){r="PF350_JNI_ERROR "+e;} final String text=r;runOnUiThread(()->{report=text;result.setText(report);run.setEnabled(true);copy.setEnabled(true);});}).start();});
 copy.setOnClickListener(v->{((ClipboardManager)getSystemService(Context.CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("PF350 native GLES",report));Toast.makeText(this,"Report copied",Toast.LENGTH_SHORT).show();});
 }
}