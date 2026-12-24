package com.playforge.virgldiag;
import android.app.Activity;
import android.app.ActivityManager;
import android.os.Bundle;
import android.content.ClipboardManager;
import android.content.ClipData;
import android.content.Context;
import android.content.res.AssetManager;
import android.widget.*;
import android.view.ViewGroup;
import java.io.*;
import java.util.*;
import java.util.concurrent.TimeUnit;
import java.security.MessageDigest;
import java.nio.charset.StandardCharsets;

public final class MainActivity extends Activity {
 private static final String[] ASSETS={"kernel","initramfs.gz","firmware/bios-256k.bin","firmware/linuxboot_dma.bin","firmware/vgabios-virtio.bin","firmware/kvmvapic.bin"};
 private static final String[] NATIVES={"libpf351qemu.so","libvirglrenderer.so","libepoxy.so"};
 private static final long MAX_LOG=256*1024;
 private TextView result; private Button run,copy,stop; private volatile Process active; private volatile boolean cancel;
 private String report="";
 private static String sha(File f)throws Exception {
  MessageDigest d=MessageDigest.getInstance("SHA-256");byte[] buf=new byte[65536];
  try(InputStream in=new FileInputStream(f)){int n;while((n=in.read(buf))!=-1)d.update(buf,0,n);}
  StringBuilder s=new StringBuilder();for(byte b:d.digest())s.append(String.format(Locale.ROOT,"%02x",b&255));return s.toString();
 }
 private static void verify(File f,String[] m)throws Exception {
  if(!f.isFile()||f.length()!=Long.parseLong(m[1])||!sha(f).equals(m[0]))throw new IOException("Asset identity mismatch "+f.getName());
 }
 private Map<String,String[]> manifest()throws Exception {
  Map<String,String[]> m=new HashMap<>();
  try(BufferedReader b=new BufferedReader(new InputStreamReader(getAssets().open("pins.tsv"),StandardCharsets.UTF_8))){
    String l;while((l=b.readLine())!=null){String[] a=l.split("\t");if(a.length!=3||!a[0].matches("[a-f0-9]{64}")||!a[1].matches("[0-9]+")||m.put(a[2],a)!=null)throw new IOException("Manifest invalid");}
  }
  Set<String> names=new HashSet<>();for(String x:ASSETS)names.add("assets/"+x);for(String x:NATIVES)names.add("native/"+x);
  if(!m.keySet().equals(names))throw new IOException("Manifest inventory mismatch");
  return m;
 }
 private static void remove(File f){if(f.isDirectory()){File[] kids=f.listFiles();if(kids!=null)for(File k:kids)remove(k);}f.delete();}
 private String diagnostic(){
  StringBuilder log=new StringBuilder("PF351_ANDROID_QEMU_ISOLATED_DIAGNOSTIC\nNo Wine, games, or PlayForge data. Disposable guest only.\n");
  File root=null;Process proc=null;
  try{
   ActivityManager m=(ActivityManager)getSystemService(ACTIVITY_SERVICE);ActivityManager.MemoryInfo info=new ActivityManager.MemoryInfo();m.getMemoryInfo(info);
   long avail=info.availMem/(1024*1024);log.append("PF351_RESOURCE available_mib=").append(avail).append(" lowMemory=").append(info.lowMemory).append("\n");
   if(info.lowMemory||avail<3072||getCacheDir().getUsableSpace()<512L*1024*1024)throw new IOException("Not enough free RAM/storage for isolated 1536 MiB guest");
   root=File.createTempFile("pf351-","-vm",getCacheDir());if(!root.delete()||!root.mkdir())throw new IOException("Cannot allocate isolated cache");
   Map<String,String[]> pins=manifest();File libs=new File(getApplicationInfo().nativeLibraryDir);
   for(String a:NATIVES){File f=new File(libs,a);verify(f,pins.get("native/"+a));log.append("PF351_NATIVE_VERIFIED ").append(a).append("\n");}
   for(String a:ASSETS){if(cancel)throw new IOException("Cancelled");File f=new File(root,a);if(!f.getParentFile().exists()&&!f.getParentFile().mkdirs())throw new IOException("Cannot stage directory");
     try(InputStream in=getAssets().open(a,AssetManager.ACCESS_STREAMING);OutputStream out=new FileOutputStream(f)){byte[] b=new byte[65536];int n;while((n=in.read(b))!=-1){if(cancel)throw new IOException("Cancelled");out.write(b,0,n);}}
     verify(f,pins.get("assets/"+a));log.append("PF351_GUEST_VERIFIED ").append(a).append("\n");
   }
   File q=new File(libs,"libpf351qemu.so");String firmware=new File(root,"firmware").getAbsolutePath();
   List<String> args=Arrays.asList(q.getAbsolutePath(),"-no-user-config","-L",firmware,"-bios",new File(firmware,"bios-256k.bin").getAbsolutePath(),"-machine","pc","-accel","tcg,thread=single","-cpu","max,vendor=GenuineIntel,family=6,model=60,stepping=3","-smp","1","-m","1536","-nodefaults","-monitor","none","-serial","stdio","-nic","none","-no-reboot","-global","apic.vapic=off","-kernel",new File(root,"kernel").getAbsolutePath(),"-initrd",new File(root,"initramfs.gz").getAbsolutePath(),"-device","virtio-vga-gl","-display","egl-headless,gl=es","-append","console=ttyS0 loglevel=3 rdinit=/init panic=1 pf250=1");
   if(cancel)throw new IOException("Cancelled");
   ProcessBuilder pb=new ProcessBuilder(args).directory(root).redirectErrorStream(true);Map<String,String> env=pb.environment();env.put("HOME",root.getAbsolutePath());env.put("TMPDIR",root.getAbsolutePath());env.put("LD_LIBRARY_PATH",libs.getAbsolutePath());env.put("PLAYFORGE_PF348_TRACE","1");env.remove("LD_PRELOAD");
   proc=pb.start();active=proc;proc.getOutputStream().close();final Process p=proc;final StringBuilder evidence=new StringBuilder();final boolean[] limited={false};
   Thread reader=new Thread(()->{try(BufferedReader b=new BufferedReader(new InputStreamReader(p.getInputStream(),StandardCharsets.UTF_8))){String l;while((l=b.readLine())!=null){
     if(l.startsWith("PF")||l.startsWith("Error linking")||l.startsWith("Error:")||l.contains("Illegal shader")||l.contains("Dropping rendering")||l.contains("GL_RENDERER")){
       if(evidence.length()+l.length()+1<=MAX_LOG)evidence.append(l).append('\n');else limited[0]=true;
     }
   }}catch(IOException e){if(!cancel&&evidence.length()<MAX_LOG-200)evidence.append("PF351_OUTPUT_ERROR ").append(e.toString()).append('\n');}});reader.start();
   if(!proc.waitFor(360,TimeUnit.SECONDS)){proc.destroyForcibly();log.append("PF351_TIMEOUT\n");}
   if(!proc.waitFor(5,TimeUnit.SECONDS))throw new IOException("Process did not stop");
   reader.join(5000);log.append("PF351_PROCESS_EXIT=").append(proc.exitValue()).append(" cancelled=").append(cancel).append(" output_complete=").append(!reader.isAlive()&&!limited[0]).append("\n");log.append(evidence);
   boolean exact=!cancel&&!reader.isAlive()&&!limited[0]&&proc.exitValue()==0;
   String[] old={"FBO_CLEAR","UPLOAD","GPU_COPY","SINGLE","MRT","DUAL_SOURCE","DUAL_OUT_OF_RANGE_REJECTED"};
   for(String n:old)exact&=evidence.indexOf("PF348_CASE "+n+" PASS")>=0;
   String[] added={"IMPLICIT_INDEX0","LOCATION1_ONLY","EXPLICIT_INDEX0","API_INDEX0","DISABLED_TARGET1"};
   for(String n:added)exact&=evidence.indexOf("PF349_CASE "+n+" PASS")>=0;
   exact&=evidence.indexOf("PF351_CASE DUAL_STATE_TRANSITION PASS")>=0;
   exact&=evidence.indexOf("PF349_RAW_GLES_RESULT failures=0;")>=0;
   exact&=evidence.indexOf("PF250_GUEST_PROBE_COMPLETE")>=0;
   exact&=evidence.indexOf("PF251_ANDROID_QEMU_EGL_PIXEL_OK")>=0;
   exact&=evidence.indexOf("PF250_DRM_DRIVER=virtio_gpu 3D_FEATURE=1")>=0;
   exact&=evidence.indexOf("PF348_RENDERER virgl")>=0;
   log.append("PF351_ISOLATED_RESULT ").append(exact?"PASS":"FAIL").append(" (actual guest, not Wine/game certification)\n");
  }catch(Exception e){log.append("PF351_ANDROID_ERROR ").append(e.toString()).append("\n");}
  finally{if(proc!=null&&proc.isAlive())proc.destroyForcibly();active=null;if(root!=null)remove(root);}
  return log.toString();
 }
 @Override public void onCreate(Bundle b){super.onCreate(b);LinearLayout root=new LinearLayout(this);root.setOrientation(LinearLayout.VERTICAL);root.setPadding(18,18,18,18);
 TextView title=new TextView(this);title.setText("PF351 | QEMU VirGL diagnostic\nاختبار رسوميات مستقل لا يمس PlayForge أو ملفاته");title.setTextSize(20);root.addView(title);
 run=new Button(this);run.setText("Run diagnostic / تشغيل الفحص");root.addView(run);stop=new Button(this);stop.setText("Cancel / إيقاف");stop.setEnabled(false);root.addView(stop);copy=new Button(this);copy.setText("Copy report / نسخ التقرير");copy.setEnabled(false);root.addView(copy);
 ScrollView scroll=new ScrollView(this);result=new TextView(this);result.setTextIsSelectable(true);result.setText("Run on tablet; keep app open during the test.");scroll.addView(result);root.addView(scroll,new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT,0,1));setContentView(root);
 run.setOnClickListener(v->{cancel=false;run.setEnabled(false);stop.setEnabled(true);copy.setEnabled(false);result.setText("Running isolated QEMU graphics test (up to 6 minutes)…");new Thread(()->{final String text=diagnostic();runOnUiThread(()->{report=text;result.setText(report);run.setEnabled(true);stop.setEnabled(false);copy.setEnabled(true);});}).start();});
 stop.setOnClickListener(v->{cancel=true;Process p=active;if(p!=null)p.destroyForcibly();});
 copy.setOnClickListener(v->{((ClipboardManager)getSystemService(Context.CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("PF351 isolated QEMU VirGL",report));Toast.makeText(this,"Report copied",Toast.LENGTH_SHORT).show();});
 }
 @Override protected void onDestroy(){cancel=true;Process p=active;if(p!=null)p.destroyForcibly();super.onDestroy();}
}