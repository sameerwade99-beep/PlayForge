package com.playforge.updater.wine410;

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
    private static final String PKG="com.playforge.diagnostics.wine408";
    private static final String CERT="6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477";
    private static final int INSTALL_REQUEST=410;
    private static final long MAX_TIME=10L*60*1000;
    private static final long FREE_REQUIRED=512L*1024*1024;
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
        TextView title=new TextView(this);title.setText("PlayForge • Windows Error Diagnostic update 409 → 410");title.setTextSize(20);box.addView(title);
        TextView intro=new TextView(this);intro.setText("تحديث صغير بدون إعادة تنزيل التطبيق الكامل. يتحقق من أداة تشخيص Windows Error Diagnostic PF409 المثبتة ويعيد تكوين النسخة الموقعة الأصلية داخل مساحة مؤقتة خاصة. لا يقرأ بيانات ألعابك أو ملفات Wine. يحتاج نحو 512 ميجابايت مساحة حرة. التثبيت يتم من خلال نظام أندرويد وبموافقتك فقط.");intro.setTextSize(15);box.addView(intro);
        prepare=new Button(this);prepare.setText("1. Prepare verified update / تجهيز التحديث");box.addView(prepare);
        install=new Button(this);install.setText("2. Install verified PF410 / تثبيت التحديث");box.addView(install);
        cancel=new Button(this);cancel.setText("Cancel / clear temporary update");box.addView(cancel);
        status=new TextView(this);status.setTextIsSelectable(true);status.setTextSize(15);box.addView(status);
        ScrollView scroll=new ScrollView(this);scroll.addView(box);setContentView(scroll);
        prepare.setOnClickListener(v->prepareUpdate());
        install.setOnClickListener(v->installUpdate());
        cancel.setOnClickListener(v->{stopped.set(true);if(!working&&!installerActive){try{clearPrivate();prepared=false;show("Temporary update cleared. Diagnostic app unchanged.");}catch(Exception ex){show("Could not clear temporary update.");}buttons();}});
        show("Ready. Keep the exact signed PF409 Windows Error Diagnostic installed. This helper updates only PF409 to PF410; main PlayForge and existing files remain unchanged. After updating, open PF410 once to record baseline, then Copy report; do not Run. Reboot manually through normal Android controls if you choose. Reopen and check the gate is verified before deciding whether to Run.");
        buttons();
    }
    @Override protected void onStart(){super.onStart();foreground=true;}
    @Override protected void onStop(){foreground=false;if(working)stopped.set(true);super.onStop();}
    @Override protected void onResume(){super.onResume();if(!working&&isTargetInstalled()){alreadyUpdated=true;try{clearPrivate();prepared=false;installerActive=false;show("PF410 is already installed and verified. Temporary update cleared.");}catch(Exception ex){show("PF410 installed; temporary cleanup needs retry.");}buttons();}}
    @Override protected void onDestroy(){stopped.set(true);super.onDestroy();}
    private void show(String message){runOnUiThread(()->{if(!isFinishing())status.setText(message);});}
    private void buttons(){runOnUiThread(()->{if(isFinishing())return;prepare.setEnabled(!working&&!installerActive&&!alreadyUpdated);install.setEnabled(!working&&prepared&&!installerActive);cancel.setEnabled(!installerActive);});}
    private void guard()throws IOException {Delta410.require(!stopped.get()&&foreground&&SystemClock.elapsedRealtime()<deadline,"Cancelled, backgrounded, or timed out");}
    private boolean signer(PackageInfo info)throws Exception {
        if(info==null||!PKG.equals(info.packageName)||info.signingInfo==null||info.signingInfo.hasMultipleSigners())return false;
        Signature[] sig=info.signingInfo.getApkContentsSigners();
        return sig!=null&&sig.length==1&&CERT.equals(Delta410.sha(sig[0].toByteArray()));
    }
    private PackageInfo installed()throws Exception {
        return getPackageManager().getPackageInfo(PKG,PackageManager.PackageInfoFlags.of(PackageManager.GET_SIGNING_CERTIFICATES));
    }
    private boolean isTargetInstalled(){try{PackageInfo i=installed();return i.getLongVersionCode()==410&&signer(i);}catch(Exception ex){return false;}}
    private File source()throws Exception {
        PackageInfo i=installed();
        Delta410.require(signer(i)&&i.getLongVersionCode()==409&&i.applicationInfo!=null,"Exact original signed PF409 required; use full PF410 download if different");
        Delta410.require(i.applicationInfo.splitSourceDirs==null||i.applicationInfo.splitSourceDirs.length==0,"Split install not supported; use full PF410 download");
        File f=new File(i.applicationInfo.sourceDir).getCanonicalFile();
        Delta410.require(f.getPath().startsWith("/data/app/")&&"base.apk".equals(f.getName())&&f.isFile()&&f.canRead()&&f.length()==Delta410.OLD_BYTES,"Exact installed public APK unavailable; use full PF410 download");
        return f;
    }
    private void target(File f)throws Exception {
        Delta410.require(f.isFile()&&f.length()==Delta410.NEW_BYTES,"Target APK size mismatch");
        PackageInfo i=getPackageManager().getPackageArchiveInfo(f.getAbsolutePath(),PackageManager.PackageInfoFlags.of(PackageManager.GET_SIGNING_CERTIFICATES));
        Delta410.require(i!=null&&i.getLongVersionCode()==410&&signer(i),"Target package, version or signer rejected");
    }
    private File temp(){return new File(VerifiedApkProvider.folder(this),"reconstruct.partial.apk");}
    private File sealTemp(){return new File(VerifiedApkProvider.folder(this),"seal.tmp");}
    private void clearPrivate()throws IOException {
        File root=VerifiedApkProvider.folder(this);
        if(!root.exists())return;
        Delta410.require(root.getCanonicalFile().getParentFile().equals(getCacheDir().getCanonicalFile()),"Private directory mismatch");
        for(File f:new File[]{temp(),sealTemp(),VerifiedApkProvider.seal(this),VerifiedApkProvider.apk(this)}){
            if(f.exists())Delta410.require(f.getCanonicalFile().getParentFile().equals(root.getCanonicalFile())&&f.delete(),"Private temporary file cleanup failed");
        }
    }
    private void folder()throws Exception {
        File root=VerifiedApkProvider.folder(this);
        if(!root.exists())Delta410.require(root.mkdir(),"Private update directory creation failed");
        Delta410.require(root.getCanonicalFile().getParentFile().equals(getCacheDir().getCanonicalFile()),"Private update directory mismatch");
        Os.chmod(root.getAbsolutePath(),0700);
        StructStat st=Os.lstat(root.getAbsolutePath());
        Delta410.require(OsConstants.S_ISDIR(st.st_mode)&&st.st_uid==android.os.Process.myUid(),"Private directory identity rejected");
    }
    private void seal(File partial)throws Exception {
        File finalApk=VerifiedApkProvider.apk(this),marker=VerifiedApkProvider.seal(this);
        Delta410.require(!finalApk.exists()&&!marker.exists(),"Existing output");
        Os.chmod(partial.getAbsolutePath(),0400);
        Delta410.require(partial.renameTo(finalApk),"Atomic APK promotion failed");
        try(FileOutputStream out=new FileOutputStream(sealTemp())){out.write(Delta410.NEW_SHA.getBytes(StandardCharsets.US_ASCII));out.getFD().sync();}
        Os.chmod(sealTemp().getAbsolutePath(),0400);
        Delta410.require(sealTemp().renameTo(marker)&&VerifiedApkProvider.ready(this),"Verified target seal failed");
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
                guard();File source=source();verifiedSource=source;folder();
                if(VerifiedApkProvider.ready(this)){
                    show("Verify existing prepared update...");
                    Delta410.require(Delta410.hashFile(VerifiedApkProvider.apk(this),Delta410.NEW_BYTES,this::guard,this::progress,"Verify saved PF410").equals(Delta410.NEW_SHA),"Saved target SHA mismatch");
                    target(VerifiedApkProvider.apk(this));
                    Delta410.require(Delta410.hashFile(source,Delta410.OLD_BYTES,this::guard,this::progress,"Verify installed PF409").equals(Delta410.OLD_SHA),"Installed PF409 SHA mismatch");
                }else{
                    clearPrivate();
                    Delta410.require(getCacheDir().getUsableSpace()>=FREE_REQUIRED,"At least 512 MiB free space required for update and Android staging");
                    byte[] patch;try(InputStream input=getAssets().open("PF409-to-PF410.pfd")){patch=Delta410.readAsset(input,Delta410.PATCH_BYTES);}
                    show("Verify exact installed signed PF409...");
                    Delta410.apply(source,patch,temp(),Delta410.APPROVED,this::guard,this::progress);
                    guard();target(temp());Delta410.require(source().equals(source),"Installed source changed");
                    seal(temp());
                }
                guard();Delta410.require(source().equals(source),"Installed source changed");
                prepared=true;success=true;
                show("PF410 verified: exact SHA, original signer and version.\nReady for Android installation. Tap Install verified PF410. Diagnostic data is preserved. Main PlayForge unchanged.");
            }catch(Throwable ex){show("Update not prepared: "+safe(ex)+"\nIf source differs, use the full approved PF410 APK. Do not uninstall the PF409 diagnostic.");}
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
                guard();Delta410.require(VerifiedApkProvider.ready(this),"Prepared APK not available");
                Delta410.require(verifiedSource!=null&&source().equals(verifiedSource),"Installed source changed; prepare again");
                File f=VerifiedApkProvider.apk(this);
                Delta410.require(Delta410.hashFile(f,Delta410.NEW_BYTES,this::guard,this::progress,"Verify before system install").equals(Delta410.NEW_SHA),"Target SHA mismatch");
                target(f);guard();Delta410.require(source().equals(verifiedSource),"Installed source changed");working=false;
                runOnUiThread(()->{
                    if(!foreground||stopped.get()||isFinishing()){buttons();return;}
                    try{
                        installerActive=true;buttons();
                        Intent i=new Intent(Intent.ACTION_VIEW).setDataAndType(VerifiedApkProvider.URI,"application/vnd.android.package-archive")
                            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                        i.setClipData(ClipData.newRawUri("Verified PF410",VerifiedApkProvider.URI));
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
            if(isTargetInstalled()){alreadyUpdated=true;try{clearPrivate();prepared=false;show("PF410 installed and original signer verified. Temporary files cleared.");}catch(Exception ex){show("PF410 installed; cleanup can be retried.");}}
            else show("Installation not confirmed. Original PF409 diagnostic remains available. You can retry installation or clear the temporary update.");
            buttons();
        }
    }
}
