package com.playforge.playforge;

import java.io.*;
import java.nio.file.Files;
import java.security.MessageDigest;
import java.util.*;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

/** Verified data staging only. Never executes a file or materializes archive links. */
public final class NativePrefixStaging {
    private NativePrefixStaging() {}
    public static final class Pin {
        final long size;
        final String sha;
        public Pin(long size, String sha) {
            if (size < 0 || size > 536870912L || !sha.matches("[0-9a-f]{64}"))
                throw new IllegalArgumentException("Invalid pin");
            this.size=size; this.sha=sha;
        }
    }
    private static void require(boolean ok, String message) throws IOException {
        if (!ok) throw new IOException(message);
    }
    private static File safe(File root, String name) throws IOException {
        require(name.length() <= 512 && (name.startsWith("aarch64-windows/") || name.startsWith("share/wine/"))
            && name.indexOf('\\') < 0 && name.indexOf(':') < 0, "Invalid data path");
        for (String part : name.split("/",-1))
            require(!part.isEmpty() && !part.equals(".") && !part.equals(".."), "Invalid path segment");
        File f=new File(root,name);
        require(f.getCanonicalPath().equals(f.getAbsolutePath()), "Redirected path");
        return f;
    }
    private static String hash(InputStream in, long expected, OutputStream out) throws Exception {
        MessageDigest digest=MessageDigest.getInstance("SHA-256");
        byte[] buffer=new byte[65536]; long count=0;
        for(int n;(n=in.read(buffer))!=-1;) {
            count+=n;
            require(count<=expected,"Unexpected file length");
            digest.update(buffer,0,n);
            if(out!=null) out.write(buffer,0,n);
        }
        require(count==expected,"Unexpected file length");
        StringBuilder hex=new StringBuilder();
        for(byte b:digest.digest()) hex.append(String.format(Locale.ROOT,"%02x",b&255));
        return hex.toString();
    }
    private static void walk(File root, File dir, Map<String,Pin> pins, Set<String> seen, Set<String> dirs) throws Exception {
        File[] children=dir.listFiles();
        require(children!=null,"Cannot enumerate staged data");
        for(File f:children) {
            require(f.getCanonicalPath().equals(f.getAbsolutePath()) && !Files.isSymbolicLink(f.toPath()),"Redirected staged entry");
            String name=root.toPath().relativize(f.toPath()).toString().replace(File.separatorChar,'/');
            if(f.isDirectory()) {
                require(dirs.contains(name),"Unexpected directory: "+name);
                walk(root,f,pins,seen,dirs);
            } else {
                Pin pin=pins.get(name);
                require(pin!=null && f.isFile() && !f.canExecute() && seen.add(name),"Unexpected staged file: "+name);
                require(f.length()==pin.size,"Staged length mismatch: "+name);
                try(InputStream in=new FileInputStream(f)) {
                    require(hash(in,pin.size,null).equals(pin.sha),"Staged hash mismatch: "+name);
                }
            }
        }
    }
    public static void verify(File root, Map<String,Pin> pins) throws Exception {
        require(root.isDirectory() && root.getCanonicalPath().equals(root.getAbsolutePath()),"Invalid staged root");
        Set<String> dirs=new HashSet<>(),seen=new HashSet<>();
        for(String name:pins.keySet()) {
            safe(root,name);
            int slash=name.lastIndexOf('/');
            while(slash>=0) { dirs.add(name.substring(0,slash)); slash=name.lastIndexOf('/',slash-1); }
        }
        walk(root,root,pins,seen,dirs);
        require(seen.equals(pins.keySet()),"Missing staged data");
    }
    private static void clean(File root) {
        if(!Files.isSymbolicLink(root.toPath()) && root.isDirectory()) {
            File[] list=root.listFiles();
            if(list!=null) for(File f:list) clean(f);
        }
        root.delete();
    }
    public static boolean stage(File archive, File dest, Map<String,Pin> pins) throws Exception {
        require(!pins.isEmpty() && dest.getCanonicalPath().equals(dest.getAbsolutePath()),"Invalid staging destination");
        if(dest.exists()) { verify(dest,pins); return false; }
        File parent=dest.getParentFile();
        require(parent!=null && parent.isDirectory() && parent.getCanonicalPath().equals(parent.getAbsolutePath()),"Invalid parent");
        long total=0;
        Set<String> folded=new HashSet<>();
        for(Map.Entry<String,Pin> e:pins.entrySet()) {
            safe(dest,e.getKey());
            require(folded.add(e.getKey().toLowerCase(Locale.ROOT)),"Duplicate case-folded path");
            total=Math.addExact(total,e.getValue().size);
        }
        require(parent.getUsableSpace()>=total+64L*1024*1024,"Insufficient free space for staged data");
        File tmp=Files.createTempDirectory(parent.toPath(),"native-stage-").toFile();
        boolean committed=false;
        try {
            try(ZipFile zip=new ZipFile(archive)) {
                Set<String> seen=new HashSet<>();
                Enumeration<? extends ZipEntry> entries=zip.entries();
                while(entries.hasMoreElements()) {
                    ZipEntry entry=entries.nextElement();
                    String name=entry.getName();
                    require(!entry.isDirectory() && seen.add(name),"Invalid or duplicate ZIP entry");
                    if(name.equals("manifest.jsonl") || name.equals("README.txt")) continue;
                    Pin pin=pins.get(name);
                    require(pin!=null && entry.getSize()==pin.size,"Unexpected ZIP entry: "+name);
                    File file=safe(tmp,name);
                    File dir=file.getParentFile();
                    require(dir.isDirectory() || dir.mkdirs(),"Cannot create data directory");
                    require(file.createNewFile(),"Data file already exists");
                    try(InputStream in=zip.getInputStream(entry); FileOutputStream out=new FileOutputStream(file)) {
                        require(hash(in,pin.size,out).equals(pin.sha),"ZIP hash mismatch: "+name);
                        out.getFD().sync();
                    }
                    require(!file.canExecute(),"Unexpected executable data");
                }
                require(seen.size()==pins.size()+2 && seen.containsAll(pins.keySet()) && seen.contains("manifest.jsonl") && seen.contains("README.txt"),"ZIP inventory mismatch");
            }
            verify(tmp,pins);
            require(!dest.exists() && tmp.renameTo(dest),"Cannot commit verified data");
            committed=true;
            return true;
        } finally { if(!committed) clean(tmp); }
    }
}
