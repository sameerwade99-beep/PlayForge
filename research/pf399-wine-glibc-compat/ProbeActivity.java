package com.playforge.diagnostics.wine399;

import android.app.Activity;
import android.os.Bundle;
import android.os.SystemClock;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.system.Os;
import android.widget.*;
import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;
import java.util.concurrent.TimeUnit;

public final class ProbeActivity extends Activity {
    private static final String CERT="6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477";
    private static final int LOG_LIMIT=131072;
    private final AtomicBoolean busy=new AtomicBoolean(),cancel=new AtomicBoolean();
    private final AtomicReference<java.lang.Process> active=new AtomicReference<>();
    private final StringBuilder report=new StringBuilder();
    private TextView output;private Button start,stop;
    private synchronized String snapshot(){return report.toString();}
    private synchronized void add(String value){
        report.append(value).append('\n');
        String shown=report.toString();runOnUiThread(()->output.setText(shown));
    }
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        LinearLayout panel=new LinearLayout(this);panel.setOrientation(LinearLayout.VERTICAL);
        panel.setPadding(20,20,20,20);
        TextView title=new TextView(this);title.setText("PlayForge | Wine 11 version diagnostic 399\nVersion only. No game, no login, no storage access.");title.setTextSize(19);panel.addView(title);
        start=new Button(this);start.setText("Run Wine version test");panel.addView(start);
        stop=new Button(this);stop.setText("Stop");stop.setEnabled(false);panel.addView(stop);
        Button copy=new Button(this);copy.setText("Copy report");panel.addView(copy);
        output=new TextView(this);output.setTextIsSelectable(true);output.setTextSize(13);
        ScrollView scroll=new ScrollView(this);scroll.addView(output);panel.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));setContentView(panel);
        start.setOnClickListener(v->{if(!busy.compareAndSet(false,true))return;cancel.set(false);synchronized(this){report.setLength(0);}start.setEnabled(false);stop.setEnabled(true);new Thread(this::run,"wine399-test").start();});
        stop.setOnClickListener(v->requestStop());
        copy.setOnClickListener(v->((ClipboardManager)getSystemService(Context.CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("Wine399",snapshot())));
    }
    private void requestStop(){cancel.set(true);java.lang.Process p=active.get();if(p!=null)p.destroyForcibly();}
    @Override protected void onStop(){requestStop();super.onStop();}
    private void checkCancel() throws IOException {if(cancel.get())throw new IOException("cancelled");}
    private static String hex(byte[] a){StringBuilder b=new StringBuilder();for(byte v:a)b.append(String.format(Locale.ROOT,"%02x",v&255));return b.toString();}
    private static String sha(File f)throws Exception{MessageDigest d=MessageDigest.getInstance("SHA-256");try(InputStream in=new FileInputStream(f)){byte[] b=new byte[32768];for(int n;(n=in.read(b))!=-1;)d.update(b,0,n);}return hex(d.digest());}
    private static void require(boolean yes,String reason)throws IOException{if(!yes)throw new IOException(reason);}
    private void verifyIdentity()throws Exception{
        PackageInfo info=getPackageManager().getPackageInfo(getPackageName(),PackageManager.GET_SIGNING_CERTIFICATES);
        require(getPackageName().equals("com.playforge.diagnostics.wine399")&&info.getLongVersionCode()==399&&info.signingInfo!=null,"package or version");
        android.content.pm.Signature[] signers=info.signingInfo.getApkContentsSigners();
        require(signers.length==1&&CERT.equals(hex(MessageDigest.getInstance("SHA-256").digest(signers[0].toByteArray()))),"signer");
    }
    private File exactNative(String name,long bytes,String digest)throws Exception{
        File f=new File(getApplicationInfo().nativeLibraryDir,name);
        require(f.isFile()&&f.getCanonicalFile().equals(f.getAbsoluteFile())&&f.canExecute()&&f.length()==bytes&&sha(f).equals(digest),"native identity");
        return f;
    }
    private static File mkdir(File root,String path)throws Exception{
        File p=root;
        for(String part:path.split("/")){
            require(part.matches("[A-Za-z0-9_.-]+")&&!part.equals(".")&&!part.equals(".."),"directory component");
            File next=new File(p,part);
            if(!next.exists())require(next.mkdir(),"directory create");
            require(next.isDirectory()&&next.getCanonicalFile().equals(next.getAbsoluteFile()),"directory identity");
            Os.chmod(next.getPath(),0700);p=next;
        }return p;
    }
    private File stage(File root,String name,long size,String hash)throws Exception{
        checkCancel();int slash=name.lastIndexOf('/');require(slash>0,"asset path");
        File dir=mkdir(root,name.substring(0,slash));String leaf=name.substring(slash+1);
        require(leaf.matches("[A-Za-z0-9_.-]+")&&!leaf.equals(".")&&!leaf.equals(".."),"asset leaf");
        File f=StageTarget399.checkedTarget(root,name);require(f.getParentFile().equals(dir),"asset canonical parent");
        try(InputStream in=getAssets().open("payload/"+name);OutputStream dst=Files.newOutputStream(f.toPath(),StandardOpenOption.CREATE_NEW,StandardOpenOption.WRITE)){
            byte[] b=new byte[32768];long n=0;for(int r;(r=in.read(b))!=-1;){checkCancel();n+=r;require(n<=size,"asset exceeds pin");dst.write(b,0,r);}require(n==size,"asset size");
        }
        Os.chmod(f.getPath(),0600);require(f.length()==size&&sha(f).equals(hash),"asset SHA");return f;
    }
    private static boolean remove(File f)throws IOException{
        if(!f.exists())return true;
        if(Files.isSymbolicLink(f.toPath()))return f.delete();
        boolean ok=true;if(f.isDirectory()){File[] children=f.listFiles();if(children==null)return false;for(File c:children)ok=remove(c)&&ok;}
        return f.delete()&&ok;
    }
    private boolean runVersion(File root,File box,File supervisor,File home,File tmp,String name,String expected)throws Exception{
        checkCancel();
        ProcessBuilder pb=new ProcessBuilder(supervisor.getPath(),box.getPath(),root.getPath(),name);pb.directory(root);pb.redirectErrorStream(true);
        Map<String,String> env=pb.environment();env.clear();
        env.put("PATH","/system/bin");env.put("HOME",home.getPath());env.put("TMPDIR",tmp.getPath());env.put("USER","pf399");env.put("LOGNAME","pf399");env.put("LC_ALL","C");
        env.put("WINEPREFIX",new File(home,"prefix").getPath());
        env.put("BOX64_LD_LIBRARY_PATH",new File(root,"guest-libs").getPath());
        env.put("BOX64_LOG","1");
        env.put("BOX64_EMULATED_LIBS","libunwind.so.8:liblzma.so.5");
        long started=SystemClock.elapsedRealtime();java.lang.Process process=pb.start();active.set(process);
        ByteArrayOutputStream data=new ByteArrayOutputStream();AtomicBoolean overflow=new AtomicBoolean(),readFail=new AtomicBoolean();
        Thread reader=new Thread(()->{try(InputStream in=process.getInputStream()){byte[] b=new byte[8192];for(int n;(n=in.read(b))!=-1;){if(data.size()+n>LOG_LIMIT){overflow.set(true);process.destroyForcibly();break;}data.write(b,0,n);}}catch(IOException e){readFail.set(true);}},"wine399-output");reader.start();
        boolean done=false;int exit=-1;
        try{
            if(cancel.get())process.destroyForcibly();
            while(!(done=process.waitFor(200,TimeUnit.MILLISECONDS))&&!cancel.get()&&!overflow.get()&&SystemClock.elapsedRealtime()-started<30000){}
            if(!done){process.destroyForcibly();done=process.waitFor(3,TimeUnit.SECONDS);}
            if(done)exit=process.exitValue();
        }finally{
            if(process.isAlive()){process.destroyForcibly();process.waitFor(3,TimeUnit.SECONDS);}
            active.compareAndSet(process,null);reader.join(3000);if(reader.isAlive()){process.getInputStream().close();reader.join(1000);}
        }
        require(!process.isAlive()&&!reader.isAlive(),"bounded process termination");
        String raw=data.toString("UTF-8");int matches=0,wait=0,signal=0;boolean unwind=false,lzma=false;
        for(String line:raw.split("\\r?\\n")){
            String q=line.trim();if(q.equals(expected))matches++;
            if(q.equals("PF399_SUPERVISOR_CHILD_EXIT=0"))wait++;
            if(q.startsWith("PF399_SUPERVISOR_CHILD_SIGNAL="))signal++;
            if(q.contains("Using emulated ")&&q.endsWith("libunwind.so.8"))unwind=true;
            if(q.contains("Using emulated ")&&q.endsWith("liblzma.so.5"))lzma=true;
            // No paths, account info or credentials in public report. Staging is synthetic only.
            q=q.replace(root.getPath(),"<workspace>").replace(box.getParent(),"<native>");
            if(!q.isEmpty())add(q.length()<=1024?q:q.substring(0,1024));
        }
        add("PF399_"+name.toUpperCase(Locale.ROOT)+"_EXIT="+exit+" expected_lines="+matches+" normal_exit_lines="+wait+" signals="+signal+" elapsed_ms="+(SystemClock.elapsedRealtime()-started));
        if(name.equals("wine"))add("PF399_WINE_GUEST_PROVIDERS unwind="+unwind+" lzma="+lzma);
        checkCancel();
        return (!name.equals("wine")||(unwind&&lzma))&&done&&exit==0&&matches==1&&wait==1&&signal==0&&!overflow.get()&&!readFail.get();
    }
    private void run(){
        File root=null;boolean passed=false,clean=false;try{
            add("PF399_ANDROID_WINE11_VERSION_ONLY");
            verifyIdentity();
            File box=exactNative("libbox64.so",Pins399.BOX_BYTES,Pins399.BOX_SHA),supervisor=exactNative("libpf399-supervisor.so",Pins399.SUP_BYTES,Pins399.SUP_SHA);
            add("PF399_EXACT_SIGNER_NATIVE_SHA_OK");
            require(getCacheDir().getUsableSpace()>=64L*1024*1024,"insufficient private free space");
            root=Files.createTempDirectory(getCacheDir().getCanonicalFile().toPath(),"pf399-version-").toFile().getCanonicalFile();
            Os.chmod(root.getPath(),0700);
            File home=mkdir(root,"home"),tmp=mkdir(root,"tmp");
            ArrayList<File> staged=new ArrayList<>();
            for(int i=0;i<Pins399.PATH.length;i++)staged.add(stage(root,Pins399.PATH[i],Pins399.SIZE[i],Pins399.SHA[i]));
            require(!new File(home,"prefix").exists(),"unexpected prefix");
            require(staged.size()==StageTarget399.ALLOWED.size(),"exact staging cardinality");
            add("PF399_EXACT_PRIVATE_VERSION_PAYLOAD_STAGED");
            boolean wine=runVersion(root,box,supervisor,home,tmp,"wine","wine-11.0");
            boolean server=runVersion(root,box,supervisor,home,tmp,"wineserver","Wine 11.0");
            require(!new File(home,"prefix").exists(),"unexpected prefix created");
            for(int i=0;i<staged.size();i++)require(sha(staged.get(i)).equals(Pins399.SHA[i]),"staged content changed");
            require(sha(box).equals(Pins399.BOX_SHA)&&sha(supervisor).equals(Pins399.SUP_SHA),"native changed");
            add("PF399_EXACT_INPUTS_UNCHANGED_NO_PREFIX_CREATED");
            passed=wine&&server&&!cancel.get();
        }catch(Exception e){add("PF399_DIAGNOSTIC_STOP="+e.getClass().getSimpleName());}
        finally{
            java.lang.Process p=active.getAndSet(null);if(p!=null){p.destroyForcibly();try{p.waitFor(3,TimeUnit.SECONDS);}catch(InterruptedException ignored){}}
            try{clean=root==null||remove(root);}catch(IOException ignored){}
            add("PF399_TEMP_CLEANUP="+clean);
            add("PF399_ANDROID_VERSION_RESULT="+(passed&&clean?"PASS":"FAIL")+" NO_PREFIX_PE_GAME_OR_FPS_CERTIFICATION");
            busy.set(false);runOnUiThread(()->{start.setEnabled(true);stop.setEnabled(false);});
        }
    }
}
