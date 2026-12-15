#!/usr/bin/env bash
set -euo pipefail
work="$RUNNER_TEMP/winevirgl255"
mkdir -p "$work/portable"
repo=sameerwade99-beep/PlayForge-Runtimes
gh api "repos/$repo/actions/runs/49119101516" > "$work/run.json"
jq -e '.id==49119101516 and .head_sha=="585bebabf1e110d05099d9548e59c69cce1ff845" and .conclusion=="success"' "$work/run.json"
gh api "repos/$repo/actions/artifacts/16678043832" > "$work/artifact.json"
jq -e '.id==16678043832 and .name=="wine11-255c-portable-fl101-guest" and .workflow_run.id==49119101516 and .expired==false and .size_in_bytes==17370522 and .digest=="sha256:474b290cc83a979de8b99b9f6a88499463ce8fdc4df968f907e1ab23a4fb4993"' "$work/artifact.json"
curl -fL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 240 --retry 2 --max-filesize 17370522 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/16678043832/zip" -o "$work/portable.zip"
test "$(stat -c %s "$work/portable.zip")" = 17370522
echo "474b290cc83a979de8b99b9f6a88499463ce8fdc4df968f907e1ab23a4fb4993  $work/portable.zip" | sha256sum -c -
python3 - "$work" <<'PY255'
import pathlib,sys,zipfile
w=pathlib.Path(sys.argv[1])
names={"gui187-bootstrap.cpio.gz","GUI187_BOOTSTRAP_SHA256","255b-proof.json","249-d3d11-rgba.bin","250c-d3d11-rgba.bin","250c-d3d11-proof.txt","pf249-d3d11.c","init-gui","255c-portable-manifest.json","SHA256SUMS"}
with zipfile.ZipFile(w/"portable.zip") as z:
    assert len(z.namelist())==len(names) and set(z.namelist())==names
    for n in names:
        assert 0<z.getinfo(n).file_size<134217728
        (w/"portable"/n).write_bytes(z.read(n))
PY255
(cd "$work/portable"; sha256sum --strict -c SHA256SUMS; gzip -t gui187-bootstrap.cpio.gz)
dest=android/app/src/main/assets/diagnostic/winevirgl255
mkdir -p "$dest/firmware"
fixture="$RUNNER_TEMP/wine11-170-fixture"
(cd "$fixture"; sha256sum -c BUNDLE_SHA256SUMS)
install -m 644 "$fixture/bzImage" "$dest/kernel"
for f in bios-256k.bin linuxboot.bin linuxboot_dma.bin; do install -m 644 "$fixture/firmware/$f" "$dest/firmware/$f"; done
for f in kvmvapic.bin vgabios-virtio.bin; do install -m 644 "android/app/src/main/assets/diagnostic/virgl251/firmware/$f" "$dest/firmware/$f"; done
python3 - "$work" "$dest" <<'PY'
import sys,json,hashlib
from pathlib import Path
w,d=map(Path,sys.argv[1:])
p=w/"portable"
m=json.loads((p/"255c-portable-manifest.json").read_text())
assert m["source_run"]==49117905405 and m["source_artifact"]==16678441012
assert m["source_commit"]=="0335e20670f974a58cfc1027660999b187d29181"
assert m["feature_level"]=="10_1" and m["shader_model"]=="4_1" and m["android_gpu_acceleration_verified"] is False
boot=(p/"gui187-bootstrap.cpio.gz").read_bytes()
assert len(boot)==m["bootstrap_bytes"]==17373747
assert hashlib.sha256(boot).hexdigest()==m["bootstrap_sha256"]=="39cfc0005589ead3c04a438525152b06067ee0dcf178053a4e74d30ec2c21c1e"
raw=(p/"250c-d3d11-rgba.bin").read_bytes()
assert raw==(p/"249-d3d11-rgba.bin").read_bytes() and len(raw)==m["reference_bytes"]==16384
assert hashlib.sha256(raw).hexdigest()==m["reference_sha256"]=="1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634"
proof=json.loads((p/"255b-proof.json").read_text())
assert proof["wine"]=="11.0" and proof["feature_level"]=="10_1" and proof["shader_model"]=="4_1" and proof["baseline_feature_level"]=="11_0"
assert proof["serial_disk_match"] is True and proof["triangle_pixels"]==1352 and proof["android_gpu_acceleration_verified"] is False
assert proof["sha256"]==m["reference_sha256"]
assert "--draw-10-1" in (p/"init-gui").read_text()
(d/"initramfs.bin").write_bytes(boot)
(d/"reference-d3d11-rgba.bin").write_bytes(raw)
pins={str(f.relative_to(d)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(d.rglob("*")) if f.is_file()}
(w/"asset-pins.json").write_text(json.dumps(pins,indent=2)+"\n")
PY
cat > android/app/src/main/kotlin/com/playforge/playforge/WineVirgl255.kt <<'KOTLIN'
package com.playforge.playforge

import android.content.res.AssetManager
import android.util.Base64
import java.io.ByteArrayOutputStream
import java.io.File
import java.security.MessageDigest
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean

internal object WineVirgl255 {
    private val nativePins = mapOf(
        "libepoxy.so" to "a22b25765401febaca5b8020bfa36cf0921d2d259439fb148bfd1978bcadc28e",
        "libvirglrende253.so" to "PF253_RENDERER_SHA_PLACEHOLDER",
        "libplayforge_qemu_virgl251.so" to "PF252_ENGINE_SHA_PLACEHOLDER"
    )
    private val guestPins = mapOf(
        PF254_ASSET_PINS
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
    fun run(nativeDir: File, cache: File, assets: AssetManager, source: File, preboot: () -> Boolean,
            okay: () -> Boolean, start: (ProcessBuilder) -> Process): Map<String,String> {
        check(preboot() && cache.usableSpace >= 10737418240L) { "Resource/foreground gate" }
        val dir = nativeDir.canonicalFile
        for ((name, digest) in nativePins) {
            val f = File(dir,name)
            check(f.isFile && f.canonicalFile.parentFile == dir && sha(f) == digest) { "Native identity: $name" }
        }
        val work = java.nio.file.Files.createTempDirectory(cache.toPath(), "winevirgl255-").toFile()
        var child: Process? = null
        try {
            for ((name,digest) in guestPins) {
                check(okay()) { "Staging resource gate" }
                val f = File(work,name)
                f.parentFile?.mkdirs()
                val assetName = if (name == "initramfs.gz") "initramfs.bin" else name
                assets.open("diagnostic/winevirgl255/$assetName").use { input ->
                    f.outputStream().use { output -> input.copyTo(output) }
                }
                check(sha(f) == digest) { "Guest asset identity: $name" }
            }
            val disk = File(work,"wine-root.ext4")
            check(source.isFile && source.length()==1453540373L && source.canonicalPath==source.absolutePath)
            val sourceDigest = "2e080b53d4af88a96215221e9a987735730ae9dbc558cb6df6432252bc36fa85"
            check(sha(source)==sourceDigest) { "Original compressed disk mismatch" }
            val deadlineStage=android.os.SystemClock.elapsedRealtime()+300000L
            val md=MessageDigest.getInstance("SHA-256")
            var total=0L
            java.util.zip.GZIPInputStream(source.inputStream().buffered(),1048576).use { input ->
                java.io.FileOutputStream(disk).use { out ->
                    val buf=ByteArray(1048576)
                    while(true) {
                        check(okay() && android.os.SystemClock.elapsedRealtime()<deadlineStage)
                        val n=input.read(buf)
                        if(n<0) break
                        check(n>0 && total+n<=8589934592L)
                        out.write(buf,0,n); md.update(buf,0,n); total+=n
                    }
                    out.fd.sync()
                }
            }
            val diskDigest="467c81100a15d1ecbb103d47f9b2b9e945a76108f9b9a653d160ad039098ab6b"
            check(total==8589934592L && disk.length()==total && hex(md.digest())==diskDigest && sha(disk)==diskDigest) { "Private disk integrity" }
            check(preboot()) { "Preboot resource gate: 4 GiB guest requires 6 GiB available host RAM" }
            val exe = File(dir,"libplayforge_qemu_virgl251.so")
            check(exe.canExecute())
            val builder = ProcessBuilder(exe.absolutePath,
                "-no-user-config","-L",File(work,"firmware").absolutePath,
                "-bios","bios-256k.bin","-machine","pc","-accel","tcg,thread=single",
                "-cpu","max,vendor=GenuineIntel,family=6,model=60,stepping=3","-smp","1","-m","4096",
                "-nodefaults","-device","virtio-vga-gl","-display","egl-headless,gl=es",
                "-monitor","none","-serial","stdio","-nic","none","-no-reboot",
                "-kernel",File(work,"kernel").absolutePath,
                "-initrd",File(work,"initramfs.gz").absolutePath,
                "-global","apic.vapic=off","-drive","file="+disk.absolutePath+",format=raw,if=ide","-append","console=ttyS0 rdinit=/init panic=1")
                .directory(work).redirectErrorStream(true)
            builder.environment().apply {
                clear()
                put("PATH","/system/bin")
                put("HOME",work.absolutePath)
                put("TMPDIR",work.absolutePath)
                put("ANDROID_ROOT","/system")
                put("LD_LIBRARY_PATH",dir.absolutePath)
                put("PLAYFORGE_FIXED_SYNC_IO","1")
                put("PLAYFORGE_LARGE_DISK_PATH",disk.absolutePath)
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
                            if (captured.size()+n > 2097152) { overflow.set(true); p.destroyForcibly(); break }
                            captured.write(b,0,n)
                        }
                    }
                    complete.set(true)
                } catch (_: Exception) {}
            }.apply { isDaemon = true; start() }
            val deadline = android.os.SystemClock.elapsedRealtime()+900000L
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
            val lines = text.lineSequence().map { line ->
                val clean=line.trim().replace("\u001b[?25h","").replace("\u001b[?25l","")
                Regex("(PLAYFORGE_VM_[A-Z0-9_]+)(?:\\[\\s*\\d+\\.\\d+\\]\\s+[^\\r\\n]*)?").matchEntire(clean)?.groupValues?.get(1) ?: clean
            }.toList()
            val begin = lines.indexOf("PF254_WINE_RGBA_BEGIN")
            val end = lines.indexOf("PF254_WINE_RGBA_END")
            var decodeFailed = false
            val raw = try {
                if (begin >= 0 && end > begin && lines.count { it == "PF254_WINE_RGBA_BEGIN" } == 1 &&
                    lines.count { it == "PF254_WINE_RGBA_END" } == 1)
                    Base64.decode(lines.subList(begin+1,end).joinToString(""),Base64.DEFAULT)
                else ByteArray(0)
            } catch (_: IllegalArgumentException) { decodeFailed = true; ByteArray(0) }
            val reference = File(work,"reference-d3d11-rgba.bin").readBytes()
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
                pixelOkay = greenCount==1352 && blueCount==2744 &&
                    pixelAt(raw,0,blue) && pixelAt(raw,32*64+32,green) && mismatch==0 &&
                    lines.dropWhile { it!="PF250C_GLX_VIRGL_OK" }.count { it=="PF249_D3D11_TRIANGLE_OK green_pixels=$greenCount" }==1
            }
            val host = lines.filter { it.startsWith("PF251_ANDROID_QEMU_RENDERER=") }
            val guest = lines.filter { it.startsWith("OpenGL renderer string:") && it.contains("virgl",ignoreCase=true) }
            val wine = lines.filter { it.contains("trace:d3d:") && it.contains("GL_RENDERER:") }
            val required = listOf("PLAYFORGE_VM_ROOT_DISK_MOUNT_OK","PLAYFORGE_VM_WINE_VERSION_OK","PLAYFORGE_VM_WINE_PREFIX_OK","PLAYFORGE_VM_PE64_ARITHMETIC_OK","PF249_D3D11_GUEST_READBACK_OK","PF250C_DRM_MODULES_LOADED","PF250C_DRM_READY","PF250C_GLX_VIRGL_OK","PF255B_FEATURE_10_1_CONFIRMED","PF250C_WINE_VIRGL_DRAW_OK","PF254_WINE_RGBA_BEGIN","PF254_WINE_RGBA_END","PF254_WINE_GUEST_COMPLETE","PLAYFORGE_VM_WINE_FIXED_TESTS_OK")
            val ordered = required.all { m -> lines.count { it==m }==1 } && required.map { lines.indexOf(it) }.zipWithNext().all { it.first < it.second }
            val unchanged=sha(source)==sourceDigest
            val drained = complete.get() && !overflow.get() && !reader.isAlive
            val code = if(p.isAlive) -999 else p.exitValue()
            val good = stop.isEmpty() && code==0 && drained && pixelOkay &&
                host.size==1 && host[0].contains("Adreno",ignoreCase=true) &&
                guest.size==1 && guest.all { it.contains("Adreno",true) && !it.contains("llvmpipe",true) && !it.contains("softpipe",true) } &&
                wine.isNotEmpty() && wine.all { it.contains("virgl",true) && it.contains("Adreno",true) && !it.contains("llvmpipe",true) && !it.contains("softpipe",true) } &&
                lines.count { it=="PF251_ANDROID_QEMU_EGL_PIXEL_OK" }==1 &&
                lines.count { it=="PF251C_VIRGL_CALLBACK_INIT_RESULT=0" }==1 &&
                lines.any { it.startsWith("PF252A_ANDROID_GL_LIMITS ") } &&
                ordered && lines.count { it.startsWith("PF255_FEATURE_REQUEST=") }==6 &&
                lines.count { it.startsWith("PF249_D3D11_ADAPTER ") && it.contains("feature=a100 ") }==1 && unchanged && lines.any { it.contains("reboot: Power down") } &&
                lines.none { it.contains("Kernel panic") || it.contains("PLAYFORGE_VM_WINE_FAILED") || it.contains("PF250C_MODULE_LOAD_FAILED") }
            val rgbaState = when {
                begin < 0 || end < 0 -> "MISSING_BOUNDARY"
                end <= begin || lines.count { it == "PF254_WINE_RGBA_BEGIN" } != 1 ||
                    lines.count { it == "PF254_WINE_RGBA_END" } != 1 -> "INVALID_BOUNDARIES"
                decodeFailed -> "DECODE_FAILED"
                raw.isEmpty() -> "EMPTY"
                raw.size != 16384 -> "INVALID_SIZE"
                reference.size != 16384 -> "INVALID_REFERENCE"
                else -> "COMPARED"
            }
            val pixelReport = if (rgbaState == "COMPARED")
                "$pixelOkay; green=$greenCount; reference mismatches=$mismatch"
            else "false; comparison skipped"
            val details = if (good) "" else buildString {
                append("RGBA state: $rgbaState; bytes=${raw.size}\n")
                append("Missing markers: ${required.filterNot { it in lines }}\n")
                // Reserve space for the draw and probes even after verbose module loading.
                val selected = linkedSetOf<String>()
                fun include(limit: Int, matches: (String) -> Boolean) {
                    lines.asSequence().filter(matches).distinct().take(limit).forEach { selected.add(it) }
                }
                include(3) { it.startsWith("PF249_FAILED ") || it.startsWith("PF250C_MODULE_LOAD_FAILED") }
                include(6) { it.startsWith("PF255_FEATURE_REQUEST=") }
                include(3) { it.startsWith("PF249_D3D11_ADAPTER ") || it.startsWith("PF255B_") }
                include(5) { it.contains(":err:d3d") || it.contains("Failed to create command stream") }
                include(7) { it.startsWith("PF250C_") && !it.startsWith("PF250C_MODULE_LOADED ") ||
                    it.startsWith("PF249_D3D11_TRIANGLE_OK") || it.startsWith("PF254_") }
                selected.forEach {
                    val excerpt = if (it.length <= 200) it else it.take(157) + "..." + it.takeLast(40)
                    append("Diagnostic | $excerpt\n")
                }
            }
            val summary = lines.filterIndexed { i,_ -> !(begin>=0 && end>begin && i>begin && i<end) }.joinToString("\n")
            val marker = if(good) "PLAYFORGE_ANDROID_255_WINE_D3D11_VIRGL_OK" else "PLAYFORGE_ANDROID_255_WINE_D3D11_VIRGL_FAILED"
            return mapOf("status" to if(good) "ok" else "failed",
                "message" to "$marker\nProcess exit: $code\nOutput complete: $drained\nStop reason: $stop\nVerified engine and guest assets: true\nOriginal disk unchanged: $unchanged\nOrdered proof: $ordered\n${details}Wine renderer: $wine\nIndependent pixels OK: $pixelReport\nRGBA SHA256: "+hex(MessageDigest.getInstance("SHA-256").digest(raw))+"\n"+summary.takeLast(48000)+"\nFixed offline Wine D3D11 FL10_1 SM4_1 offscreen proof only; display scanout and game performance not verified.")
        } finally {
            child?.let { if(it.isAlive) { it.destroyForcibly(); it.waitFor(3,TimeUnit.SECONDS) } }
            if(child?.isAlive != true) work.deleteRecursively()
        }
    }
}
KOTLIN

python3 - "$work" <<'PY'
import sys,json
from pathlib import Path
w=Path(sys.argv[1])
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
p=root/"WineVirgl255.kt"
s=p.read_text()
pins=json.loads((w/"asset-pins.json").read_text())
s=s.replace("PF254_ASSET_PINS",",\n        ".join('"'+("initramfs.gz" if n=="initramfs.bin" else n)+'" to "'+h+'"' for n,h in pins.items()))
for token,name in [("PF252_ENGINE_SHA_PLACEHOLDER","engine-pin.txt"),("PF253_RENDERER_SHA_PLACEHOLDER","renderer-pin.txt")]:
    assert s.count(token)==1
    s=s.replace(token,(w.parent/"qemu251"/name).read_text().strip())
p.write_text(s)
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
p=root/"MainActivity.kt"
s=p.read_text()
s=one(s,'val permitted = setOf("testWineVirgl254",','val permitted = setOf("testWineVirgl255", "testWineVirgl254",')
anchor='                if (call.method == "testWineVirgl254") {'
dispatch='''                if (call.method == "testWineVirgl255") {
                    if (call.arguments != null || !linuxBootForeground || linuxBootProcess != null ||
                        !wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Fixed guest probe requires foreground and idle runtime; no arguments accepted", null)
                    } else {
                        Thread {
                            var owned: Process? = null
                            val report = try {
                                WineVirgl255.run(
                                    File(applicationInfo.nativeLibraryDir), cacheDir, assets, raw170Source(),
                                    {
                                        val info=android.app.ActivityManager.MemoryInfo()
                                        (getSystemService(ACTIVITY_SERVICE) as android.app.ActivityManager).getMemoryInfo(info)
                                        synchronized(linuxBootLock) { linuxBootForeground } && !info.lowMemory && info.availMem>=6442450944L && (getSystemService(POWER_SERVICE) as android.os.PowerManager).currentThermalStatus<3
                                    },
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
                                mapOf("status" to "failed", "message" to "PLAYFORGE_ANDROID_255_WINE_D3D11_VIRGL_FAILED: " + e.toString())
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
              title: Text(t('اختبار Wine VirGL 255 (FL10_1)', 'Test Wine VirGL 255 (FL10_1)')),
              subtitle: Text(t('اختبار يدوي دون اتصال؛ 10 GiB مساحة و6 GiB ذاكرة متاحة',
                  'Manual offline fixed Wine D3D11 probe; 10 GiB free disk, 6 GiB available RAM')),
              onTap: _busy ? null : () => _x11('testWineVirgl255'),
            ),
          ),"""
p.write_text(one(s,anchor,anchor+"\n          "+card))
PY
dart format lib/features/runtime/presentation/runtime_tools_screen.dart
flutter analyze --no-pub
git diff --check
echo PLAYFORGE_255_WINE_VIRGL_INTEGRATION_PREPARED
