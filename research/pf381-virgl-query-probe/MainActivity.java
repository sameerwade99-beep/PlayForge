package com.playforge.diagnostics.graphics381;
import android.app.Activity;
import android.content.*;
import android.os.*;
import android.graphics.Typeface;
import android.view.ViewGroup;
import android.widget.*;
import java.io.*;
import java.nio.file.Files;
import java.nio.charset.StandardCharsets;
public final class MainActivity extends Activity {
    private static final String[] KEYS={"default","norp","noreorder","sync"};
    private static final Class<?>[] SERVICES={ProbeService.Default.class,ProbeService.Norp.class,ProbeService.Noreorder.class,ProbeService.Sync.class};
    private final Handler handler=new Handler(Looper.getMainLooper());
    private TextView result;private Button run,copy;private boolean running;private int index;private long since;private String report="";
    @Override public void onCreate(Bundle state){
        super.onCreate(state);LinearLayout root=new LinearLayout(this);root.setOrientation(LinearLayout.VERTICAL);root.setPadding(24,24,24,24);TextView title=new TextView(this);title.setText("PlayForge • اختبار VirGL + Query PF381");title.setTextSize(22);root.addView(title);
        TextView note=new TextView(this);note.setText("اختبار مستقل للمحرك ونتيجة استعلامات الرسوم. لا يغير PlayForge أو ملفاتك.");root.addView(note);
        run=new Button(this);run.setText("Run unified test / بدء الاختبار");root.addView(run);
        copy=new Button(this);copy.setText("Copy report / نسخ التقرير");root.addView(copy);
        ScrollView scroll=new ScrollView(this);result=new TextView(this);result.setTypeface(Typeface.MONOSPACE);result.setTextIsSelectable(true);result.setTextSize(13);scroll.addView(result);root.addView(scroll,new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,0,1));setContentView(root);
        refresh();copy.setEnabled(!report.isEmpty());
        run.setOnClickListener(v->{if(running)return;for(String k:KEYS){new File(getFilesDir(),"pf381-"+k+".done").delete();new File(getFilesDir(),"pf381-"+k+".txt").delete();}running=true;index=0;run.setEnabled(false);launch();});
        copy.setOnClickListener(v->{if(running)refresh();ClipboardManager cb=(ClipboardManager)getSystemService(Context.CLIPBOARD_SERVICE);cb.setPrimaryClip(ClipData.newPlainText("PF381 graphics test",report));copy.setText("Copied / تم النسخ");});
    }
    private void refresh(){
        StringBuilder all=new StringBuilder();
        for(String k:KEYS){File f=new File(getFilesDir(),"pf381-"+k+".txt");if(f.isFile()&&f.length()<=131072)try{all.append("\n--- ").append(k).append(" ---\n").append(new String(Files.readAllBytes(f.toPath()),StandardCharsets.UTF_8));}catch(IOException ignored){}}
        boolean allDone=true;for(String k:KEYS)allDone&=new File(getFilesDir(),"pf381-"+k+".done").isFile();if(allDone)all.append("\nPF381_ALL_DIFFERENTIAL_PROCESSES_FINISHED\n");report=all.toString();result.setText(report);copy.setEnabled(!report.isEmpty());
    }
    private void launch(){
        if(index==KEYS.length){running=false;refresh();copy.setEnabled(true);return;}
        since=SystemClock.elapsedRealtime();try{startService(new Intent(this,SERVICES[index]));}catch(Exception e){running=false;refresh();result.append("\nPF381_SERVICE_START_FAILED\n");return;}
        handler.postDelayed(this::poll,500);
    }
    private void poll(){
        if(!running)return;refresh();File done=new File(getFilesDir(),"pf381-"+KEYS[index]+".done");
        if(done.isFile()){index++;launch();return;}
        if(SystemClock.elapsedRealtime()-since>90000){stopService(new Intent(this,SERVICES[index]));running=false;result.append("\nPF381_PROCESS_TIMEOUT_STARTED="+KEYS[index]+"; no further GPU tests\n");report=result.getText().toString();copy.setEnabled(true);return;}
        handler.postDelayed(this::poll,500);
    }
}
