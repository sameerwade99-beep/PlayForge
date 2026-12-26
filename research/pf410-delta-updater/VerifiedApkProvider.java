package com.playforge.updater.wine410;

import android.content.*;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;
import android.system.Os;
import android.system.OsConstants;
import android.system.StructStat;
import java.io.*;
import java.nio.charset.StandardCharsets;

/** Only the exact approved immutable target is exposed, via Android URI grant. */
public final class VerifiedApkProvider extends ContentProvider {
    static final String AUTHORITY="com.playforge.updater.wine410.verified";
    static final Uri URI=Uri.parse("content://"+AUTHORITY+"/verified/PF410.apk");
    static final String NAME="PlayForge-Windows-Error-Diagnostic-410.apk";
    static File folder(Context c){return new File(c.getCacheDir(),"pf410-update");}
    static File apk(Context c){return new File(folder(c),NAME);}
    static File seal(Context c){return new File(folder(c),"verified.sha256");}
    static boolean ready(Context c) {
        try {
            File root=folder(c).getCanonicalFile(),f=apk(c),m=seal(c);
            if(!f.getCanonicalFile().getParentFile().equals(root)||!m.getCanonicalFile().getParentFile().equals(root))return false;
            StructStat s=Os.lstat(f.getAbsolutePath()),ss=Os.lstat(m.getAbsolutePath());
            if(!OsConstants.S_ISREG(s.st_mode)||!OsConstants.S_ISREG(ss.st_mode)||s.st_nlink!=1L||ss.st_nlink!=1L||
                s.st_uid!=android.os.Process.myUid()||ss.st_uid!=android.os.Process.myUid()||
                (s.st_mode&0777)!=0400||(ss.st_mode&0777)!=0400||s.st_size!=Delta410.NEW_BYTES||ss.st_size!=64)return false;
            byte[] marker=new byte[64];
            try(DataInputStream in=new DataInputStream(new FileInputStream(m))){in.readFully(marker);if(in.read()!=-1)return false;}
            return new String(marker,StandardCharsets.US_ASCII).equals(Delta410.NEW_SHA);
        }catch(Exception ex){return false;}
    }
    private static void exact(Uri u){if(!URI.equals(u))throw new SecurityException("Only the verified PF410 APK is accessible");}
    @Override public boolean onCreate(){return true;}
    @Override public String getType(Uri u){exact(u);return "application/vnd.android.package-archive";}
    @Override public Cursor query(Uri u,String[] projection,String selection,String[] selectionArgs,String sortOrder){
        exact(u);Context c=getContext();if(c==null||!ready(c))throw new SecurityException("Verified APK unavailable");
        String[] cols=projection==null?new String[]{OpenableColumns.DISPLAY_NAME,OpenableColumns.SIZE}:projection;
        MatrixCursor cursor=new MatrixCursor(cols);Object[] row=new Object[cols.length];
        for(int i=0;i<cols.length;i++)if(OpenableColumns.DISPLAY_NAME.equals(cols[i]))row[i]=NAME;else if(OpenableColumns.SIZE.equals(cols[i]))row[i]=Delta410.NEW_BYTES;
        cursor.addRow(row);return cursor;
    }
    @Override public ParcelFileDescriptor openFile(Uri u,String mode)throws FileNotFoundException {
        exact(u);Context c=getContext();if(!"r".equals(mode)||c==null||!ready(c))throw new FileNotFoundException("Verified read-only APK unavailable");
        return ParcelFileDescriptor.open(apk(c),ParcelFileDescriptor.MODE_READ_ONLY);
    }
    @Override public Uri insert(Uri u,ContentValues v){throw new UnsupportedOperationException();}
    @Override public int update(Uri u,ContentValues v,String s,String[] a){throw new UnsupportedOperationException();}
    @Override public int delete(Uri u,String s,String[] a){throw new UnsupportedOperationException();}
}
