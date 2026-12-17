package com.playforge.playforge;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.zip.GZIPOutputStream;

/** Data-only newc writer for a fixed, reviewed boot. Never stores executable scripts. */
public final class SessionConfig313 {
    private static final long MIN = 64L << 20, MAX = 2560L << 20;
    private static final int MAX_CONFIG = 16 * 1024 * 1024;
    private SessionConfig313() {}
    static void require(boolean ok, String msg) {
        if (!ok) throw new IllegalArgumentException(msg);
    }
    static String path(String name) {
        require(name != null && !name.isEmpty() && name.length() <= 4096, "path length");
        String[] parts = name.split("/", -1);
        require(parts.length <= 17, "depth");
        for (String p : parts) {
            require(!p.isEmpty() && !p.equals(".") && !p.equals("..") &&
                    p.length() <= 255 && !p.endsWith(".") && !p.endsWith(" "), "component");
            for (int i = 0; i < p.length(); i++) {
                char c = p.charAt(i);
                require(c >= 32 && c != 127 && "\\:\"<>|?*".indexOf(c) < 0, "path character");
            }
        }
        require(StandardCharsets.UTF_8.newEncoder().canEncode(name), "invalid Unicode");
        return name;
    }
    static boolean sha(String s) { return s != null && s.matches("[0-9a-f]{64}"); }
    private static void zeros(OutputStream o, int n) throws IOException {
        for (int i = 0; i < n; i++) o.write(0);
    }
    private static void item(OutputStream o, int ino, String name, byte[] data, int mode) throws IOException {
        byte[] n = name.getBytes(StandardCharsets.US_ASCII);
        String h = "070701" + String.format(Locale.ROOT,
                "%08x%08x%08x%08x%08x%08x%08x%08x%08x%08x%08x%08x%08x",
                ino, mode, 0, 0, 1, 0, data.length, 0, 0, 0, 0, n.length+1, 0);
        require(h.length() == 110, "newc header");
        o.write(h.getBytes(StandardCharsets.US_ASCII)); o.write(n); o.write(0);
        zeros(o, (4 - ((110+n.length+1) % 4)) % 4);
        o.write(data); zeros(o, (4 - data.length % 4) % 4);
    }
    public static void write(OutputStream target, String entry, long diskBytes, String diskSha,
                             String checksums) throws IOException {
        path(entry); require(entry.toLowerCase(Locale.ROOT).endsWith(".exe"), "entry extension");
        require(diskBytes >= MIN && diskBytes <= MAX && diskBytes % 512 == 0 && sha(diskSha), "disk metadata");
        require(checksums != null && checksums.length() <= MAX_CONFIG && checksums.endsWith("\n")
                && StandardCharsets.UTF_8.newEncoder().canEncode(checksums), "checksums");
        byte[] sumBytes = checksums.getBytes(StandardCharsets.UTF_8);
        require(sumBytes.length <= MAX_CONFIG, "checksum byte budget");
        String[] lines = checksums.substring(0,checksums.length()-1).split("\n", -1);
        require(lines.length >= 1 && lines.length <= 10000, "file count");
        Set<String> paths = new HashSet<>();
        int entries = 0;
        for (String line : lines) {
            require(line.length() > 66 && line.substring(64,66).equals("  ") && sha(line.substring(0,64)), "checksum row");
            String name = path(line.substring(66));
            require(paths.add(name.toLowerCase(Locale.ROOT)), "duplicate path");
            if (name.equals(entry)) entries++;
        }
        require(entries == 1, "selected entry missing");
        for (String name : paths) {
            for (int i = name.indexOf('/'); i >= 0; i = name.indexOf('/', i+1))
                require(!paths.contains(name.substring(0,i)), "file directory collision");
        }
        Map<String,byte[]> fields = new LinkedHashMap<>();
        fields.put("entry", (entry+"\n").getBytes(StandardCharsets.UTF_8));
        fields.put("cpu", "8\n".getBytes(StandardCharsets.US_ASCII));
        fields.put("ram", "3072\n".getBytes(StandardCharsets.US_ASCII));
        fields.put("disk.bytes", (diskBytes+"\n").getBytes(StandardCharsets.US_ASCII));
        fields.put("disk.sha256", (diskSha+"  /dev/sdb\n").getBytes(StandardCharsets.US_ASCII));
        fields.put("scratch.bytes", "3221225472\n".getBytes(StandardCharsets.US_ASCII));
        fields.put("expected.sha256", sumBytes);
        try (GZIPOutputStream gzip = new GZIPOutputStream(target)) {
            int ino=1;
            for (Map.Entry<String,byte[]> f : fields.entrySet()) item(gzip,ino++,f.getKey(),f.getValue(),0100644);
            item(gzip,ino,"TRAILER!!!",new byte[0],0);
        }
    }
    private static String read(Path dir,String name,int cap) throws IOException {
        Path f=dir.resolve(name);
        require(Files.isRegularFile(f,LinkOption.NOFOLLOW_LINKS) && Files.size(f)<=cap, "config input");
        return StandardCharsets.UTF_8.newDecoder().decode(java.nio.ByteBuffer.wrap(Files.readAllBytes(f))).toString();
    }
    public static void main(String[] args) throws IOException {
        require(args.length==2,"usage: config directory output");
        Path dir=Paths.get(args[0]); Path output=Paths.get(args[1]);
        String entry=read(dir,"entry",8192), bytes=read(dir,"disk.bytes",32), hash=read(dir,"disk.sha256",128);
        require(entry.endsWith("\n") && bytes.matches("[0-9]+\n") && hash.matches("[0-9a-f]{64}  /dev/sdb\n"),"config format");
        require(read(dir,"cpu",16).equals("8\n") && read(dir,"ram",16).equals("3072\n") &&
                read(dir,"scratch.bytes",32).equals("3221225472\n"),"profile");
        boolean created=false;
        try (OutputStream target=Files.newOutputStream(output, StandardOpenOption.CREATE_NEW, StandardOpenOption.WRITE)) {
            created=true;
            write(target,entry.substring(0,entry.length()-1),Long.parseLong(bytes.trim()),hash.substring(0,64),read(dir,"expected.sha256",MAX_CONFIG));
        } catch (IOException | RuntimeException e) {
            if (created) Files.deleteIfExists(output);
            throw e;
        }
    }
}
