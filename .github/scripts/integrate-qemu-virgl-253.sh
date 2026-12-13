#!/usr/bin/env bash
set -euo pipefail
repo=sameerwade99-beep/PlayForge-Runtimes
work="$RUNNER_TEMP/qemu251"
mkdir -p "$work"/{engine,guest}
fetch() {
  local run="$1" commit="$2" artifact="$3" size="$4" digest="$5" dir="$6"
  gh api "repos/$repo/actions/runs/$run" > "$dir/run.json"
  jq -e --arg commit "$commit" --argjson run "$run" '.id==$run and .head_sha==$commit and .status=="completed" and .conclusion=="success"' "$dir/run.json"
  gh api "repos/$repo/actions/artifacts/$artifact" > "$dir/artifact.json"
  jq -e --argjson id "$artifact" --argjson run "$run" --argjson size "$size" --arg digest "sha256:$digest" '.id==$id and .workflow_run.id==$run and .expired==false and .size_in_bytes==$size and .digest==$digest' "$dir/artifact.json"
  curl -fL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 240 --retry 2 --retry-max-time 360 --max-filesize "$size" -H "Authorization: Bearer $GH_TOKEN" -H 'Accept: application/vnd.github+json' "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$dir.zip"
  test "$(stat -c %s "$dir.zip")" = "$size"
  echo "$digest  $dir.zip" | sha256sum -c -
  unzip -q "$dir.zip" -d "$dir"
  (cd "$dir"; sha256sum --strict -c SHA256SUMS)
}
fetch 49096694077 2c57ca2fa842c3ef2cf4dbe01b116bb6abf51466 16668708322 179866870 2ffb387cc8c82f391252c9e38a39e5a152142dffaf8b9c07fbe78f9f18481dd2 "$work/engine"
fetch 49085208471 0568f9f0bc039b0214e2e91aa6bb015b0bb769ed 16664341314 98678025 7c5daa738d1104f74394a1f1bada517ebacf3fea85a0bf3cc2c7b20ddcdac787 "$work/guest"
native=android/app/src/main/jniLibs/arm64-v8a
cmp "$work/engine/libepoxy.so" "$native/libepoxy.so"
test ! -e "$native/libplayforge_qemu_virgl251.so"
test ! -e "$native/libvirglrende253.so"
grep -Fq PF251C_VIRGL_CALLBACK_INIT_RESULT "$work/engine/251-renderer-marker.txt"
grep -Fq PF252A_DUAL_SRC_BLEND_DISABLED "$work/engine/252a-renderer-marker.txt"
# Isolate the new renderer from the earlier hash-pinned native 250 probe.
# Only replace the exact same-length dynamic string referenced by DT_NEEDED
# or DT_SONAME; preserve ELF layout, permissions and PT_LOAD alignment.
python3 - "$work" "$native" <<'PY'
import sys,struct,hashlib,json,subprocess
from pathlib import Path
work,native=map(Path,sys.argv[1:])
manifest=json.loads((work/"engine/manifest.json").read_text())["files"]
old=b"libvirglrenderer.so"
new=b"libvirglrende253.so"
assert len(old)==len(new)
records=[]
for srcname,dstname,tag in [
 ("qemu-android-virgl-251a","libplayforge_qemu_virgl251.so",1),
 ("libvirglrenderer.so","libvirglrende253.so",14)]:
    src=work/"engine"/srcname
    dst=native/dstname
    raw=src.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==manifest[srcname]["sha256"]
    assert len(raw)==manifest[srcname]["bytes"]
    assert raw[:6]==b"\x7fELF\x02\x01"
    phoff=struct.unpack_from("<Q",raw,32)[0]
    entsize,count=struct.unpack_from("<HH",raw,54)
    assert entsize==56 and phoff+count*entsize<=len(raw)
    ph=[struct.unpack_from("<IIQQQQQQ",raw,phoff+i*entsize) for i in range(count)]
    dyn=[x for x in ph if x[0]==2]
    assert len(dyn)==1
    _,_,off,_,_,size,_,_=dyn[0]
    assert off+size<=len(raw)
    entries=[]
    for pos in range(off,off+size,16):
        t,v=struct.unpack_from("<qQ",raw,pos)
        if t==0: break
        entries.append((t,v))
    strva,= [v for t,v in entries if t==5]
    strsz,= [v for t,v in entries if t==10]
    base,=[x[2]+strva-x[3] for x in ph if x[0]==1 and x[3]<=strva and strva+strsz<=x[3]+x[5]]
    assert base+strsz<=len(raw)
    matches=[base+v for t,v in entries if t==tag and v+len(old)<strsz and raw[base+v:base+v+len(old)+1]==old+b"\0"]
    assert len(matches)==1,(srcname,matches)
    i=matches[0]
    assert raw[i-1]==0
    out=raw[:i]+new+raw[i+len(old):]
    assert len(out)==len(raw)
    assert out[:phoff+count*entsize]==raw[:phoff+count*entsize]
    dst.write_bytes(out)
    dst.chmod(0o755 if tag==1 else 0o644)
    before=subprocess.check_output(["readelf","-W","-d","-l",str(src)],text=True)
    after=subprocess.check_output(["readelf","-W","-d","-l",str(dst)],text=True)
    assert before.replace(old.decode(),new.decode())==after
    for x in ph:
        if x[0]==1: assert x[7]>=16384 and (x[2]-x[3])%16384==0
    digest=hashlib.sha256(out).hexdigest()
    (work/("engine-pin.txt" if tag==1 else "renderer-pin.txt")).write_text(digest+"\n")
    records.append({"source":srcname,"source_sha256":manifest[srcname]["sha256"],"packaged":dstname,"sha256":digest,"dynamic_tag":tag,"offset":i})
(work/"isolated-linkage.json").write_text(json.dumps(records,indent=2)+"\n")
print("PF253_ISOLATED_RENDERER_LINKAGE_OK")
PY
dest=android/app/src/main/assets/diagnostic/virgl251
mkdir -p "$dest/firmware"
for f in kernel firmware/bios-256k.bin firmware/kvmvapic.bin firmware/linuxboot_dma.bin firmware/vgabios-virtio.bin; do
  install -m 644 "$work/guest/$f" "$dest/$f"
done
# Preserve the gzip bytes but avoid special treatment of .gz asset names by Android packaging.
install -m 644 "$work/guest/initramfs.gz" "$dest/initramfs.bin"
cmp "$work/guest/initramfs.gz" "$dest/initramfs.bin"
echo '248de8bf6ea71b9159c90f999400aa61b314f56179b5becee00a9e7976a4d406  '"$dest/initramfs.bin" | sha256sum -c -
test ! -e "$dest/initramfs.gz"
cp "$work/guest/evidence/virgl-rgba.bin" "$dest/reference-rgba.bin"
cp "$work/guest/SCOPE.txt" "$dest/SCOPE.txt"
python3 - <<'PY'
from pathlib import Path
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
s=one(s,'val permitted = setOf(', 'val permitted = setOf("testQemuVirgl253", ')
anchor='                if (call.method == "testNativeVirgl250") {'
dispatch='''                if (call.method == "testQemuVirgl253") {
                    if (call.arguments != null || !linuxBootForeground || linuxBootProcess != null ||
                        !wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Fixed guest probe requires foreground and idle runtime; no arguments accepted", null)
                    } else {
                        Thread {
                            var owned: Process? = null
                            val report = try {
                                QemuVirgl251.run(
                                    File(applicationInfo.nativeLibraryDir), cacheDir, assets,
                                    {
                                        val info = android.app.ActivityManager.MemoryInfo()
                                        (getSystemService(ACTIVITY_SERVICE) as android.app.ActivityManager).getMemoryInfo(info)
                                        synchronized(linuxBootLock) { linuxBootForeground } &&
                                            !info.lowMemory && info.availMem >= 1073741824L &&
                                            (getSystemService(POWER_SERVICE) as android.os.PowerManager).currentThermalStatus < 3
                                    },
                                    { builder ->
                                        synchronized(linuxBootLock) {
                                            check(linuxBootForeground && linuxBootProcess == null)
                                            builder.start().also { owned = it; linuxBootProcess = it }
                                        }
                                    }
                                )
                            } catch (e: Exception) {
                                mapOf("status" to "failed", "message" to "PLAYFORGE_ANDROID_253_QEMU_VIRGL_FAILED: " + e.toString())
                            } finally {
                                synchronized(linuxBootLock) {
                                    owned?.let { if (it.isAlive) it.destroyForcibly() }
                                    if (owned != null && linuxBootProcess === owned) linuxBootProcess = null
                                }
                                wineCandidateBusy.set(false)
                            }
                            runOnUiThread { result.success(report) }
                        }.start()
                    }
                    return@setMethodCallHandler
                }
'''
p.write_text(one(s,anchor,dispatch+anchor))
p=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
s=p.read_text()
anchor="_quickEnginePanel(),"
card="""Card(
            child: ListTile(
              leading: const Icon(Icons.memory),
              title: Text(t('اختبار QEMU VirGL 253', 'Test QEMU VirGL 253')),
              subtitle: Text(t('رسم Linux ضيف عبر Adreno؛ اختبار مستقل دون Wine',
                  'Fixed Linux guest shader readback through Android EGL; no Wine or games')),
              onTap: _busy ? null : () => _x11('testQemuVirgl253'),
            ),
          ),"""
p.write_text(one(s,anchor,anchor+"\n          "+card))
p=Path("android/app/build.gradle.kts")
s=p.read_text()
anchor='keepDebugSymbols.add("**/libplayforge_virgl250_probe.so")'
p.write_text(one(s,anchor,anchor+'\n            keepDebugSymbols.add("**/libplayforge_qemu_virgl251.so")\n            keepDebugSymbols.add("**/libvirglrende253.so")'))
PY
cat > android/app/src/main/kotlin/com/playforge/playforge/QemuVirgl251.kt <<'KOTLIN'
package com.playforge.playforge

import android.content.res.AssetManager
import android.util.Base64
import java.io.ByteArrayOutputStream
import java.io.File
import java.security.MessageDigest
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean

internal object QemuVirgl251 {
    private val nativePins = mapOf(
        "libepoxy.so" to "a22b25765401febaca5b8020bfa36cf0921d2d259439fb148bfd1978bcadc28e",
        "libvirglrende253.so" to "PF253_RENDERER_SHA_PLACEHOLDER",
        "libplayforge_qemu_virgl251.so" to "PF252_ENGINE_SHA_PLACEHOLDER"
    )
    private val guestPins = mapOf(
        "kernel" to "83c9ad01c3198d234cdf451e416bb10f969c369b04855be1b5bcf9133b0c13cd",
        "initramfs.gz" to "248de8bf6ea71b9159c90f999400aa61b314f56179b5becee00a9e7976a4d406",
        "firmware/bios-256k.bin" to "ae6f6aa973aaccc143f57aa960fb035fd9de4daee4ad0cd713322f8c259e7650",
        "firmware/kvmvapic.bin" to "cdf057a71b07e3b52b19cbe210bdefa59250d01a9810b960f7fe1f98eed95a27",
        "firmware/linuxboot_dma.bin" to "9c49e255340c78fc12e54ed043462bca02fb7fca29b7cfab62ff88a5344b6950",
        "firmware/vgabios-virtio.bin" to "02853140c262001ecb7245b151ffe47a0f0c79767a6fb2a9eb60f5f1938c5cee",
        "reference-rgba.bin" to "40f1950d408882e71c6b42283fc204b7ddb331738662d793ae8d878f30b70f1b"
    )
    private fun hex(b: ByteArray) = b.joinToString("") { "%02x".format(it.toInt() and 255) }
    private fun sha(f: File): String {
        val md = MessageDigest.getInstance("SHA-256")
        f.inputStream().use { input ->
            val b = ByteArray(65536)
            while (true) { val n = input.read(b); if (n < 0) break; md.update(b, 0, n) }
        }
        return hex(md.digest())
    }
    fun run(nativeDir: File, cache: File, assets: AssetManager,
            okay: () -> Boolean, start: (ProcessBuilder) -> Process): Map<String,String> {
        check(okay() && cache.usableSpace >= 536870912L) { "Resource/foreground gate" }
        val dir = nativeDir.canonicalFile
        for ((name, digest) in nativePins) {
            val f = File(dir,name)
            check(f.isFile && f.canonicalFile.parentFile == dir && sha(f) == digest) { "Native identity: $name" }
        }
        val work = java.nio.file.Files.createTempDirectory(cache.toPath(), "virgl251-").toFile()
        var child: Process? = null
        try {
            for ((name,digest) in guestPins) {
                check(okay()) { "Staging resource gate" }
                val f = File(work,name)
                f.parentFile?.mkdirs()
                val assetName = if (name == "initramfs.gz") "initramfs.bin" else name
                assets.open("diagnostic/virgl251/$assetName").use { input ->
                    f.outputStream().use { output -> input.copyTo(output) }
                }
                check(sha(f) == digest) { "Guest asset identity: $name" }
            }
            check(okay()) { "Preboot resource gate" }
            val exe = File(dir,"libplayforge_qemu_virgl251.so")
            check(exe.canExecute())
            val builder = ProcessBuilder(exe.absolutePath,
                "-no-user-config","-L",File(work,"firmware").absolutePath,
                "-bios","bios-256k.bin","-machine","pc","-accel","tcg,thread=single",
                "-cpu","max,vendor=GenuineIntel,family=6,model=60,stepping=3","-smp","1","-m","1536",
                "-nodefaults","-device","virtio-vga-gl","-display","egl-headless,gl=es",
                "-monitor","none","-serial","stdio","-nic","none","-no-reboot",
                "-kernel",File(work,"kernel").absolutePath,
                "-initrd",File(work,"initramfs.gz").absolutePath,
                "-append","console=ttyS0 loglevel=3 rdinit=/init panic=1 pf250=1")
                .directory(work).redirectErrorStream(true)
            builder.environment().apply {
                clear()
                put("PATH","/system/bin")
                put("HOME",work.absolutePath)
                put("TMPDIR",work.absolutePath)
                put("ANDROID_ROOT","/system")
                put("LD_LIBRARY_PATH",dir.absolutePath)
            }
            val p = start(builder)
            child = p
            val captured = ByteArrayOutputStream()
            val complete = AtomicBoolean(false)
            val overflow = AtomicBoolean(false)
            val reader = Thread {
                try {
                    p.inputStream.use { stream ->
                        val b = ByteArray(8192)
                        while (true) {
                            val n = stream.read(b)
                            if (n < 0) break
                            if (captured.size()+n > 524288) { overflow.set(true); p.destroyForcibly(); break }
                            captured.write(b,0,n)
                        }
                    }
                    complete.set(true)
                } catch (_: Exception) {}
            }.apply { isDaemon = true; start() }
            val deadline = android.os.SystemClock.elapsedRealtime()+240000L
            var stop = ""
            p.outputStream.close()
            try {
                while (!p.waitFor(1, TimeUnit.SECONDS)) {
                    if (!okay()) { stop = "Foreground, memory or thermal gate"; break }
                    if (android.os.SystemClock.elapsedRealtime() >= deadline) { stop = "Timeout"; break }
                }
            } finally {
                if (p.isAlive) p.destroyForcibly()
                p.waitFor(3,TimeUnit.SECONDS)
                reader.join(3000)
            }
            val text = if (!reader.isAlive) captured.toString("UTF-8") else "Output reader did not terminate"
            val lines = text.lineSequence().map { it.trim() }.toList()
            val begin = lines.indexOf("PF250_RGBA_BEGIN")
            val end = lines.indexOf("PF250_RGBA_END")
            val raw = try {
                if (begin >= 0 && end > begin && lines.count { it == "PF250_RGBA_BEGIN" } == 1 &&
                    lines.count { it == "PF250_RGBA_END" } == 1)
                    Base64.decode(lines.subList(begin+1,end).joinToString(""),Base64.DEFAULT)
                else ByteArray(0)
            } catch (_: IllegalArgumentException) { ByteArray(0) }
            val reference = File(work,"reference-rgba.bin").readBytes()
            val green = byteArrayOf(0,-1,0,-1)
            val blue = byteArrayOf(0,0,-1,-1)
            fun pixelAt(bytes:ByteArray,i:Int,color:ByteArray) = (0..3).all { bytes[i*4+it]==color[it] }
            var greenCount = 0
            var mismatch = 4096
            var pixelOkay = false
            if (raw.size == 16384 && reference.size == 16384) {
                var blueCount = 0
                mismatch = 0
                for (i in 0 until 4096) {
                    if (pixelAt(raw,i,green)) greenCount++
                    if (pixelAt(raw,i,blue)) blueCount++
                    if ((0..3).any { raw[4*i+it]!=reference[4*i+it] }) mismatch++
                }
                pixelOkay = greenCount in 1000..1600 && greenCount+blueCount==4096 &&
                    pixelAt(raw,0,blue) && pixelAt(raw,32*64+32,green) && mismatch<=128 &&
                    lines.count { it=="PF250_VIRGL_GUEST_DRAW_OK green_pixels=$greenCount" }==1
            }
            val host = lines.filter { it.startsWith("PF251_ANDROID_QEMU_RENDERER=") }
            val guest = lines.filter { it.startsWith("PF250_GUEST_RENDERER=") }
            val drained = complete.get() && !overflow.get() && !reader.isAlive
            val code = if(p.isAlive) -999 else p.exitValue()
            val good = stop.isEmpty() && code==0 && drained && pixelOkay &&
                host.size==1 && host[0].contains("Adreno",ignoreCase=true) &&
                guest.size==1 && guest[0].substringAfter("=").startsWith("virgl",ignoreCase=true) &&
                !guest[0].contains("llvmpipe",ignoreCase=true) && !guest[0].contains("softpipe",ignoreCase=true) &&
                lines.count { it=="PF251_ANDROID_QEMU_EGL_PIXEL_OK" }==1 &&
                lines.count { it=="PF251C_VIRGL_CALLBACK_INIT_RESULT=0" }==1 &&
                lines.any { it.startsWith("PF252A_ANDROID_GL_LIMITS ") } &&
                lines.count { it=="PF250_DRM_DRIVER=virtio_gpu 3D_FEATURE=1" }==1 &&
                lines.count { it.matches(Regex("PF250_VIRGL_CAPSET_OK nonzero_words=[1-9][0-9]*")) }==1 &&
                lines.count { it=="PF250_GUEST_PROBE_COMPLETE" }==1 &&
                lines.none { it.contains("PF250_GUEST_FAILED") || it.contains("PF250_DRAW_FAILED") }
            val summary = lines.filterIndexed { i,_ -> !(begin>=0 && end>begin && i>begin && i<end) }.joinToString("\n")
            val marker = if(good) "PLAYFORGE_ANDROID_253_QEMU_VIRGL_GUEST_DRAW_OK" else "PLAYFORGE_ANDROID_253_QEMU_VIRGL_FAILED"
            return mapOf("status" to if(good) "ok" else "failed",
                "message" to "$marker\nProcess exit: $code\nOutput complete: $drained\nStop reason: $stop\nVerified engine and guest assets: true\nIndependent pixels OK: $pixelOkay; green=$greenCount; reference mismatches=$mismatch\nRGBA SHA256: "+hex(MessageDigest.getInstance("SHA-256").digest(raw))+"\n"+summary.takeLast(48000)+"\nFixed guest offscreen rendering only; Wine D3D11, display scanout and game performance not verified.")
        } finally {
            child?.let { if(it.isAlive) { it.destroyForcibly(); it.waitFor(3,TimeUnit.SECONDS) } }
            if(child?.isAlive != true) work.deleteRecursively()
        }
    }
}
KOTLIN
python3 - "$work/engine-pin.txt" "$work/renderer-pin.txt" <<'PY'
from pathlib import Path
import sys,re
p=Path("android/app/src/main/kotlin/com/playforge/playforge/QemuVirgl251.kt")
s=p.read_text()
digest=Path(sys.argv[1]).read_text().strip()
assert re.fullmatch("[a-f0-9]{64}",digest)
assert s.count("PF252_ENGINE_SHA_PLACEHOLDER")==1
renderer=Path(sys.argv[2]).read_text().strip()
assert re.fullmatch("[a-f0-9]{64}",renderer)
assert s.count("PF253_RENDERER_SHA_PLACEHOLDER")==1
p.write_text(s.replace("PF252_ENGINE_SHA_PLACEHOLDER",digest).replace("PF253_RENDERER_SHA_PLACEHOLDER",renderer))
PY
dart format lib/features/runtime/presentation/runtime_tools_screen.dart
flutter analyze --no-pub
git diff --check
echo PLAYFORGE_253_QEMU_VIRGL_INTEGRATION_PREPARED
