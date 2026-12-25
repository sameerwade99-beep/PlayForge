package com.playforge.diagnostics.wine404;
import android.app.Activity;
import android.app.ActivityManager;
import android.content.*;
import android.content.pm.*;
import android.os.*;
import android.system.*;
import android.widget.*;
import org.json.*;
import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.*;

public final class ProbeActivity extends Activity {
    private static final String CERT="6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477";
    private static final String BASE_OVERRIDES="mscoree,mshtml=;dnsapi=;winex11.drv=";
    private static final String OVERRIDES=BASE_OVERRIDES+";winemenubuilder.exe=";
    private static final int LOG_LIMIT=512*1024;
    private final AtomicBoolean busy=new AtomicBoolean(),cancel=new AtomicBoolean();
    private final AtomicReference<java.lang.Process> active=new AtomicReference<>();
    private final StringBuilder report=new StringBuilder();
    private TextView output;private Button start,stop;private boolean safeCleanup=true;
    private synchronized String snapshot(){return report.toString();}
    private synchronized void add(String value){report.append(value).append('\n');String s=report.toString();runOnUiThread(()->output.setText(s));}
    @Override public void onCreate(Bundle state){
        super.onCreate(state);LinearLayout panel=new LinearLayout(this);panel.setOrientation(LinearLayout.VERTICAL);panel.setPadding(20,20,20,20);
        TextView title=new TextView(this);title.setText("PlayForge | Offline Windows PE64 diagnostic 407\nExperimental console-only test. No game, graphics, account or network.");title.setTextSize(19);panel.addView(title);
        start=new Button(this);start.setText("Run PE64 and CMD test");panel.addView(start);
        stop=new Button(this);stop.setText("Stop");stop.setEnabled(false);panel.addView(stop);
        Button copy=new Button(this);copy.setText("Copy report");panel.addView(copy);
        output=new TextView(this);output.setTextIsSelectable(true);output.setTextSize(13);
        ScrollView scroll=new ScrollView(this);scroll.addView(output);panel.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));setContentView(panel);
        start.setOnClickListener(v->{if(!busy.compareAndSet(false,true))return;cancel.set(false);safeCleanup=true;synchronized(this){report.setLength(0);}start.setEnabled(false);stop.setEnabled(true);new Thread(this::run,"wine407-session").start();});
        stop.setOnClickListener(v->requestStop());
        copy.setOnClickListener(v->((ClipboardManager)getSystemService(Context.CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("Wine407",snapshot())));
    }
    private void requestStop(){cancel.set(true);java.lang.Process p=active.get();if(p!=null)p.destroy();}
    @Override protected void onStop(){requestStop();super.onStop();}
    private static void require(boolean yes,String reason)throws IOException{if(!yes)throw new IOException(reason);}
    private void resourceCheck()throws IOException{
        if(cancel.get())throw new IOException("cancelled");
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
        require(getPackageName().equals("com.playforge.diagnostics.wine404")&&info.getLongVersionCode()==407&&info.signingInfo!=null,"package");
        android.content.pm.Signature[] s=info.signingInfo.getApkContentsSigners();require(s.length==1&&CERT.equals(hash(s[0].toByteArray())),"signer");
    }
    private File exactNative(String n,long bytes,String h)throws Exception{
        File f=new File(getApplicationInfo().nativeLibraryDir,n);
        require(f.isFile()&&f.getCanonicalFile().equals(f.getAbsoluteFile())&&f.canExecute()&&f.length()==bytes&&sha(f).equals(h),"native identity");return f;
    }
    private byte[] asset(String path,int ceiling)throws IOException{
        ByteArrayOutputStream out=new ByteArrayOutputStream();try(InputStream in=getAssets().open(path)){byte[] b=new byte[32768];for(int n;(n=in.read(b))!=-1;){require(out.size()+n<=ceiling,"asset bounds");out.write(b,0,n);}}return out.toByteArray();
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
        try(InputStream in=getAssets().open("payload/blobs/"+digest);OutputStream dst=Files.newOutputStream(f.toPath(),StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE)){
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
    private boolean session(File root,File box,File guardian,File home,File tmp,JSONObject files,String mode,String expected)throws Exception{
        resourceCheck();
        ProcessBuilder pb=new ProcessBuilder(guardian.getPath(),box.getPath(),root.getPath(),mode);pb.directory(root);pb.redirectErrorStream(true);
        Map<String,String> env=pb.environment();env.clear();
        env.put("PATH",new File(root,"wine-wow64/bin").getPath());env.put("HOME",home.getPath());env.put("TMPDIR",tmp.getPath());env.put("USER","pf401");env.put("LOGNAME","pf401");env.put("LC_ALL","C");
        env.put("WINEPREFIX",new File(root,"prefix").getPath());env.put("WINEARCH","win64");env.put("WINEDLLOVERRIDES",OVERRIDES);
        env.put("BOX64_LD_LIBRARY_PATH",new File(root,"guest-libs").getPath()+":"+new File(root,"wine-wow64/lib/wine/x86_64-unix").getPath());
        env.put("BOX64_EMULATED_LIBS",guestList(files));env.put("BOX64_LOG","1");
        long began=SystemClock.elapsedRealtime();auxStage(mode);
        java.lang.Process p=pb.start();active.set(p);safeCleanup=false;
        ByteArrayOutputStream data=new ByteArrayOutputStream();AtomicBoolean overflow=new AtomicBoolean(),readFail=new AtomicBoolean();
        Thread reader=new Thread(()->{try(InputStream in=p.getInputStream()){byte[] b=new byte[8192];for(int n;(n=in.read(b))!=-1;){if(data.size()+n>LOG_LIMIT){overflow.set(true);p.destroy();break;}data.write(b,0,n);}}catch(IOException e){readFail.set(true);}},"wine407-output");reader.start();
        boolean done=false;int exit=-1;
        try{
            while(!(done=p.waitFor(250,TimeUnit.MILLISECONDS))){
                if(cancel.get()||overflow.get()||SystemClock.elapsedRealtime()-began>220000){p.destroy();break;}
                try{resourceCheck();}catch(IOException guard){cancel.set(true);p.destroy();break;}
            }
            if(!done)done=p.waitFor(12,TimeUnit.SECONDS);
            if(!done){p.destroyForcibly();done=p.waitFor(3,TimeUnit.SECONDS);}
            if(done)exit=p.exitValue();
        }finally{
            if(p.isAlive()){p.destroy();if(!p.waitFor(12,TimeUnit.SECONDS)){p.destroyForcibly();p.waitFor(3,TimeUnit.SECONDS);}}
            active.compareAndSet(p,null);reader.join(3000);if(reader.isAlive()){p.getInputStream().close();reader.join(1000);}
        }
        require(!p.isAlive()&&!reader.isAlive(),"process still active");
        String raw=data.toString("UTF-8").replace("\u001b","");Map<String,Integer> count=new HashMap<>();ArrayList<String> details=new ArrayList<>();
        for(String line:raw.split("\\r?\\n")){
            String q=line.trim();count.put(q,count.getOrDefault(q,0)+1);
            if(q.startsWith("PF404_")||q.startsWith("PF405_")||q.startsWith("PF406_")||q.startsWith("PF399_GLIBC_CTYPE_")||q.startsWith("PF403_CTYPE_UPPER_")||q.equals(expected)||q.contains("Dynarec")||q.contains("Using emulated")||q.contains("err:")||q.contains("Error:")||q.contains("denied")||q.contains("failed")||q.contains("Signal")||q.contains("SIG")){
                q=q.replace(root.getPath(),"<workspace>").replace(box.getParent(),"<native>");if(q.length()>500)q=q.substring(0,500);
                if(!details.contains(q))details.add(q);
            }
        }
        safeCleanup=count.getOrDefault("PF404_CLEANUP_DESCENDANTS_ZERO=1",0)==1||
          count.getOrDefault("PF404_LIFECYCLE_PREFLIGHT_REJECTED",0)==1||count.getOrDefault("PF404_FIXED_INPUT_REJECTED",0)==1||count.getOrDefault("PF404_FIXED_LAYOUT_REJECTED",0)==1||count.getOrDefault("PF404_FIXED_ENV_REJECTED",0)==1||count.getOrDefault("PF404_PREFIX_REJECTED",0)==1||count.getOrDefault("PF404_PREEXISTING_SOCKET_REJECTED",0)==1;
        boolean pass=done&&exit==0&&!cancel.get()&&!overflow.get()&&!readFail.get()&&count.getOrDefault(expected,0)==1;
        for(String marker:new String[]{"PF404_LIFECYCLE_PREFLIGHT_OK","PF404_PRIVATE_PREFIX_SOCKET_OWNER_MODE_OK","PF404_CLIENT_NORMAL_EXIT=0","PF404_SERVER_NORMAL_EXIT=0","PF404_DRAIN_NORMAL_EXIT=0","PF404_SERVER_SOCKET_ABSENT_DESCENDANTS_ZERO","PF404_CLEANUP_DESCENDANTS_ZERO=1","PF404_FINAL_SOCKET_ABSENT=1","PF404_FIXED_SESSION_NORMAL_COMPLETE"})pass&=count.getOrDefault(marker,0)==1;
        pass&=count.getOrDefault("PF405_PRIVATE_SESSION_ANCHOR_READY",0)==1&&count.getOrDefault("PF405_ANCHOR_REAPED",0)==1&&count.getOrDefault("PF405_INHERITED_SCOPE_ACTIVE",0)==3;
        int cStart=count.getOrDefault("PF406_LOCALE stage=startup_c_verified global=C thread_global=1 mb_cur_max=1 explicit_c_env=1",0);
        int cEmpty=count.getOrDefault("PF406_LOCALE stage=guest_empty_c result=C thread_global=1 mb_cur_max=1",0);
        int cRejected=count.getOrDefault("PF399_GLIBC_CTYPE_LOCALE_UNSUPPORTED_FAIL_CLOSED",0)+count.getOrDefault("PF403_CTYPE_UPPER_UNSUPPORTED_LOCALE_FAIL_CLOSED",0);
        for(String q:count.keySet())if(q.startsWith("PF406_LOCALE stage=startup_rejected")||q.startsWith("PF406_LOCALE stage=ctype_b_or_lower_rejected")||q.startsWith("PF406_LOCALE stage=ctype_upper_rejected"))cRejected+=count.get(q);
        pass&=cStart>=3&&cRejected==0;
        add("PF407_LOCALE_PROOF "+mode+" startup_c="+cStart+" empty_name_c="+cEmpty+" refusal_markers="+cRejected);
        add("PF404_"+mode.toUpperCase(Locale.ROOT)+"_RESULT="+(pass?"PASS":"FAIL")+" exit="+exit+" expected_lines="+count.getOrDefault(expected,0)+" elapsed_ms="+(SystemClock.elapsedRealtime()-began)+" descendants_safe="+safeCleanup+" output_overflow="+overflow.get());
        // Preserve exact locale and real process-status evidence before truncating other output.
        for(String q:details)if(q.startsWith("PF406_LOCALE")||q.startsWith("PF399_GLIBC_CTYPE_")||q.startsWith("PF403_CTYPE_UPPER_"))add(q);
        int limit=Math.min(details.size(),22);
        for(int i=0;i<limit;i++)add(details.get(i));
        if(details.size()>limit){add("PF404_ADDITIONAL_DIAGNOSTIC_LINES="+(details.size()-limit));for(int i=Math.max(limit,details.size()-12);i<details.size();i++)add(details.get(i));}
        return pass;
    }
    private void auxStage(String n){add("PF404_SESSION_BEGIN="+n);}
    private void run(){
        File root=null;boolean pe=false,cmd=false,clean=false,verified=false;
        try{
            add("PF407_ANDROID_OFFLINE_HEADLESS_WINE11_DEVICE_VERIFIED_C_LOCALE_NO_GUI_MENU_INTEGRATION");verifyIdentity();
            File box=exactNative("libbox64.so",Pins404.BOX_BYTES,Pins404.BOX_SHA),guardian=exactNative("libpf404-guardian.so",Pins404.GUARD_BYTES,Pins404.GUARD_SHA);
            add("PF404_EXACT_SIGNER_NATIVE_SHA_OK");resourceCheck();require(getCacheDir().getUsableSpace()>=512L*1024*1024,"space");
            root=Files.createTempDirectory(getCacheDir().getCanonicalFile().toPath(),"pf407-headless-").toFile().getCanonicalFile();Os.chmod(root.getPath(),0700);
            File home=mkdir(root,"home"),tmp=mkdir(root,"tmp");
            JSONObject files=stageAll(root);derivePrivateMenu(root,files);require(getCacheDir().getUsableSpace()>=64L*1024*1024,"scratch space");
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
                verified=true;
            }
        }catch(Exception e){String reason=e.getMessage();if(reason==null||reason.contains("/")||reason.length()>100)reason="see stage";add("PF404_DIAGNOSTIC_STOP="+e.getClass().getSimpleName()+": "+reason);}
        finally{
            java.lang.Process p=active.getAndSet(null);if(p!=null){p.destroy();try{if(!p.waitFor(12,TimeUnit.SECONDS))p.destroyForcibly();}catch(InterruptedException ignored){}safeCleanup=false;}
            if(safeCleanup){try{clean=root==null||remove(root);}catch(Exception ignored){}}
            add("PF404_TEMP_CLEANUP="+clean);
            add("PF404_ANDROID_OFFLINE_HEADLESS_RESULT="+(pe&&cmd&&clean&&verified&&!cancel.get()?"PASS":"FAIL")+" NO_GAME_GRAPHICS_FPS_OR_NETWORK_CERTIFICATION");
            busy.set(false);runOnUiThread(()->{start.setEnabled(safeCleanup);stop.setEnabled(false);});
        }
    }
}
