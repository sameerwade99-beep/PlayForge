package com.playforge.diagnostics.graphics381;
import android.app.Service;
import android.content.Intent;
import android.os.IBinder;
import android.os.ParcelFileDescriptor;
import java.io.*;
import java.nio.file.Files;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Locale;
public abstract class ProbeService extends Service {
    private static native String nativeProbe(String nativeDir,int reportFd,String debugMode,boolean virgl);
    private boolean running;
    protected abstract String key();
    protected abstract String mode();
    protected boolean virgl(){return false;}
    @Override public IBinder onBind(Intent intent){return null;}
    @Override public int onStartCommand(Intent intent,int flags,int startId){
        if(running)return START_NOT_STICKY;running=true;
        new Thread(()->runProbe(),"PF381-fixed-probe-"+key()).start();
        return START_NOT_STICKY;
    }
    private void verifyFixedModule(String dir)throws Exception{
        File root=new File(dir).getCanonicalFile();
        for(String[] item:ModulePins.FILES){
            File f=new File(root,item[0]).getCanonicalFile();
            if(!root.equals(f.getParentFile())||!f.isFile())throw new SecurityException("private module path");
            MessageDigest md=MessageDigest.getInstance("SHA-256");
            try(InputStream in=new FileInputStream(f)){byte[] b=new byte[65536];int n;while((n=in.read(b))!=-1)md.update(b,0,n);}
            StringBuilder h=new StringBuilder();for(byte b:md.digest())h.append(String.format(Locale.ROOT,"%02x",b&255));
            if(!h.toString().equals(item[1]))throw new SecurityException("private module SHA-256");
        }
    }
    private void runProbe(){
        File report=new File(getFilesDir(),"pf381-"+key()+".txt"),done=new File(getFilesDir(),"pf381-"+key()+".done");
        try{
            String dir=getApplicationInfo().nativeLibraryDir;verifyFixedModule(dir);System.loadLibrary("pf381probe");
            try(ParcelFileDescriptor fd=ParcelFileDescriptor.open(report,ParcelFileDescriptor.MODE_CREATE|ParcelFileDescriptor.MODE_TRUNCATE|ParcelFileDescriptor.MODE_WRITE_ONLY)){
                String result=nativeProbe(dir,fd.getFd(),mode(),virgl());
                if(result==null)throw new IllegalStateException("missing native report");
            }
        }catch(Throwable t){try{Files.write(report.toPath(),("PF381_ANDROID_PROBE_FAILED type="+t.getClass().getSimpleName()+"\nPF381_REPORT_END\n").getBytes(StandardCharsets.UTF_8));}catch(IOException ignored){}}
        try{Files.write(done.toPath(),"done\n".getBytes(StandardCharsets.UTF_8));}catch(IOException ignored){}
        stopSelf();
    }
    public static final class Default extends ProbeService {protected String key(){return "default";}protected String mode(){return "";}protected boolean virgl(){return true;}}
    public static final class Norp extends ProbeService {protected String key(){return "norp";}protected String mode(){return "norp";}}
    public static final class Noreorder extends ProbeService {protected String key(){return "noreorder";}protected String mode(){return "noreorder";}}
    public static final class Sync extends ProbeService {protected String key(){return "sync";}protected String mode(){return "sync,flushsync";}}
}
