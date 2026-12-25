package com.playforge.updater.delta394;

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
    private static final String PKG="com.playforge.playforge";
    private static final String CERT="6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477";
    private static final int INSTALL_REQUEST=394;
    private static final long MAX_TIME=10L*60*1000;
    private static final long FREE_REQUIRED=4L*1024*1024*1024;
    private TextView status;
    private Button prepare,install,cancel;
    private volatile boolean foreground,working,prepared,installerActive,alreadyUpdated;
    private final AtomicBoolean stopped=new AtomicBoolean(false);
    private volatile long deadline;
    private File verifiedSource;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        LinearLayout box=new LinearLayout(this);box.setOrientation(LinearLayout.VERTICAL);box.setPadding(24,24,24,24);
        TextView title=new TextView(this);title.setText("PlayForge • Offline update 393 → 394");title.setTextSize(20);box.addView(title);
        TextView intro=new TextView(this);intro.setText("تحديث صغير بدون إعادة تنزيل التطبيق الكامل. يتحقق من نسخة PF393 المثبتة ويعيد تكوين النسخة الموقعة الأصلية داخل مساحة مؤقتة خاصة. لا يقرأ بيانات ألعابك أو ملفات Wine. يحتاج نحو 4 جيجابايت مساحة حرة. التثبيت يتم من خلال نظام أندرويد وبموافقتك فقط.");intro.setTextSize(15);box.addView(intro);
        prepare=new Button(this);prepare.setText("1. Prepare verified update / تجهيز التحديث");box.addView(prepare);
        install=new Button(this);install.setText("2. Install verified PF394 / تثبيت التحديث");box.addView(install);
        cancel=new Button(this);cancel.setText("Cancel / clear temporary update");box.addView(cancel);
        status=new TextView(this);status.setTextIsSelectable(true);status.setTextSize(15);box.addView(status);
        ScrollView scroll=new ScrollView(this);scroll.addView(box);setContentView(scroll);
        prepare.setOnClickListener(v->prepareUpdate());
        install.setOnClickListener(v->installUpdate());
        cancel.setOnClickListener(v->{stopped.set(true);if(!working&&!installerActive){try{clearPrivate();prepared=false;show("Temporary update cleared. Main app unchanged.");}catch(Exception ex){show("Could not clear temporary update.");}buttons();}});
        show("Ready. Keep PlayForge Desktop GLX 394 and Guest GLX 388 installed. This helper updates the main PlayForge app only if it is the exact signed PF393. After PF394, use About → Check Update → Import local delta (.pfd) for future approved patches.");
        buttons();
    }
    @Override protected void onStart(){super.onStart();foreground=true;}
    @Override protected void onStop(){foreground=false;if(working)stopped.set(true);super.onStop();}
    @Override protected void onResume(){super.onResume();if(!working&&isTargetInstalled()){alreadyUpdated=true;try{clearPrivate();prepared=false;installerActive=false;show("PF394 is already installed and verified. Temporary update cleared.");}catch(Exception ex){show("PF394 installed; temporary cleanup needs retry.");}buttons();}}
    @Override protected void onDestroy(){stopped.set(true);super.onDestroy();}
    private void show(String message){runOnUiThread(()->{if(!isFinishing())status.setText(message);});}
    private void buttons(){runOnUiThread(()->{if(isFinishing())return;prepare.setEnabled(!working&&!installerActive&&!alreadyUpdated);install.setEnabled(!working&&prepared&&!installerActive);cancel.setEnabled(!installerActive);});}
    private void guard()throws IOException {Delta394.require(!stopped.get()&&foreground&&SystemClock.elapsedRealtime()<deadline,"Cancelled, backgrounded, or timed out");}
    private boolean signer(PackageInfo info)throws Exception {
        if(info==null||!PKG.equals(info.packageName)||info.signingInfo==null||info.signingInfo.hasMultipleSigners())return false;
        Signature[] sig=info.signingInfo.getApkContentsSigners();
        return sig!=null&&sig.length==1&&CERT.equals(Delta394.sha(sig[0].toByteArray()));
    }
    private PackageInfo installed()throws Exception {
        return getPackageManager().getPackageInfo(PKG,PackageManager.PackageInfoFlags.of(PackageManager.GET_SIGNING_CERTIFICATES));
    }
    private boolean isTargetInstalled(){try{PackageInfo i=installed();return i.getLongVersionCode()==394&&signer(i);}catch(Exception ex){return false;}}
    private File source()throws Exception {
        PackageInfo i=installed();
        Delta394.require(signer(i)&&i.getLongVersionCode()==393&&i.applicationInfo!=null,"Exact original signed PF393 required; use full PF394 download if different");
        Delta394.require(i.applicationInfo.splitSourceDirs==null||i.applicationInfo.splitSourceDirs.length==0,"Split install not supported; use full PF394 download");
        File f=new File(i.applicationInfo.sourceDir).getCanonicalFile();
        Delta394.require(f.getPath().startsWith("/data/app/")&&"base.apk".equals(f.getName())&&f.isFile()&&f.canRead()&&f.length()==Delta394.OLD_BYTES,"Exact installed public APK unavailable; use full PF394 download");
        return f;
    }
    private void target(File f)throws Exception {
        Delta394.require(f.isFile()&&f.length()==Delta394.NEW_BYTES,"Target APK size mismatch");
        PackageInfo i=getPackageManager().getPackageArchiveInfo(f.getAbsolutePath(),PackageManager.PackageInfoFlags.of(PackageManager.GET_SIGNING_CERTIFICATES));
        Delta394.require(i!=null&&i.getLongVersionCode()==394&&signer(i),"Target package, version or signer rejected");
    }
    private File temp(){return new File(VerifiedApkProvider.folder(this),"reconstruct.partial.apk");}
    private File sealTemp(){return new File(VerifiedApkProvider.folder(this),"seal.tmp");}
    private void clearPrivate()throws IOException {
        File root=VerifiedApkProvider.folder(this);
        if(!root.exists())return;
        Delta394.require(root.getCanonicalFile().getParentFile().equals(getCacheDir().getCanonicalFile()),"Private directory mismatch");
        for(File f:new File[]{temp(),sealTemp(),VerifiedApkProvider.seal(this),VerifiedApkProvider.apk(this)}){
            if(f.exists())Delta394.require(f.getCanonicalFile().getParentFile().equals(root.getCanonicalFile())&&f.delete(),"Private temporary file cleanup failed");
        }
    }
    private void folder()throws Exception {
        File root=VerifiedApkProvider.folder(this);
        if(!root.exists())Delta394.require(root.mkdir(),"Private update directory creation failed");
        Delta394.require(root.getCanonicalFile().getParentFile().equals(getCacheDir().getCanonicalFile()),"Private update directory mismatch");
        Os.chmod(root.getAbsolutePath(),0700);
        StructStat st=Os.lstat(root.getAbsolutePath());
        Delta394.require(OsConstants.S_ISDIR(st.st_mode)&&st.st_uid==android.os.Process.myUid(),"Private directory identity rejected");
    }
    private void seal(File partial)throws Exception {
        File finalApk=VerifiedApkProvider.apk(this),marker=VerifiedApkProvider.seal(this);
        Delta394.require(!finalApk.exists()&&!marker.exists(),"Existing output");
        Os.chmod(partial.getAbsolutePath(),0400);
        Delta394.require(partial.renameTo(finalApk),"Atomic APK promotion failed");
        try(FileOutputStream out=new FileOutputStream(sealTemp())){out.write(Delta394.NEW_SHA.getBytes(StandardCharsets.US_ASCII));out.getFD().sync();}
        Os.chmod(sealTemp().getAbsolutePath(),0400);
        Delta394.require(sealTemp().renameTo(marker)&&VerifiedApkProvider.ready(this),"Verified target seal failed");
    }
    private void progress(String stage,long done,long total){show(stage+"  "+(100L*done/total)+"%\nKeep this app open. Main PlayForge data is not modified.");}
    private void startWork(){working=true;stopped.set(false);deadline=SystemClock.elapsedRealtime()+MAX_TIME;buttons();}
    private void finishWork(){working=false;buttons();}
    private String safe(Throwable ex){String s=ex.getMessage();if(s==null||s.contains("/data/")||s.contains("/mnt/")||s.length()>240)return ex.getClass().getSimpleName()+": verification failed";return s;}
    private void prepareUpdate() {
        if(working||installerActive)return;startWork();prepared=false;
        new Thread(()->{
            boolean success=false;
            try {
                guard();File source=source();verifiedSource=source;folder();
                if(VerifiedApkProvider.ready(this)){
                    show("Verify existing prepared update...");
                    Delta394.require(Delta394.hashFile(VerifiedApkProvider.apk(this),Delta394.NEW_BYTES,this::guard,this::progress,"Verify saved PF394").equals(Delta394.NEW_SHA),"Saved target SHA mismatch");
                    target(VerifiedApkProvider.apk(this));
                    Delta394.require(Delta394.hashFile(source,Delta394.OLD_BYTES,this::guard,this::progress,"Verify installed PF393").equals(Delta394.OLD_SHA),"Installed PF393 SHA mismatch");
                }else{
                    clearPrivate();
                    Delta394.require(getCacheDir().getUsableSpace()>=FREE_REQUIRED,"At least 4 GiB free space required for update and Android staging");
                    byte[] patch;try(InputStream input=getAssets().open("PF393-to-PF394.pfd")){patch=Delta394.readAsset(input,Delta394.PATCH_BYTES);}
                    show("Verify exact installed signed PF393...");
                    Delta394.apply(source,patch,temp(),Delta394.APPROVED,this::guard,this::progress);
                    guard();target(temp());Delta394.require(source().equals(source),"Installed source changed");
                    seal(temp());
                }
                guard();Delta394.require(source().equals(source),"Installed source changed");
                prepared=true;success=true;
                show("PF394 verified: exact SHA, original signer and version.\nReady for Android installation. Tap Install verified PF394. No main app data changed.");
            }catch(Throwable ex){show("Update not prepared: "+safe(ex)+"\nIf source differs, use the full approved PF394 APK. Do not uninstall PlayForge.");}
            finally{
                if(!success){prepared=false;try{clearPrivate();}catch(Exception cleanup){show("Verification failed; temporary cleanup needs retry. Tap Clear temporary update. Main app untouched.");}}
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
                guard();Delta394.require(VerifiedApkProvider.ready(this),"Prepared APK not available");
                Delta394.require(verifiedSource!=null&&source().equals(verifiedSource),"Installed source changed; prepare again");
                File f=VerifiedApkProvider.apk(this);
                Delta394.require(Delta394.hashFile(f,Delta394.NEW_BYTES,this::guard,this::progress,"Verify before system install").equals(Delta394.NEW_SHA),"Target SHA mismatch");
                target(f);guard();Delta394.require(source().equals(verifiedSource),"Installed source changed");working=false;
                runOnUiThread(()->{
                    if(!foreground||stopped.get()||isFinishing()){buttons();return;}
                    try{
                        installerActive=true;buttons();
                        Intent i=new Intent(Intent.ACTION_VIEW).setDataAndType(VerifiedApkProvider.URI,"application/vnd.android.package-archive")
                            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                        i.setClipData(ClipData.newRawUri("Verified PF394",VerifiedApkProvider.URI));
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
            if(isTargetInstalled()){alreadyUpdated=true;try{clearPrivate();prepared=false;show("PF394 installed and original signer verified. Temporary files cleared.");}catch(Exception ex){show("PF394 installed; cleanup can be retried.");}}
            else show("Installation not confirmed. Original PlayForge remains available. You can retry installation or clear the temporary update.");
            buttons();
        }
    }
}
