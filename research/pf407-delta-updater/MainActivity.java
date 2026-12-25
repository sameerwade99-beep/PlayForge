package com.playforge.updater.wine407;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ClipData;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.os.Bundle;
import android.os.SystemClock;
import android.net.Uri;
import android.provider.Settings;
import android.system.Os;
import android.system.OsConstants;
import android.system.StructStat;
import android.view.WindowManager;
import android.widget.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.atomic.AtomicBoolean;

public final class MainActivity extends Activity {
    private static final String PKG="com.playforge.diagnostics.wine404";
    private static final String SECONDARY_PKG="com.playforge.diagnostics.ctype406";
    private static final String CERT="6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477";
    private static final int INSTALL_REQUEST=407;
    private static final long MAX_TIME=10L*60*1000;
    private static final long FREE_REQUIRED=512L*1024*1024;
    private TextView status;
    private Button prepare,install,cancel;
    private volatile boolean foreground,working,prepared,installerActive,alreadyUpdated;
    private final AtomicBoolean stopped=new AtomicBoolean(false);
    private volatile long deadline;
    private static final class SourcePin {
        final File file;final long dev,ino,bytes,mtime;
        SourcePin(File f,StructStat s){file=f;dev=s.st_dev;ino=s.st_ino;bytes=s.st_size;mtime=s.st_mtime;}
        boolean same(SourcePin p){return p!=null&&file.equals(p.file)&&dev==p.dev&&ino==p.ino&&bytes==p.bytes&&mtime==p.mtime;}
    }
    private SourcePin verifiedSource,verifiedSecondary;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        LinearLayout box=new LinearLayout(this);box.setOrientation(LinearLayout.VERTICAL);box.setPadding(24,24,24,24);
        TextView title=new TextView(this);title.setText("PlayForge • PF405 + PF406 → PF407");title.setTextSize(20);box.addView(title);
        TextView intro=new TextView(this);intro.setText("تحديث صغير بدون إعادة تنزيل التطبيق الكامل. يتحقق من أداتي PF405 وPF406 المثبتتين ويعيد تكوين النسخة الموقعة الأصلية داخل مساحة مؤقتة خاصة. لا يقرأ بيانات ألعابك أو ملفات Wine. يحتاج نحو 512 ميجابايت مساحة حرة. التثبيت يتم من خلال نظام أندرويد وبموافقتك فقط.");intro.setTextSize(15);box.addView(intro);
        prepare=new Button(this);prepare.setText("1. Prepare verified update / تجهيز التحديث");box.addView(prepare);
        install=new Button(this);install.setText("2. Install verified PF407 / تثبيت التحديث");box.addView(install);
        cancel=new Button(this);cancel.setText("Cancel / clear temporary update");box.addView(cancel);
        status=new TextView(this);status.setTextIsSelectable(true);status.setTextSize(15);box.addView(status);
        ScrollView scroll=new ScrollView(this);scroll.addView(box);setContentView(scroll);
        prepare.setOnClickListener(v->prepareUpdate());
        install.setOnClickListener(v->installUpdate());
        cancel.setOnClickListener(v->{stopped.set(true);if(!working&&!installerActive){try{clearPrivate();prepared=false;show("Temporary update cleared. Diagnostic app unchanged.");}catch(Exception ex){show("Could not clear temporary update.");}buttons();}});
        show("Ready. Keep both exact signed PF405 Windows PE64 and PF406 C-Locale diagnostics installed. This helper updates only PF405 to PF407 using their existing public APK bytes. Main PlayForge and PF406 remain unchanged.");
        buttons();
    }
    @Override protected void onStart(){super.onStart();foreground=true;}
    @Override protected void onStop(){foreground=false;if(working)stopped.set(true);super.onStop();}
    @Override protected void onResume(){super.onResume();if(!working&&isTargetInstalled()){alreadyUpdated=true;try{clearPrivate();prepared=false;installerActive=false;show("PF407 is already installed and verified. Temporary update cleared.");}catch(Exception ex){show("PF407 installed; temporary cleanup needs retry.");}buttons();}}
    @Override protected void onDestroy(){stopped.set(true);super.onDestroy();}
    private void show(String message){runOnUiThread(()->{if(!isFinishing())status.setText(message);});}
    private void buttons(){runOnUiThread(()->{if(isFinishing())return;prepare.setEnabled(!working&&!installerActive&&!alreadyUpdated);install.setEnabled(!working&&prepared&&!installerActive);cancel.setEnabled(!installerActive);});}
    private void guard()throws IOException {Delta407.require(!stopped.get()&&foreground&&SystemClock.elapsedRealtime()<deadline,"Cancelled, backgrounded, or timed out");}
    private boolean signer(PackageInfo info,String pkg)throws Exception {
        if(info==null||!pkg.equals(info.packageName)||info.signingInfo==null||info.signingInfo.hasMultipleSigners())return false;
        Signature[] sig=info.signingInfo.getApkContentsSigners();
        return sig!=null&&sig.length==1&&CERT.equals(Delta407.sha(sig[0].toByteArray()));
    }
    private PackageInfo installed(String pkg)throws Exception {
        return getPackageManager().getPackageInfo(pkg,PackageManager.PackageInfoFlags.of(PackageManager.GET_SIGNING_CERTIFICATES));
    }
    private boolean isTargetInstalled(){try{PackageInfo i=installed(PKG);return i.getLongVersionCode()==407&&signer(i,PKG);}catch(Exception ex){return false;}}
    private SourcePin source(String pkg,long version,long bytes)throws Exception {
        PackageInfo i=installed(pkg);
        Delta407.require(signer(i,pkg)&&i.getLongVersionCode()==version&&i.applicationInfo!=null,"Exact signed PF"+version+" required; keep both PF405 and PF406 or use full PF407");
        Delta407.require(i.applicationInfo.splitSourceDirs==null||i.applicationInfo.splitSourceDirs.length==0,"Split install not supported; use full PF407 download");
        File f=new File(i.applicationInfo.sourceDir).getCanonicalFile();
        Delta407.require(f.getPath().startsWith("/data/app/")&&"base.apk".equals(f.getName())&&f.isFile()&&f.canRead()&&f.length()==bytes,"Exact installed public APK unavailable; use full PF407 download");
        StructStat st=Os.lstat(f.getAbsolutePath());
        Delta407.require(OsConstants.S_ISREG(st.st_mode)&&st.st_size==bytes,"Public APK identity rejected");
        return new SourcePin(f,st);
    }
    private SourcePin primary()throws Exception{return source(PKG,405,Delta407.OLD_BYTES);}
    private SourcePin secondary()throws Exception{return source(SECONDARY_PKG,406,Delta407.SECONDARY_BYTES);}
    private void sameSources(SourcePin a,SourcePin b)throws Exception{
        Delta407.require(a!=null&&b!=null&&a.same(primary())&&b.same(secondary())&&!a.file.equals(b.file),"Installed source changed");
    }
    private void target(File f)throws Exception {
        Delta407.require(f.isFile()&&f.length()==Delta407.NEW_BYTES,"Target APK size mismatch");
        PackageInfo i=getPackageManager().getPackageArchiveInfo(f.getAbsolutePath(),PackageManager.PackageInfoFlags.of(PackageManager.GET_SIGNING_CERTIFICATES));
        Delta407.require(i!=null&&i.getLongVersionCode()==407&&signer(i,PKG),"Target package, version or signer rejected");
    }
    private File temp(){return new File(VerifiedApkProvider.folder(this),"reconstruct.partial.apk");}
    private File sealTemp(){return new File(VerifiedApkProvider.folder(this),"seal.tmp");}
    private void clearPrivate()throws IOException {
        File root=VerifiedApkProvider.folder(this);
        if(!root.exists())return;
        Delta407.require(root.getCanonicalFile().getParentFile().equals(getCacheDir().getCanonicalFile()),"Private directory mismatch");
        for(File f:new File[]{temp(),sealTemp(),VerifiedApkProvider.seal(this),VerifiedApkProvider.apk(this)}){
            if(f.exists())Delta407.require(f.getCanonicalFile().getParentFile().equals(root.getCanonicalFile())&&f.delete(),"Private temporary file cleanup failed");
        }
    }
    private void folder()throws Exception {
        File root=VerifiedApkProvider.folder(this);
        if(!root.exists())Delta407.require(root.mkdir(),"Private update directory creation failed");
        Delta407.require(root.getCanonicalFile().getParentFile().equals(getCacheDir().getCanonicalFile()),"Private update directory mismatch");
        Os.chmod(root.getAbsolutePath(),0700);
        StructStat st=Os.lstat(root.getAbsolutePath());
        Delta407.require(OsConstants.S_ISDIR(st.st_mode)&&st.st_uid==android.os.Process.myUid(),"Private directory identity rejected");
    }
    private void seal(File partial)throws Exception {
        File finalApk=VerifiedApkProvider.apk(this),marker=VerifiedApkProvider.seal(this);
        Delta407.require(!finalApk.exists()&&!marker.exists(),"Existing output");
        Os.chmod(partial.getAbsolutePath(),0400);
        Delta407.require(partial.renameTo(finalApk),"Atomic APK promotion failed");
        try(FileOutputStream out=new FileOutputStream(sealTemp())){out.write(Delta407.NEW_SHA.getBytes(StandardCharsets.US_ASCII));out.getFD().sync();}
        Os.chmod(sealTemp().getAbsolutePath(),0400);
        Delta407.require(sealTemp().renameTo(marker)&&VerifiedApkProvider.ready(this),"Verified target seal failed");
    }
    private void progress(String stage,long done,long total){show(stage+"  "+(100L*done/total)+"%\nKeep this app open. Diagnostic app data is not modified.");}
    private void startWork(){working=true;stopped.set(false);deadline=SystemClock.elapsedRealtime()+MAX_TIME;buttons();}
    private void finishWork(){working=false;buttons();}
    private String safe(Throwable ex){String s=ex.getMessage();if(s==null||s.contains("/data/")||s.contains("/mnt/")||s.length()>240)return ex.getClass().getSimpleName()+": verification failed";return s;}
    private void prepareUpdate() {
        if(working||installerActive)return;startWork();prepared=false;
        new Thread(()->{
            boolean success=false;
            try {
                guard();SourcePin source=primary(),second=secondary();sameSources(source,second);verifiedSource=source;verifiedSecondary=second;folder();
                if(VerifiedApkProvider.ready(this)){
                    show("Verify existing prepared update...");
                    Delta407.require(Delta407.hashFile(VerifiedApkProvider.apk(this),Delta407.NEW_BYTES,this::guard,this::progress,"Verify saved PF407").equals(Delta407.NEW_SHA),"Saved target SHA mismatch");
                    target(VerifiedApkProvider.apk(this));
                    Delta407.require(Delta407.hashFile(source.file,Delta407.OLD_BYTES,this::guard,this::progress,"Verify installed PF405").equals(Delta407.OLD_SHA),"Installed PF405 SHA mismatch");
                    Delta407.require(Delta407.hashFile(second.file,Delta407.SECONDARY_BYTES,this::guard,this::progress,"Verify installed PF406").equals(Delta407.SECONDARY_SHA),"Installed PF406 SHA mismatch");
                }else{
                    clearPrivate();
                    Delta407.require(getCacheDir().getUsableSpace()>=FREE_REQUIRED,"At least 512 MiB free space required for update and Android staging");
                    byte[] patch;try(InputStream input=getAssets().open("PF405-PF406-to-PF407.pfd")){patch=Delta407.readAsset(input,Delta407.PATCH_BYTES);}
                    show("Verify exact installed signed PF405 and PF406...");
                    Delta407.apply(source.file,second.file,patch,temp(),Delta407.APPROVED,this::guard,this::progress);
                    guard();target(temp());sameSources(source,second);
                    seal(temp());
                }
                guard();sameSources(source,second);
                prepared=true;success=true;
                show("PF407 verified: exact SHA, original signer and version.\nReady for Android installation. Tap Install verified PF407. Diagnostic data is preserved. Main PlayForge unchanged.");
            }catch(Throwable ex){show("Update not prepared: "+safe(ex)+"\nIf source differs, use the full approved PF407 APK. Do not uninstall either PF405 or PF406.");}
            finally{
                if(!success){prepared=false;try{clearPrivate();}catch(Exception cleanup){show("Verification failed; temporary cleanup needs retry. Tap Clear temporary update. Diagnostic app untouched.");}}
                finishWork();
            }
        },"verify-and-reconstruct").start();
    }
    private void installUpdate(){
        if(!prepared||working||installerActive)return;
        if(!getPackageManager().canRequestPackageInstalls()){
            new AlertDialog.Builder(this).setTitle("Android installer permission")
                .setMessage("Android requires you to choose whether this offline updater may request installation. This is the standard system setting. You can cancel and use the full APK instead. Never bypass Play Protect or a security warning.")
                .setNegativeButton("Cancel",null).setPositiveButton("Open Android settings",(d,w)->{
                    try{startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,Uri.parse("package:"+getPackageName())));}catch(Exception ex){show("Android installer settings unavailable. Use full APK.");}
                }).show();return;
        }
        startWork();
        new Thread(()->{
            try{
                guard();Delta407.require(VerifiedApkProvider.ready(this),"Prepared APK not available");
                sameSources(verifiedSource,verifiedSecondary);
                Delta407.require(Delta407.hashFile(verifiedSource.file,Delta407.OLD_BYTES,this::guard,this::progress,"Reverify installed PF405").equals(Delta407.OLD_SHA),"Installed PF405 SHA mismatch");
                Delta407.require(Delta407.hashFile(verifiedSecondary.file,Delta407.SECONDARY_BYTES,this::guard,this::progress,"Reverify installed PF406").equals(Delta407.SECONDARY_SHA),"Installed PF406 SHA mismatch");
                File f=VerifiedApkProvider.apk(this);
                Delta407.require(Delta407.hashFile(f,Delta407.NEW_BYTES,this::guard,this::progress,"Verify before system install").equals(Delta407.NEW_SHA),"Target SHA mismatch");
                target(f);guard();sameSources(verifiedSource,verifiedSecondary);working=false;
                runOnUiThread(()->{
                    if(!foreground||stopped.get()||isFinishing()){buttons();return;}
                    try{
                        installerActive=true;buttons();
                        Intent i=new Intent(Intent.ACTION_VIEW).setDataAndType(VerifiedApkProvider.URI,"application/vnd.android.package-archive")
                            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                        i.setClipData(ClipData.newRawUri("Verified PF407",VerifiedApkProvider.URI));
                        i.putExtra(Intent.EXTRA_RETURN_RESULT,true);
                        startActivityForResult(i,INSTALL_REQUEST);
                        show("Android installer opened. Review the package and approve only if you want to update.");
                    }catch(Exception ex){installerActive=false;buttons();show("System installer unavailable; use full approved APK.");}
                });
            }catch(Throwable ex){prepared=false;finishWork();show("Install verification failed: "+safe(ex)+"\nPrepare again or use full APK.");}
        },"verify-before-install").start();
    }
    @Override protected void onActivityResult(int request,int result,Intent data){
        super.onActivityResult(request,result,data);
        if(request==INSTALL_REQUEST){
            installerActive=false;
            revokeUriPermission(VerifiedApkProvider.URI,Intent.FLAG_GRANT_READ_URI_PERMISSION);
            if(isTargetInstalled()){alreadyUpdated=true;try{clearPrivate();prepared=false;show("PF407 installed and original signer verified. Temporary files cleared.");}catch(Exception ex){show("PF407 installed; cleanup can be retried.");}}
            else show("Installation not confirmed. Original PF405 diagnostic remains available. You can retry installation or clear the temporary update.");
            buttons();
        }
    }
}
