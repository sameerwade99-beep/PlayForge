package com.playforge.playforge;

import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.zip.GZIPInputStream;
import org.apache.commons.compress.archivers.ar.ArArchiveEntry;
import org.apache.commons.compress.archivers.ar.ArArchiveInputStream;
import org.apache.commons.compress.archivers.tar.TarArchiveEntry;
import org.apache.commons.compress.archivers.tar.TarArchiveInputStream;
import org.tukaani.xz.XZInputStream;

/** Static quarantine staging. Never creates links, executable permissions or a guest root. */
final class NestedWineReview {
    private static final long MAX_BYTES = 8L * 1024 * 1024 * 1024;
    private static final int MAX_ENTRIES = 150000;
    private final byte[] buffer = new byte[65536];
    private long bytes;
    private int entries, files, dirs, links, elfArm, elfX64, elfX86, pe32, pe64, packages;
    private final File stage;
    private final BufferedWriter inventory;

    private NestedWineReview(File stage, BufferedWriter inventory) {
        this.stage = stage;
        this.inventory = inventory;
    }

    private static void require(boolean ok, String message) throws IOException {
        if (!ok) throw new IOException(message);
    }

    static String safePath(String raw) throws IOException {
        require(raw != null && raw.length() <= 1024 && !raw.startsWith("/") &&
                raw.indexOf('\\') < 0 && raw.indexOf(':') < 0, "Unsafe archive path");
        while (raw.startsWith("./")) raw = raw.substring(2);
        while (raw.endsWith("/") && !raw.isEmpty()) raw = raw.substring(0, raw.length()-1);
        if (raw.isEmpty() || raw.equals(".")) return "";
        String[] parts = raw.split("/", -1);
        require(parts.length <= 64, "Archive path too deep");
        for (String p : parts) {
            require(!p.isEmpty() && !p.equals(".") && !p.equals("..") && p.length() <= 255, "Unsafe archive path segment");
            for (int i=0;i<p.length();i++) require(!Character.isISOControl(p.charAt(i)), "Control in archive path");
        }
        return raw;
    }

    private static String hex(byte[] value) {
        StringBuilder out = new StringBuilder(value.length*2);
        for (byte b:value) out.append(String.format(Locale.ROOT,"%02x",b&255));
        return out.toString();
    }

    private static File child(File root, String path) throws IOException {
        File f = new File(root,path);
        require(f.getCanonicalPath().equals(f.getAbsolutePath()) &&
                f.getCanonicalPath().startsWith(root.getCanonicalPath()+File.separator), "Path redirected or escaped");
        return f;
    }

    static int elfMachine(byte[] h, int n) throws IOException {
        if (n<4 || h[0]!=0x7f || h[1]!='E' || h[2]!='L' || h[3]!='F') return 0;
        require(n>=20 && h[5]==1 && (h[4]==1 || h[4]==2), "Invalid or unsupported ELF header");
        return (h[18]&255)|((h[19]&255)<<8);
    }

    private void record(String type,String group,String path,long size,String detail) throws IOException {
        inventory.write(type+"\t"+group+"\t"+path+"\t"+size+"\t"+detail+"\n");
    }

    private void tar(InputStream stream, File root, String group, String arch) throws Exception {
        require(root.mkdir(), "Cannot create archive directory");
        Set<String> seen = new HashSet<>();
        try (TarArchiveInputStream tar = new TarArchiveInputStream(stream)) {
            TarArchiveEntry e;
            while ((e=tar.getNextTarEntry())!=null) {
                require(++entries<=MAX_ENTRIES, "Archive entry limit exceeded");
                require(e.isCheckSumOK() && !e.isSparse() && tar.canReadEntryData(e), "Unsupported TAR record");
                String name=safePath(e.getName());
                if (name.isEmpty()) { require(e.isDirectory(), "Invalid root entry"); continue; }
                if (arch.equals("wine")) require(name.equals("wine-wow64") || name.startsWith("wine-wow64/"), "Unexpected Wine archive root");
                require(seen.add(name), "Duplicate archive entry: "+name);
                File dest=child(root,name);
                if (e.isDirectory()) {
                    require(dest.isDirectory() || dest.mkdirs(), "Cannot create directory");
                    dirs++; record("directory",group,name,0,"");
                } else if (e.isSymbolicLink() || e.isLink()) {
                    String link=e.getLinkName();
                    require(link!=null && link.length()<=1024, "Invalid link metadata");
                    for (int i=0;i<link.length();i++) require(!Character.isISOControl(link.charAt(i)), "Control in link metadata");
                    links++; record(e.isSymbolicLink()?"symlink_metadata":"hardlink_metadata",group,name,0,link);
                    // Never create or follow archive links, even if their targets appear safe.
                } else if (e.isFile()) {
                    long size=e.getSize();
                    require(size>=0 && size<=1024L*1024*1024 && bytes<=MAX_BYTES-size, "Expansion limit exceeded");
                    require(stage.getUsableSpace()>size+128L*1024*1024, "Insufficient storage");
                    File parent=dest.getParentFile();
                    require(parent.isDirectory() || parent.mkdirs(), "Cannot create parent");
                    require(!dest.exists() && dest.createNewFile(), "Destination exists");
                    MessageDigest digest=MessageDigest.getInstance("SHA-256");
                    byte[] header=new byte[4096]; int head=0; long written=0;
                    try (OutputStream out=new BufferedOutputStream(new FileOutputStream(dest))) {
                        int n;
                        while ((n=tar.read(buffer))!=-1) {
                            written+=n; require(written<=size, "Entry exceeds declared size");
                            int copy=Math.min(n,header.length-head);
                            if(copy>0){System.arraycopy(buffer,0,header,head,copy);head+=copy;}
                            digest.update(buffer,0,n);out.write(buffer,0,n);
                        }
                    }
                    require(written==size && dest.setExecutable(false,false), "Entry incomplete or permission failure");
                    int machine=elfMachine(header,head);
                    if(machine!=0) {
                        require((arch.equals("arm64") && machine==183) ||
                                (arch.equals("amd64") && machine==62) ||
                                (arch.equals("wine") && (machine==62 || machine==3)), "Unexpected ELF architecture: "+group+"/"+name);
                        if(machine==183) elfArm++; else if(machine==62) elfX64++; else if(machine==3) elfX86++;
                    }
                    if(head>=64 && header[0]=='M' && header[1]=='Z') {
                        long off=(header[60]&255L)|((header[61]&255L)<<8)|((header[62]&255L)<<16)|((header[63]&255L)<<24);
                        if(off<=head-6 && header[(int)off]=='P' && header[(int)off+1]=='E' &&
                                header[(int)off+2]==0 && header[(int)off+3]==0) {
                            int m=(header[(int)off+4]&255)|((header[(int)off+5]&255)<<8);
                            if(m==0x14c) pe32++; else if(m==0x8664) pe64++;
                        }
                    }
                    bytes+=size;files++;record("file",group,name,size,hex(digest.digest()));
                } else throw new IOException("Unsupported TAR entry type: "+name);
            }
        }
    }

    private void deb(File file,File root,String group,String arch) throws Exception {
        boolean data=false, version=false;
        try (ArArchiveInputStream ar=new ArArchiveInputStream(new BufferedInputStream(new FileInputStream(file)))) {
            ArArchiveEntry e;
            while((e=ar.getNextArEntry())!=null) {
                String name=e.getName();
                if(name.equals("debian-binary")) {
                    require(!version && e.getLength()==4,"Unexpected Debian format");
                    byte[] v=new byte[4];new DataInputStream(ar).readFully(v);
                    require(Arrays.equals(v,new byte[]{'2','.','0','\n'}),"Unsupported Debian version");
                    version=true;
                } else if(name.startsWith("data.tar")) {
                    require(version && !data,"Duplicate or unordered Debian payload");
                    InputStream member=new FilterInputStream(ar){@Override public void close(){}};
                    InputStream decompressed;
                    if(name.equals("data.tar.xz")) decompressed=new XZInputStream(member,131072);
                    else if(name.equals("data.tar.gz")) decompressed=new GZIPInputStream(member);
                    else if(name.equals("data.tar")) decompressed=member;
                    else throw new IOException("Unsupported Debian payload compression: "+name);
                    tar(decompressed,root,group,arch);data=true;
                }
                // Control archives are never extracted and maintainer scripts never run.
            }
        }
        require(version && data,"Debian payload missing");packages++;
    }

    static String stage(File components, File destination) throws Exception {
        require(!destination.exists(),"Nested quarantine already exists; no files changed");
        require(components.isDirectory() && components.getCanonicalPath().equals(components.getAbsolutePath()),"Invalid component directory");
        File temp=Files.createTempDirectory(destination.getParentFile().toPath(),"nested-review-").toFile();
        boolean moved=false;
        try {
            NestedWineReview review;
            try(BufferedWriter inventory=new BufferedWriter(new OutputStreamWriter(new FileOutputStream(new File(temp,"inventory.tsv")),java.nio.charset.StandardCharsets.UTF_8))) {
                inventory.write("type\tarchive\tpath\tbytes\tsha256_or_link_target\n");
                review=new NestedWineReview(temp,inventory);
                File wine=child(components,"wine/wine-bookworm.tar.gz");
                require(wine.isFile(),"Wine archive absent");
                review.tar(new GZIPInputStream(new BufferedInputStream(new FileInputStream(wine))),new File(temp,"wine"),"wine","wine");
                for(String arch:new String[]{"arm64","amd64"}) {
                    File dir=child(components,"libraries/"+arch+"/debs");
                    File[] debs=dir.listFiles((d,n)->n.endsWith(".deb"));
                    require(debs!=null && debs.length==(arch.equals("arm64")?93:95),"Debian package count mismatch");
                    Arrays.sort(debs,Comparator.comparing(File::getName));
                    File archRoot=new File(temp,arch);require(archRoot.mkdir(),"Cannot create architecture root");
                    for(File deb:debs) {
                        require(deb.isFile() && deb.getCanonicalPath().equals(deb.getAbsolutePath()),"Invalid Debian archive");
                        require(deb.getName().endsWith("_"+arch+".deb") || deb.getName().endsWith("_all.deb"),"Unexpected package architecture");
                        review.deb(deb,child(archRoot,deb.getName()),arch+"/"+deb.getName(),arch);
                    }
                }
                require(review.elfArm>0 && review.elfX64>0 && review.pe32>0 && review.pe64>0,"Expected architectures not found");
            }
            String report="WINE 11 CANDIDATE — nested quarantine only\nPLAYFORGE_WINE11_NESTED_OK\n"+
                    "Debian packages reviewed: "+review.packages+"\nRegular files staged: "+review.files+
                    "\nDirectories recorded: "+review.dirs+"\nLinks recorded only: "+review.links+
                    "\nExpanded regular bytes: "+review.bytes+"\nELF ARM64: "+review.elfArm+
                    "\nELF x86_64: "+review.elfX64+"\nELF x86: "+review.elfX86+
                    "\nPE32 headers: "+review.pe32+"\nPE64 headers: "+review.pe64+
                    "\nInventory SHA256 recorded for each regular file. No links created, no package scripts run, no executable permissions restored. Not a runnable rootfs. Wine 8.0 unchanged; X11 suspended.";
            try(Writer w=new OutputStreamWriter(new FileOutputStream(new File(temp,"report.txt")),java.nio.charset.StandardCharsets.UTF_8)){w.write(report);}
            Files.move(temp.toPath(),destination.toPath(),StandardCopyOption.ATOMIC_MOVE);moved=true;
            return report;
        } finally {
            if(!moved && temp.exists()) {
                // The tree was newly created and contains no archive links.
                try(java.util.stream.Stream<Path> paths=Files.walk(temp.toPath())) {
                    for(Path p:paths.sorted(Comparator.reverseOrder()).toArray(Path[]::new)) Files.deleteIfExists(p);
                }
            }
        }
    }

    // A separately pinned supplement ZIP is read into a new inert quarantine, never merged.
    static String stageSupplement(File archive, File destination, String arch, long expectedBytes,
                                  String expectedSha, int expectedPackages) throws Exception {
        require(arch.equals("arm64") || arch.equals("amd64"),"Unknown supplement architecture");
        require(archive.isFile() && archive.getCanonicalPath().equals(archive.getAbsolutePath()) &&
                archive.length()==expectedBytes,"Supplement ZIP missing or wrong size");
        MessageDigest digest=MessageDigest.getInstance("SHA-256");
        try(InputStream in=new BufferedInputStream(new FileInputStream(archive))){
            byte[] b=new byte[65536];int n;while((n=in.read(b))!=-1)digest.update(b,0,n);
        }
        require(hex(digest.digest()).equals(expectedSha),"Supplement archive SHA256 mismatch");
        require(!destination.exists() && destination.getCanonicalPath().equals(destination.getAbsolutePath()),"Supplement destination exists or redirected");
        File temp=Files.createTempDirectory(destination.getParentFile().toPath(),"base-review-").toFile();
        boolean moved=false;
        try {
            NestedWineReview review;
            try(BufferedWriter inventory=Files.newBufferedWriter(new File(temp,"inventory.tsv").toPath(),java.nio.charset.StandardCharsets.UTF_8);
                java.util.zip.ZipFile zip=new java.util.zip.ZipFile(archive)){
                inventory.write("type\tarchive\tpath\tbytes\tsha256_or_link_target\n");
                review=new NestedWineReview(temp,inventory);
                File archRoot=new File(temp,arch);require(archRoot.mkdir(),"Cannot create supplement architecture directory");
                Set<String> seen=new HashSet<>();
                int entries=0;long compressedPayload=0;
                Enumeration<? extends java.util.zip.ZipEntry> en=zip.entries();
                while(en.hasMoreElements()){
                    java.util.zip.ZipEntry e=en.nextElement();
                    require(++entries<=200,"Too many ZIP entries");
                    String name=safePath(e.getName());
                    require(seen.add(name),"Duplicate ZIP entry");
                    if(e.isDirectory()){require(name.equals("debs"),"Unexpected ZIP directory");continue;}
                    if(!name.startsWith("debs/")){
                        require(Arrays.asList("original-base-packages.tsv","names.txt","versions.tsv","packages.tsv","SHA256SUMS","SCOPE.txt").contains(name),"Unexpected supplement metadata");
                        continue;
                    }
                    String pkg=name.substring(5);
                    require(pkg.matches("(?:[A-Za-z0-9._+~-]|%3[aA])+") &&
                            (pkg.endsWith("_"+arch+".deb")||pkg.endsWith("_all.deb")),"Invalid supplement package name");
                    long size=e.getSize();
                    require(size>0 && size<=64L*1024*1024 && compressedPayload<=128L*1024*1024-size,"Supplement ZIP size limit");
                    compressedPayload+=size;
                    File pending=new File(temp,"pending.deb");
                    require(pending.createNewFile(),"Cannot create temporary package");
                    try {
                        try(InputStream in=zip.getInputStream(e);OutputStream out=new BufferedOutputStream(new FileOutputStream(pending))){
                            byte[] b=new byte[65536];int n;long written=0;
                            while((n=in.read(b))!=-1){written+=n;require(written<=size,"ZIP entry exceeds size");out.write(b,0,n);}
                            require(written==size,"ZIP entry truncated");
                        }
                        review.deb(pending,child(archRoot,pkg),arch+"/"+pkg,arch);
                    } finally {Files.deleteIfExists(pending.toPath());}
                }
                require(review.packages==expectedPackages && (arch.equals("arm64")?review.elfArm>0:review.elfX64>0),"Supplement package count or architecture mismatch");
            }
            String report="WINE 11 CANDIDATE — base supplement quarantine\nPLAYFORGE_WINE11_BASE_SUPPLEMENT_OK\nArchitecture: "+arch+
                    "\nPackages reviewed: "+review.packages+"\nRegular files staged: "+review.files+
                    "\nELF files: "+(review.elfArm+review.elfX64)+"\nArchive SHA256: "+expectedSha+
                    "\nNo links created, no package scripts run, no guest execution. Wine 8.0 unchanged; X11 suspended.";
            Files.write(new File(temp,"report.txt").toPath(),report.getBytes(java.nio.charset.StandardCharsets.UTF_8));
            Files.move(temp.toPath(),destination.toPath(),StandardCopyOption.ATOMIC_MOVE);moved=true;
            return report;
        } finally {
            if(!moved && temp.exists())try(java.util.stream.Stream<Path> paths=Files.walk(temp.toPath())){
                for(Path p:paths.sorted(Comparator.reverseOrder()).toArray(Path[]::new))Files.deleteIfExists(p);
            }
        }
    }
}
