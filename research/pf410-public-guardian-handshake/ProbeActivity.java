package com.playforge.diagnostics.wine408;
import android.app.Activity;
import android.app.ActivityManager;
import android.app.ApplicationExitInfo;
import android.util.AtomicFile;
import android.provider.Settings;
import android.content.*;
import android.content.pm.*;
import android.os.*;
import android.net.LocalServerSocket;
import android.net.LocalSocket;
import android.net.Credentials;
import android.system.*;
import android.widget.*;
import org.json.*;
import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.zip.*;
import java.security.SecureRandom;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.*;

public final class ProbeActivity extends Activity {
    private static final String CERT="6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477";
    private static final String BASE_OVERRIDES="mscoree,mshtml=;dnsapi=;winex11.drv=";
    private static final String OVERRIDES=BASE_OVERRIDES+";winemenubuilder.exe=";
    private static final String PUBLIC_PACKAGE="com.playforge.diagnostics.wine404";
    private static final String PUBLIC_SHA="427f47945c0b6f156626e857de60b6ba5a1ac3e5c6bac9875310af67ed7fbb0d";
    private static final long PUBLIC_BYTES=92129374L;
    private ZipFile publicZip;
    private final AtomicBoolean busy=new AtomicBoolean(),cancel=new AtomicBoolean();
    private final AtomicReference<java.lang.Process> active=new AtomicReference<>();
    private final StringBuilder report=new StringBuilder();
    private static final AtomicBoolean PROCESS_SESSION=new AtomicBoolean();
    private final AtomicBoolean uiQueued=new AtomicBoolean(),checkpointFailed=new AtomicBoolean();
    private AtomicFile checkpointFile;private Checkpoint409 checkpoint;private volatile boolean allowStart=false,sessionCheckpointReady=false;
    private static final int REPORT_LIMIT=65536;
    private static final AtomicBoolean CRASH_HANDLER_INSTALLED=new AtomicBoolean();
    private static final String CRASH_FILE="diagnostic410.crash";
    private static void atomicWrite(AtomicFile f,byte[] data)throws IOException{
        FileOutputStream out=null;
        try{out=f.startWrite();out.write(data);out.getFD().sync();f.finishWrite(out);out=null;}
        finally{if(out!=null)f.failWrite(out);}
    }
    private static byte[] boundedRead(AtomicFile f,int limit)throws IOException{
        try(InputStream in=f.openRead()){ByteArrayOutputStream b=new ByteArrayOutputStream();byte[] c=new byte[256];for(int n;(n=in.read(c))!=-1;){if(b.size()+n>limit)throw new IOException("bounded record");b.write(c,0,n);}return b.toByteArray();}
    }
    private static boolean pendingAtomic(AtomicFile f){
        return f.getBaseFile().exists()||new File(f.getBaseFile().getPath()+".new").exists()||new File(f.getBaseFile().getPath()+".bak").exists();
    }
    private void installCrashHandler(){
        if(!CRASH_HANDLER_INSTALLED.compareAndSet(false,true))return;
        final File dir=getApplicationContext().getFilesDir();
        final Thread.UncaughtExceptionHandler prior=Thread.getDefaultUncaughtExceptionHandler();
        Thread.setDefaultUncaughtExceptionHandler((thread,error)->{
            try{atomicWrite(new AtomicFile(new File(dir,CRASH_FILE)),CrashStamp410.encode(android.os.Process.myPid(),System.currentTimeMillis(),error));}
            catch(Throwable ignored){}
            finally{if(prior!=null)prior.uncaughtException(thread,error);else android.os.Process.killProcess(android.os.Process.myPid());}
        });
    }
    private void recoverCrash(){
        AtomicFile f=new AtomicFile(new File(getFilesDir(),CRASH_FILE));
        try{for(String line:CrashStamp410.decode(boundedRead(f,2048)))displayOnly(line);}
        catch(FileNotFoundException missing){if(pendingAtomic(f))displayOnly("PF410_CRASH_RECORD_UNAVAILABLE");}
        catch(Exception e){displayOnly("PF410_CRASH_RECORD_UNAVAILABLE");}
    }
    private boolean rebootGate(String id)throws Exception{
        int now=Settings.Global.getInt(getContentResolver(),Settings.Global.BOOT_COUNT);
        long elapsed=SystemClock.elapsedRealtime();
        AtomicFile f=new AtomicFile(new File(getFilesDir(),"diagnostic410.boot"));
        BootGate410 gate=null;
        try{gate=BootGate410.decode(boundedRead(f,128));}
        catch(FileNotFoundException missing){if(pendingAtomic(f))throw missing;}
        if(gate==null||!gate.session.equals(id)){
            gate=new BootGate410(id,now,elapsed);atomicWrite(f,gate.encode());
        }
        boolean later=gate.provesLaterBoot(id,now,elapsed);
        displayOnly("PF410_REBOOT_GATE before="+gate.boot+" current="+now+" verified="+later);
        return later;
    }
    private synchronized void archiveInterrupted()throws Exception{
        if(checkpoint==null||checkpoint.complete)return;
        String leaf="diagnostic410-prior-"+checkpoint.pid+"-"+checkpoint.started+".checkpoint";
        File dir=getFilesDir(),dest=new File(dir,leaf);
        File[] old=dir.listFiles((d,n)->n.matches("diagnostic410-prior-[0-9]+-[0-9]+\\.checkpoint"));
        require(old!=null&&(old.length<4||dest.exists()),"prior checkpoint archive bound");
        AtomicFile f=new AtomicFile(dest);byte[] bytes=checkpoint.encode();
        if(pendingAtomic(f)){require(Arrays.equals(bytes,boundedRead(f,Checkpoint409.MAX_BYTES)),"prior archive identity");}
        else atomicWrite(f,bytes);
    }
    private synchronized void saveCheckpoint()throws Exception{
        FileOutputStream out=null;try{byte[] data=checkpoint.encode();out=checkpointFile.startWrite();out.write(data);out.getFD().sync();checkpointFile.finishWrite(out);out=null;}finally{if(out!=null)checkpointFile.failWrite(out);}
    }
    private synchronized void recordMarker(String marker){
        if(!busy.get()||!sessionCheckpointReady||checkpoint==null||checkpoint.complete||checkpointFailed.get())return;
        String q=marker.replaceFirst("^(PF404_STAGED_FILES=[0-9]+)/264$","$1 of 264");
        if(!Checkpoint409.allowed(q))return;
        try{Checkpoint409 n=checkpoint.append(q);if(n!=checkpoint){checkpoint=n;saveCheckpoint();}}
        catch(Exception e){checkpointFailed.set(true);requestStop();}
    }
    private void queueReport(){
        if(uiQueued.compareAndSet(false,true))runOnUiThread(()->{uiQueued.set(false);output.setText(snapshot());});
    }
    private void recover(){
        boolean existing=false,unsettled=true;
        try{
            checkpointFile=new AtomicFile(new File(getFilesDir(),"diagnostic409.checkpoint"));
            recoverCrash();
            try(InputStream in=checkpointFile.openRead()){existing=true;checkpoint=Checkpoint409.decode(Checkpoint409.readBounded(in));}
            catch(FileNotFoundException missing){if(checkpointFile.getBaseFile().exists()||new File(checkpointFile.getBaseFile().getPath()+".bak").exists()||new File(checkpointFile.getBaseFile().getPath()+".new").exists())throw missing;}
            if(existing){add("PF409_RECOVERED_CHECKPOINT pid="+checkpoint.pid+" started_ms="+checkpoint.started+" state="+(checkpoint.complete?"COMPLETE":"INTERRUPTED_OR_UNSETTLED"));for(String x:checkpoint.lines)displayOnly(x);unsettled=!checkpoint.complete;}
            PackageInfo p=getPackageManager().getPackageInfo(getPackageName(),0);
            if(!existing){add("PF409_NO_PRIOR_DURABLE_REPORT_PF408_DID_NOT_PERSIST");unsettled=p.lastUpdateTime!=p.firstInstallTime;}
            ActivityManager am=(ActivityManager)getSystemService(ACTIVITY_SERVICE);
            int found=0;
            for(ApplicationExitInfo e:am.getHistoricalProcessExitReasons(getPackageName(),0,8)){
                if(found>=4)break;
                if(e.getPid()==android.os.Process.myPid()||e.getRealUid()!=android.os.Process.myUid()||!getPackageName().equals(e.getProcessName()))continue;
                int why=e.getReason();
                if(why==ApplicationExitInfo.REASON_PACKAGE_UPDATED||why==ApplicationExitInfo.REASON_PACKAGE_STATE_CHANGE)continue;
                if(e.getTimestamp()<p.firstInstallTime)continue;
                if(checkpoint!=null&&(e.getPid()!=checkpoint.pid||e.getTimestamp()<checkpoint.started))continue;
                if(checkpoint==null&&e.getTimestamp()>p.lastUpdateTime)continue;
                // Old Android versions can label an update USER_REQUESTED, so leave it unknown.
                if(why==ApplicationExitInfo.REASON_USER_REQUESTED&&Math.abs(p.lastUpdateTime-e.getTimestamp())<60000)continue;
                add("PF409_OWN_OS_EXIT reason="+why+" status="+e.getStatus()+" pid="+e.getPid()+" time_ms="+e.getTimestamp()+" pss_kb="+e.getPss()+" rss_kb="+e.getRss());found++;
            }
            if(found==0)add("PF409_OWN_OS_EXIT_UNAVAILABLE_NO_CAUSE_INFERRED");
            if(found>0&&!existing)unsettled=true;
            if(unsettled){
                add("PF409_PRIOR_CLEANUP_UNVERIFIED_NO_AUTOMATIC_RETRY");
                String id=checkpoint==null?"legacy408":checkpoint.pid+"-"+checkpoint.started;
                allowStart=!PROCESS_SESSION.get()&&rebootGate(id);
                if(allowStart)add("PF410_NEW_SYSTEM_BOOT_VERIFIED_OLD_SESSION_NOT_CERTIFIED_NO_AUTO_RUN");
                else add("PF410_MANUAL_DEVICE_REBOOT_REQUIRED_BEFORE_ANY_NEW_TEST");
            }
            else{allowStart=!PROCESS_SESSION.get();add("PF409_NO_AUTOMATIC_TEST_USER_ACTION_REQUIRED");}
        }catch(Exception e){add("PF409_RECOVERY_UNAVAILABLE_FAIL_CLOSED");allowStart=false;}
        runOnUiThread(()->start.setEnabled(allowStart&&!PROCESS_SESSION.get()));
    }
    private synchronized void displayOnly(String value){if(report.length()+Math.min(value.length(),1024)+1<=REPORT_LIMIT)report.append(value,0,Math.min(value.length(),1024)).append('\n');queueReport();}

    private TextView output;private Button start,stop;private boolean safeCleanup=true;
    private synchronized String snapshot(){return report.toString();}
    private void add(String value){recordMarker(value);displayOnly(value);}
    @Override public void onCreate(Bundle state){
        super.onCreate(state);installCrashHandler();LinearLayout panel=new LinearLayout(this);panel.setOrientation(LinearLayout.VERTICAL);panel.setPadding(20,20,20,20);
        TextView title=new TextView(this);title.setText("PlayForge | Verified Windows diagnostic 410\nRecover previous OS exit and durable evidence. No automatic rerun, no game, account or network.");title.setTextSize(19);panel.addView(title);
        start=new Button(this);start.setText("Run PE64 and CMD test (only if safe)");start.setEnabled(false);panel.addView(start);
        stop=new Button(this);stop.setText("Stop");stop.setEnabled(false);panel.addView(stop);
        Button copy=new Button(this);copy.setText("Copy report");panel.addView(copy);
        output=new TextView(this);output.setTextIsSelectable(true);output.setTextSize(13);
        ScrollView scroll=new ScrollView(this);scroll.addView(output);panel.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));setContentView(panel);
        start.setOnClickListener(v->{if(!allowStart||!PROCESS_SESSION.compareAndSet(false,true))return;if(!busy.compareAndSet(false,true)){PROCESS_SESSION.set(false);return;}cancel.set(false);sessionCheckpointReady=false;safeCleanup=true;synchronized(this){report.setLength(0);}start.setEnabled(false);stop.setEnabled(true);new Thread(this::run,"wine409-session").start();});
        stop.setOnClickListener(v->requestStop());
        copy.setOnClickListener(v->((ClipboardManager)getSystemService(Context.CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("Wine409",snapshot())));
        new Thread(this::recover,"pf409-recovery").start();
    }
    private void requestStop(){cancel.set(true);java.lang.Process p=active.get();if(p!=null)p.destroy();}
    @Override protected void onStop(){requestStop();super.onStop();}
    private static void require(boolean yes,String reason)throws IOException{if(!yes)throw new IOException(reason);}
    private void resourceCheck()throws IOException{
        if(cancel.get()||checkpointFailed.get())throw new IOException("cancelled or checkpoint failed");
        ActivityManager am=(ActivityManager)getSystemService(ACTIVITY_SERVICE);ActivityManager.MemoryInfo mem=new ActivityManager.MemoryInfo();am.getMemoryInfo(mem);
        if(mem.lowMemory||mem.availMem<2L*1024*1024*1024){add("PF404_MEMORY_GUARD_STOP");throw new IOException("memory");}
        PowerManager pm=(PowerManager)getSystemService(POWER_SERVICE);
        if(pm.getCurrentThermalStatus()>=PowerManager.THERMAL_STATUS_SEVERE){add("PF404_THERMAL_GUARD_STOP");throw new IOException("thermal");}
    }
    private static String hex(byte[] a){StringBuilder b=new StringBuilder();for(byte v:a)b.append(String.format(Locale.ROOT,"%02x",v&255));return b.toString();}
    private static String hash(byte[] b)throws Exception{return hex(MessageDigest.getInstance("SHA-256").digest(b));}
    private static String sha(File f)throws Exception{MessageDigest d=MessageDigest.getInstance("SHA-256");try(InputStream in=new FileInputStream(f)){byte[] b=new byte[65536];for(int n;(n=in.read(b))!=-1;)d.update(b,0,n);}return hex(d.digest());}
    private void verifyIdentity()throws Exception{
        PackageInfo info=getPackageManager().getPackageInfo(getPackageName(),PackageManager.GET_SIGNING_CERTIFICATES);
        require(getPackageName().equals("com.playforge.diagnostics.wine408")&&info.getLongVersionCode()==410&&info.signingInfo!=null,"package");
        android.content.pm.Signature[] s=info.signingInfo.getApkContentsSigners();require(s.length==1&&CERT.equals(hash(s[0].toByteArray())),"signer");
    }
    private File exactNative(String n,long bytes,String h)throws Exception{
        File f=new File(getApplicationInfo().nativeLibraryDir,n);
        require(f.isFile()&&f.getCanonicalFile().equals(f.getAbsoluteFile())&&f.canExecute()&&f.length()==bytes&&sha(f).equals(h),"native identity");return f;
    }
    private static final class PublicSource {final File file;final long dev,ino,size;PublicSource(File f,StructStat st){file=f;dev=st.st_dev;ino=st.st_ino;size=st.st_size;}}
    private static boolean originalSigner(PackageInfo p)throws Exception{
        if(p.signingInfo==null)return false;android.content.pm.Signature[] a=p.signingInfo.getApkContentsSigners();
        return a.length==1&&CERT.equals(hash(a[0].toByteArray()));
    }
    private String hashPublic(File f)throws Exception{
        MessageDigest d=MessageDigest.getInstance("SHA-256");long count=0,next=8L*1024*1024;
        try(InputStream in=new FileInputStream(f)){byte[] b=new byte[65536];for(int n;(n=in.read(b))!=-1;){count+=n;require(count<=PUBLIC_BYTES,"public APK bound");d.update(b,0,n);if(count>=next){resourceCheck();next+=8L*1024*1024;}}}
        require(count==PUBLIC_BYTES,"public APK size");return hex(d.digest());
    }
    private PublicSource verifyPublicSource(PublicSource expected,boolean fullHash)throws Exception{
        PackageInfo p=getPackageManager().getPackageInfo(PUBLIC_PACKAGE,PackageManager.GET_SIGNING_CERTIFICATES);
        require(p.packageName.equals(PUBLIC_PACKAGE)&&p.getLongVersionCode()==407&&originalSigner(p)&&p.applicationInfo!=null,"installed PF407 identity");
        ApplicationInfo ai=p.applicationInfo;require(ai.splitSourceDirs==null||ai.splitSourceDirs.length==0,"split APK not supported");
        File f=new File(ai.sourceDir);
        require(f.getPath().startsWith("/data/app/")&&f.getName().equals("base.apk")&&f.getCanonicalFile().equals(f.getAbsoluteFile())&&f.isFile()&&f.canRead(),"public APK access");
        StructStat st=Os.lstat(f.getPath());require(OsConstants.S_ISREG(st.st_mode)&&st.st_size==PUBLIC_BYTES,"public APK file");
        if(expected!=null)require(expected.file.equals(f)&&expected.dev==st.st_dev&&expected.ino==st.st_ino&&expected.size==st.st_size,"public APK replaced");
        if(fullHash)require(hashPublic(f).equals(PUBLIC_SHA),"public APK hash");
        StructStat end=Os.lstat(f.getPath());require(end.st_dev==st.st_dev&&end.st_ino==st.st_ino&&end.st_size==st.st_size,"public APK changed");
        return new PublicSource(f,st);
    }
    private InputStream payload(String name,long ceiling)throws IOException{
        require(publicZip!=null&&name.matches("payload/(?:manifest\\.json|headless-profile\\.json|blobs/[0-9a-f]{64})"),"payload entry");
        ZipEntry e=publicZip.getEntry("assets/"+name);require(e!=null&&!e.isDirectory()&&e.getSize()>0&&e.getSize()<=ceiling,"public payload size");
        return publicZip.getInputStream(e);
    }
    private byte[] asset(String path,int ceiling)throws IOException{
        ByteArrayOutputStream out=new ByteArrayOutputStream();try(InputStream in=payload(path,ceiling)){byte[] b=new byte[32768];for(int n;(n=in.read(b))!=-1;){require(out.size()+n<=ceiling,"asset bounds");out.write(b,0,n);}}return out.toByteArray();
    }
    private static boolean ownerDir(File f)throws Exception{
        StructStat s=Os.lstat(f.getPath());return f.getCanonicalFile().equals(f.getAbsoluteFile())&&OsConstants.S_ISDIR(s.st_mode)&&s.st_uid==android.os.Process.myUid()&&(s.st_mode&07777)==0700;
    }
    private static File mkdir(File root,String path)throws Exception{
        File p=root;
        for(String part:StageTarget404.parts(path)){
            File q=new File(p,part);
            if(!Files.exists(q.toPath(),LinkOption.NOFOLLOW_LINKS)){require(q.mkdir(),"mkdir");Os.chmod(q.getPath(),0700);}
            require(ownerDir(q),"directory identity");p=q;
        }
        return p;
    }
    private static void verifyMode(File f,int mode,long mtime)throws Exception{
        StructStat st=Os.lstat(f.getPath());
        require(f.getCanonicalFile().equals(f.getAbsoluteFile())&&OsConstants.S_ISREG(st.st_mode)&&st.st_uid==android.os.Process.myUid()&&(st.st_mode&07777)==mode&&st.st_mtime==mtime/1000000000L,"exact owner/mode/mtime");
    }
    private File stage(File root,String n,JSONObject p)throws Exception{
        resourceCheck();int slash=n.lastIndexOf('/');require(slash>0,"path");
        File dir=mkdir(root,n.substring(0,slash));File f=StageTarget404.checkedTarget(root,n);require(f.getParentFile().equals(dir),"parent");
        long length=p.getLong("bytes"),mtime=p.getLong("mtime_ns");int mode=p.getInt("mode");String digest=p.getString("sha256");
        require(length>0&&length<=256L*1024*1024&&digest.matches("[0-9a-f]{64}")&&mtime>=0&&mode==StageTarget404.modeFor(n),"file pin");
        MessageDigest md=MessageDigest.getInstance("SHA-256");
        try(InputStream in=payload("payload/blobs/"+digest,length);OutputStream dst=Files.newOutputStream(f.toPath(),StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE)){
            byte[] buf=new byte[65536];long count=0;
            for(int r;(r=in.read(buf))!=-1;){if(cancel.get())throw new IOException("cancelled");count+=r;require(count<=length,"file bound");md.update(buf,0,r);dst.write(buf,0,r);}
            require(count==length&&hex(md.digest()).equals(digest),"file hash");
        }
        Os.chmod(f.getPath(),mode);require(f.setLastModified(mtime/1000000L),"file timestamp");verifyMode(f,mode,mtime);return f;
    }
    private JSONObject stageAll(File root)throws Exception{
        byte[] m=asset("payload/manifest.json",1024*1024);require(m.length==Pins404.MANIFEST_BYTES&&hash(m).equals(Pins404.MANIFEST_SHA),"manifest hash");
        byte[] cfg=asset("payload/headless-profile.json",65536);require(cfg.length==Pins404.PROFILE_BYTES&&hash(cfg).equals(Pins404.PROFILE_SHA),"profile hash");
        JSONObject profile=new JSONObject(new String(cfg,"UTF-8"));require(profile.getString("WINEDLLOVERRIDES").equals(BASE_OVERRIDES),"profile");
        JSONObject manifest=new JSONObject(new String(m,"UTF-8"));JSONObject files=manifest.getJSONObject("files"),links=manifest.getJSONObject("links");JSONArray dirs=manifest.getJSONArray("dirs");
        require(files.length()==264&&manifest.getLong("total_bytes")==352262838&&dirs.length()<=1024&&links.length()==1&&links.getString("prefix/dosdevices/c:").equals("../drive_c"),"manifest scope");
        for(int i=0;i<dirs.length();i++)mkdir(root,dirs.getString(i));
        ArrayList<String> names=new ArrayList<>();files.keys().forEachRemaining(names::add);Collections.sort(names);
        long total=0;int count=0,exec=0;
        for(String n:names){JSONObject pin=files.getJSONObject(n);stage(root,n,pin);total+=pin.getLong("bytes");if(pin.getInt("mode")==0700)exec++;count++;if(count%32==0)add("PF404_STAGED_FILES="+count+"/264");}
        require(total==352262838&&count==264&&exec==4,"total");
        File dd=new File(root,"prefix/dosdevices").getCanonicalFile();require(ownerDir(dd),"drive parent");
        File c=new File(dd,"c:");require(!Files.exists(c.toPath(),LinkOption.NOFOLLOW_LINKS),"drive target");
        Os.symlink("../drive_c",c.getPath());StructStat sl=Os.lstat(c.getPath());
        require(OsConstants.S_ISLNK(sl.st_mode)&&sl.st_uid==android.os.Process.myUid()&&Os.readlink(c.getPath()).equals("../drive_c")&&c.getCanonicalFile().equals(new File(root,"prefix/drive_c").getAbsoluteFile()),"C drive");
        require(!Files.exists(new File(dd,"z:").toPath(),LinkOption.NOFOLLOW_LINKS),"Z drive");
        add("PF404_EXACT_264_FILES_4_EXEC_PRIVATE_C_ONLY_OK");
        return files;
    }
    private void derivePrivateMenu(File root,JSONObject files)throws Exception{
        resourceCheck();String n="prefix/system.reg";JSONObject p=files.getJSONObject(n);
        require(p.getLong("bytes")==HeadlessMenu405.SOURCE_BYTES&&p.getString("sha256").equals(HeadlessMenu405.SOURCE_SHA)&&p.getInt("mode")==0600,"synthetic menu pin");
        File f=new File(root,n);long mtime=p.getLong("mtime_ns");verifyMode(f,0600,mtime);
        require(f.length()==HeadlessMenu405.SOURCE_BYTES,"synthetic menu size");
        byte[] out=HeadlessMenu405.derive(Files.readAllBytes(f.toPath()));
        resourceCheck();Files.write(f.toPath(),out,StandardOpenOption.WRITE,StandardOpenOption.TRUNCATE_EXISTING);
        require(f.setLastModified(mtime/1000000L),"synthetic menu timestamp");verifyMode(f,0600,mtime);
        require(f.length()==HeadlessMenu405.DERIVED_BYTES&&sha(f).equals(HeadlessMenu405.DERIVED_SHA),"synthetic menu derived");
        add("PF405_PRIVATE_SYNTHETIC_ONLY_ONE_RUNSERVICES_VALUE_REMOVED");
    }
    private static boolean remove(File f)throws IOException{
        if(Files.isSymbolicLink(f.toPath()))return f.delete();
        if(!f.exists())return true;boolean ok=true;
        if(f.isDirectory()){File[] kids=f.listFiles();if(kids==null)return false;for(File k:kids)ok=remove(k)&&ok;}
        return f.delete()&&ok;
    }
    private String guestList(JSONObject files)throws Exception{
        TreeSet<String> names=new TreeSet<>();Iterator<String> it=files.keys();while(it.hasNext()){String n=it.next();if(n.startsWith("guest-libs/")){String leaf=n.substring(11);require(leaf.matches("lib[A-Za-z0-9_.+-]+\\.so(?:\\.[0-9]+)*"),"guest provider name");names.add(leaf);}}
        require(names.size()>=2&&names.size()<24,"provider count");return String.join(":",names);
    }
    private void readable(FileDescriptor fd,long deadline)throws Exception{
        while(true){long left=deadline-SystemClock.elapsedRealtime();require(left>0,"status deadline");
            StructPollfd x=new StructPollfd();x.fd=fd;x.events=(short)(OsConstants.POLLIN|OsConstants.POLLHUP);
            int n=Os.poll(new StructPollfd[]{x},(int)Math.min(left,500));
            if(n==0)continue;
            require((x.revents&(OsConstants.POLLERR|OsConstants.POLLNVAL))==0,"status socket");
            if((x.revents&(OsConstants.POLLIN|OsConstants.POLLHUP))!=0)return;
        }
    }
    private GuardianStatus408 receiveStatus(LocalServerSocket listener,AtomicReference<LocalSocket> peerRef,AtomicReference<GuardianHello410> firstHello,java.util.concurrent.CountDownLatch helloReady,java.lang.Process child,long began)throws Exception{
        readable(listener.getFileDescriptor(),began+10000);
        LocalSocket accepted=listener.accept();peerRef.set(accepted);
        try{
            Credentials c=accepted.getPeerCredentials();
            require(c.getUid()==android.os.Process.myUid()&&c.getPid()>1,"status peer UID");
            long remaining=began+8000-SystemClock.elapsedRealtime();
            require(remaining>0&&helloReady.await(remaining,TimeUnit.MILLISECONDS),"hello deadline");
            GuardianHello410 h=firstHello.get();require(h!=null&&!cancel.get()&&!checkpointFailed.get(),"hello missing");
            byte[] ack=h.acknowledge(c.getPid(),c.getUid(),child.isAlive());
            // The nonce is consumed privately and never emitted in UI or checkpoints.
            add("PF410_AUTHENTIC_EXCLUSIVE_CHILD_HELLO_OK");
            require(!checkpointFailed.get()&&!cancel.get()&&child.isAlive(),"hello checkpoint before ACK");
            accepted.getOutputStream().write(ack);accepted.getOutputStream().flush();accepted.shutdownOutput();
            int guardianPid=h.pid;
            accepted.setSoTimeout(3000);
            byte[] packet=new byte[GuardianStatus408.SIZE+1];int used=0;InputStream in=accepted.getInputStream();
            while(true){
                require(used<packet.length,"status extra bytes");
                readable(accepted.getFileDescriptor(),began+238000);
                int n=in.read(packet,used,packet.length-used);
                if(n<0)break;if(n>0)used+=n;
            }
            require(used==GuardianStatus408.SIZE,"status length");
            return GuardianStatus408.parse(Arrays.copyOf(packet,used),guardianPid,android.os.Process.myPid(),android.os.Process.myUid());
        }finally{peerRef.compareAndSet(accepted,null);try{accepted.close();}catch(IOException ignored){}}
    }
    private boolean session(File root,File box,File guardian,File home,File tmp,JSONObject files,String mode,String expected)throws Exception{
        resourceCheck();byte[] nonce=new byte[16];new SecureRandom().nextBytes(nonce);String channel="pf408-"+hex(nonce);
        LocalServerSocket listener=new LocalServerSocket(channel);
        java.lang.Process p=null;Thread reader=null,statusReader=null;int exit=-1;boolean done=false;
        BoundedDrain408 drain=new BoundedDrain408();AtomicBoolean readFail=new AtomicBoolean(),statusFail=new AtomicBoolean();
        AtomicReference<GuardianStatus408> status=new AtomicReference<>();AtomicReference<LocalSocket> peer=new AtomicReference<>();
        long began=SystemClock.elapsedRealtime();auxStage(mode);
        try{
            ProcessBuilder pb=new ProcessBuilder(guardian.getPath(),box.getPath(),root.getPath(),mode,channel,Integer.toString(android.os.Process.myPid()));
            pb.directory(root);pb.redirectErrorStream(true);Map<String,String> env=pb.environment();env.clear();
            env.put("PATH",new File(root,"wine-wow64/bin").getPath());env.put("HOME",home.getPath());env.put("TMPDIR",tmp.getPath());env.put("USER","pf401");env.put("LOGNAME","pf401");env.put("LC_ALL","C");
            env.put("WINEPREFIX",new File(root,"prefix").getPath());env.put("WINEARCH","win64");env.put("WINEDLLOVERRIDES",OVERRIDES);
            env.put("BOX64_LD_LIBRARY_PATH",new File(root,"guest-libs").getPath()+":"+new File(root,"wine-wow64/lib/wine/x86_64-unix").getPath());
            env.put("BOX64_EMULATED_LIBS",guestList(files));env.put("BOX64_LOG","1");
            require(!checkpointFailed.get(),"checkpoint before child");add("PF410_BEFORE_CHILD_SPAWN "+mode);require(!checkpointFailed.get(),"checkpoint before child");safeCleanup=false;p=pb.start();active.set(p);final java.lang.Process child=p;
            final AtomicReference<GuardianHello410> firstHello=new AtomicReference<>();
            final java.util.concurrent.CountDownLatch helloReady=new java.util.concurrent.CountDownLatch(1);
            statusReader=new Thread(()->{try{status.set(receiveStatus(listener,peer,firstHello,helloReady,child,began));}catch(Exception e){statusFail.set(true);recordMarker("PF410_STATUS_CHANNEL_FAILED");}finally{try{listener.close();}catch(IOException ignored){}}},"pf410-authenticated-status");
            reader=new Thread(()->{try(InputStream in=child.getInputStream()){
                try{firstHello.set(GuardianHello410.read(in,channel,android.os.Process.myPid(),android.os.Process.myUid()));}
                finally{helloReady.countDown();}
                drain.pump(in,child::destroy,this::recordMarker);
            }catch(Exception e){readFail.set(true);statusFail.set(true);recordMarker("PF410_FIRST_HELLO_OR_PIPE_FAILED");child.destroy();}},"pf410-stdout-stderr");
            statusReader.start();reader.start();
            while(!(done=child.waitFor(250,TimeUnit.MILLISECONDS))){
                if(cancel.get()||drain.overflow||statusFail.get()||SystemClock.elapsedRealtime()-began>220000||firstHello.get()==null&&SystemClock.elapsedRealtime()-began>10000){child.destroy();break;}
                try{resourceCheck();}catch(IOException guard){cancel.set(true);child.destroy();break;}
            }
            if(!done)done=child.waitFor(12,TimeUnit.SECONDS);
            if(!done){child.destroyForcibly();done=child.waitFor(3,TimeUnit.SECONDS);}
            if(done)exit=child.exitValue();
        }finally{
            if(p!=null){
                if(p.isAlive()){p.destroy();if(!p.waitFor(12,TimeUnit.SECONDS)){p.destroyForcibly();p.waitFor(3,TimeUnit.SECONDS);}}
                active.compareAndSet(p,null);
                if(reader!=null){reader.join(3000);if(reader.isAlive()){p.getInputStream().close();reader.join(1000);}}
                if(statusReader!=null)statusReader.join(3000);
            }
            try{listener.close();}catch(IOException ignored){}
            LocalSocket x=peer.getAndSet(null);if(x!=null)try{x.close();}catch(IOException ignored){}
            if(statusReader!=null&&statusReader.isAlive())statusReader.join(1000);
        }
        require(p!=null&&reader!=null&&statusReader!=null&&!p.isAlive()&&!reader.isAlive()&&!statusReader.isAlive(),"bounded process/status termination");
        GuardianStatus408 g=status.get();
        safeCleanup=g!=null&&!statusFail.get()&&done&&g.safeToRemove(exit);
        add("PF408_AUTHENTIC_GUARDIAN_STATUS "+mode+" valid="+(g!=null&&!statusFail.get())+" exit="+exit+" cleanup_safe="+safeCleanup);
        if(g!=null)add("PF408_KERNEL_STATUS result="+g.result+" clean_flags="+g.cleanFlags+" socket_absent="+g.socketAbsent+" client_raw="+g.client+" server_raw="+g.server+" drain_raw="+g.drain+" adopted="+g.adopted+" cleanup="+g.cleanup+" flags="+g.flags);
        add("PF408_OUTPUT "+mode+" bytes="+drain.total+" retained_head="+drain.retainedHead()+" overflow="+drain.overflow+" eof="+drain.eof+" read_error="+readFail.get());
        for(String q:drain.diagnosticLines()){
            String z=q.replace(root.getPath(),"<workspace>").replace(box.getParent(),"<native>");
            add(z.length()>512?z.substring(0,512):z);
        }
        String raw=drain.text().replace("\u001b","");Map<String,Integer> count=new HashMap<>();ArrayList<String> details=new ArrayList<>();
        for(String ln:raw.split("\\r?\\n")){
            String q=ln.trim();count.put(q,count.getOrDefault(q,0)+1);
            if(q.startsWith("PF404_")||q.startsWith("PF405_")||q.startsWith("PF406_")||q.startsWith("PF399_GLIBC_CTYPE_")||q.startsWith("PF403_CTYPE_UPPER_")||q.equals(expected)||q.contains("Dynarec")||q.contains("Using emulated")||q.contains("err:")||q.contains("Error:")||q.contains("denied")||q.contains("failed")||q.contains("Signal")||q.contains("SIG")){
                q=q.replace(root.getPath(),"<workspace>").replace(box.getParent(),"<native>");if(q.length()>500)q=q.substring(0,500);
                if(!details.contains(q))details.add(q);
            }
        }
        boolean pass=done&&safeCleanup&&g!=null&&g.normal(exit)&&!cancel.get()&&!drain.overflow&&drain.eof&&!readFail.get()&&count.getOrDefault(expected,0)==1;
        for(String marker:new String[]{"PF404_LIFECYCLE_PREFLIGHT_OK","PF404_PRIVATE_PREFIX_SOCKET_OWNER_MODE_OK","PF404_CLIENT_NORMAL_EXIT=0","PF404_SERVER_NORMAL_EXIT=0","PF404_DRAIN_NORMAL_EXIT=0","PF404_SERVER_SOCKET_ABSENT_DESCENDANTS_ZERO","PF404_CLEANUP_DESCENDANTS_ZERO=1","PF404_FINAL_SOCKET_ABSENT=1","PF404_FIXED_SESSION_NORMAL_COMPLETE"})pass&=count.getOrDefault(marker,0)==1;
        pass&=count.getOrDefault("PF405_PRIVATE_SESSION_ANCHOR_READY",0)==1&&count.getOrDefault("PF405_ANCHOR_REAPED",0)==1&&count.getOrDefault("PF405_INHERITED_SCOPE_ACTIVE",0)==3;
        int cStart=count.getOrDefault("PF406_LOCALE stage=startup_c_verified global=C thread_global=1 mb_cur_max=1 explicit_c_env=1",0);
        int cEmpty=count.getOrDefault("PF406_LOCALE stage=guest_empty_c result=C thread_global=1 mb_cur_max=1",0);
        int cRejected=count.getOrDefault("PF399_GLIBC_CTYPE_LOCALE_UNSUPPORTED_FAIL_CLOSED",0)+count.getOrDefault("PF403_CTYPE_UPPER_UNSUPPORTED_LOCALE_FAIL_CLOSED",0);
        for(String q:count.keySet())if(q.startsWith("PF406_LOCALE stage=startup_rejected")||q.startsWith("PF406_LOCALE stage=ctype_b_or_lower_rejected")||q.startsWith("PF406_LOCALE stage=ctype_upper_rejected"))cRejected+=count.get(q);
        pass&=cStart>=3&&cRejected==0;
        add("PF407_LOCALE_PROOF "+mode+" startup_c="+cStart+" empty_name_c="+cEmpty+" refusal_markers="+cRejected+" bounded_log_complete="+(!drain.overflow&&drain.eof));
        add("PF404_"+mode.toUpperCase(Locale.ROOT)+"_RESULT="+(pass?"PASS":"FAIL")+" exit="+exit+" expected_lines="+count.getOrDefault(expected,0)+" elapsed_ms="+(SystemClock.elapsedRealtime()-began)+" descendants_safe="+safeCleanup+" output_overflow="+drain.overflow);
        int limit=Math.min(details.size(),22);for(int k=0;k<limit;k++)add(details.get(k));
        if(details.size()>limit){add("PF404_ADDITIONAL_DIAGNOSTIC_LINES="+(details.size()-limit));for(int k=Math.max(limit,details.size()-12);k<details.size();k++)add(details.get(k));}
        return pass;
    }
    private void auxStage(String n){add("PF404_SESSION_BEGIN="+n);}
    private void run(){
        File root=null;PublicSource source=null;boolean pe=false,cmd=false,clean=false,verified=false,newCheckpointStarted=false;
        try{
            checkpointFailed.set(false);synchronized(this){archiveInterrupted();checkpoint=new Checkpoint409(System.currentTimeMillis(),android.os.Process.myPid(),false,Collections.emptyList());saveCheckpoint();newCheckpointStarted=true;sessionCheckpointReady=true;} 
            add("PF410_ANDROID_OFFLINE_HEADLESS_DIAGNOSTIC_ONLY_NO_SECURITY_BYPASS");verifyIdentity();
            File box=exactNative("libbox64.so",Pins404.BOX_BYTES,Pins404.BOX_SHA),guardian=exactNative("libpf410-guardian.so",Pins404.GUARD_BYTES,Pins404.GUARD_SHA);
            add("PF404_EXACT_SIGNER_NATIVE_SHA_OK");resourceCheck();require(getCacheDir().getUsableSpace()>=512L*1024*1024,"space");
            add("PF408_VERIFY_INSTALLED_PF407_PUBLIC_APK");source=verifyPublicSource(null,true);add("PF408_EXACT_PF407_PUBLIC_APK_CERT_VERSION_SHA_NO_SPLITS_OK");
            root=Files.createTempDirectory(getCacheDir().getCanonicalFile().toPath(),"pf408-headless-").toFile().getCanonicalFile();Os.chmod(root.getPath(),0700);
            File home=mkdir(root,"home"),tmp=mkdir(root,"tmp");
            JSONObject files;try(ZipFile z=new ZipFile(source.file)){publicZip=z;int count=0;HashSet<String> seen=new HashSet<>();Enumeration<? extends ZipEntry> it=z.entries();while(it.hasMoreElements()){ZipEntry e=it.nextElement();if(!e.isDirectory()){require(seen.add(e.getName()),"duplicate APK entry");count++;}}require(count==240,"public APK entry count");files=stageAll(root);}finally{publicZip=null;}
            verifyPublicSource(source,false);derivePrivateMenu(root,files);require(getCacheDir().getUsableSpace()>=64L*1024*1024,"scratch space");
            pe=session(root,box,guardian,home,tmp,files,"pe64","PLAYFORGE_PE_64_OK");
            if(pe&&!cancel.get()&&safeCleanup)cmd=session(root,box,guardian,home,tmp,files,"cmd","PF403_WINDOWS_CMD_OK");
            else add("PF404_CMD_NOT_ATTEMPTED_PE_GATE");
            if(safeCleanup){
                Iterator<String> it=files.keys();int checked=0;while(it.hasNext()){String n=it.next();if(n.startsWith("prefix/")&&!n.equals("prefix/drive_c/pf401.exe"))continue;
                    JSONObject pin=files.getJSONObject(n);File f=new File(root,n);require(sha(f).equals(pin.getString("sha256")),"runtime changed");verifyMode(f,pin.getInt("mode"),pin.getLong("mtime_ns"));checked++;
                }
                require(sha(box).equals(Pins404.BOX_SHA)&&sha(guardian).equals(Pins404.GUARD_SHA),"native changed");
                require(!Files.exists(new File(root,"prefix/dosdevices/z:").toPath(),LinkOption.NOFOLLOW_LINKS),"Z drive");
                add("PF404_RUNTIME_AND_FIXTURE_UNCHANGED="+checked);
                verifyPublicSource(source,true);add("PF408_PF407_PUBLIC_APK_UNCHANGED");verified=true;
            }
        }catch(Exception e){String reason=e.getMessage();if(reason==null||reason.contains("/")||reason.length()>100)reason="see stage";add("PF404_DIAGNOSTIC_STOP="+e.getClass().getSimpleName()+": "+reason);}
        finally{
            java.lang.Process p=active.getAndSet(null);if(p!=null){p.destroy();try{if(!p.waitFor(12,TimeUnit.SECONDS))p.destroyForcibly();}catch(InterruptedException ignored){}safeCleanup=false;}
            if(safeCleanup){try{clean=root==null||remove(root);}catch(Exception ignored){}}
            add("PF408_TEMP_CLEANUP="+clean);
            add("PF408_ANDROID_DIAGNOSTIC_RESULT="+(pe&&cmd&&clean&&verified&&!cancel.get()?"PASS":"FAIL")+" NO_GAME_GRAPHICS_FPS_OR_NETWORK_CERTIFICATION");
            if(newCheckpointStarted&&clean&&safeCleanup&&!checkpointFailed.get()&&checkpoint!=null)try{synchronized(this){checkpoint=checkpoint.finish();saveCheckpoint();}}catch(Exception e){checkpointFailed.set(true);displayOnly("PF409_CHECKPOINT_FINAL_WRITE_FAILED");}
            sessionCheckpointReady=false;busy.set(false);PROCESS_SESSION.set(false);allowStart=newCheckpointStarted&&clean&&safeCleanup&&!checkpointFailed.get();runOnUiThread(()->{start.setEnabled(allowStart);stop.setEnabled(false);});
        }
    }
}
