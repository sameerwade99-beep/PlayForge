#!/usr/bin/env bash
set -euo pipefail
python3 - "$RUNNER_TEMP" <<'PY'
from pathlib import Path
import json,sys,zipfile,hashlib
t=Path(sys.argv[1])
root=Path("android/app/src/main")
archive=root/"assets/diagnostic/wine263/windows-data.zip"
pins=json.loads((t/"263a-manifest.json").read_text())
ap=pins["assets"]["windows-data.zip"]
with archive.open("rb") as f: assert hashlib.file_digest(f,"sha256").hexdigest()==ap["sha256"]
assert archive.stat().st_size==ap["bytes"]
with zipfile.ZipFile(archive) as z:
    rows=[json.loads(x) for x in z.read("manifest.jsonl").splitlines()]
    assert len(rows)==841 and len({r["path"].casefold() for r in rows})==841
    assert len(z.namelist())==843
    assert set(z.namelist())=={r["path"] for r in rows}|{"manifest.jsonl","README.txt"}
    assert sum(r["path"].startswith("aarch64-windows/") for r in rows)==754
    assert sum(r["origin"]=="260A" for r in rows)==5
total=sum(r["bytes"] for r in rows)
assert 0<total<2*1024**3
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
p=root/"kotlin/com/playforge/playforge/MainActivity.kt"
s=p.read_text()
s=one(s,'val permitted = setOf("testWine263Linkage",','val permitted = setOf("stageWine264Data", "testWine263Linkage",')
anchor='                if (call.method == "testWine263Linkage") {'
dispatch='''                if (call.method == "stageWine264Data") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Another diagnostic is running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        val report = try { stageWine264Data() } finally { wineCandidateBusy.set(false) }
                        runOnUiThread { result.success(report) }
                    }.start()
                    return@setMethodCallHandler
                }
'''
s=one(s,anchor,dispatch+anchor)
method=r'''    private fun stageWine264Data(): Map<String, Any> {
        var temporaryArchive: File? = null
        val report = StringBuilder()
        return try {
            val parent = File(filesDir.canonicalFile, "wine264-reviewed-data")
            check(parent.canonicalPath == parent.absolutePath && (parent.isDirectory || parent.mkdir()))
            val archive = File.createTempFile("windows264-", ".zip", parent)
            temporaryArchive = archive
            val archiveBytes = ARCHIVE_BYTESL
            val archiveSha = "ARCHIVE_SHA"
            val expectedDataBytes = DATA_BYTESL
            val dest = File(parent, "verified-inert-layout")
            check(dest.canonicalPath == dest.absolutePath)
            check(parent.usableSpace >= archiveBytes + (if (dest.exists()) 0L else expectedDataBytes) + 268435456L) { "Insufficient storage for verified data staging" }
            assets.open("diagnostic/wine263/windows-data.zip").use { input ->
                archive.outputStream().use { out ->
                    val buf = ByteArray(65536)
                    var total = 0L
                    while (true) {
                        val n = input.read(buf)
                        if (n < 0) break
                        total += n
                        check(total <= archiveBytes)
                        out.write(buf, 0, n)
                    }
                    check(total == archiveBytes)
                    out.fd.sync()
                }
            }
            check(archive.inputStream().use { candidateComponentHash(it, archiveBytes) } == archiveSha) { "Archive SHA256 mismatch" }
            report.append("PF264A_ARCHIVE_SHA256_OK\n")
            val pins = linkedMapOf<String, NativePrefixStaging.Pin>()
            val caseNames = hashSetOf<String>()
            var bytes = 0L
            var peCount = 0
            java.util.zip.ZipFile(archive).use { zip ->
                val manifest = zip.getEntry("manifest.jsonl") ?: error("Missing manifest")
                check(manifest.size in 1L..1048576L)
                zip.getInputStream(manifest).bufferedReader(Charsets.UTF_8).useLines { lines ->
                    lines.forEach { line ->
                        check(pins.size < 841)
                        val row = org.json.JSONObject(line)
                        val name = row.getString("path")
                        val size = row.getLong("bytes")
                        val hash = row.getString("sha256")
                        check(name.length <= 512 && (name.startsWith("aarch64-windows/") || name.startsWith("share/wine/")) &&
                            !name.contains('\\') && !name.contains(':') &&
                            name.split('/').all { it.isNotEmpty() && it != "." && it != ".." })
                        check(caseNames.add(name.lowercase(java.util.Locale.ROOT)))
                        check(size in 0L..536870912L && hash.matches(Regex("[0-9a-f]{64}")))
                        check(pins.put(name, NativePrefixStaging.Pin(size, hash)) == null)
                        val entry = zip.getEntry(name) ?: error("Missing member: $name")
                        check(!entry.isDirectory && entry.size == size)
                        bytes += size
                        check(bytes <= expectedDataBytes)
                        if (name.startsWith("aarch64-windows/")) peCount++
                    }
                }
                check(pins.size == 841 && peCount == 754 && bytes == expectedDataBytes)
                val seen = hashSetOf<String>()
                val entries = zip.entries()
                while (entries.hasMoreElements()) {
                    val entry = entries.nextElement()
                    check(!entry.isDirectory && seen.add(entry.name))
                    check(entry.name in pins || entry.name == "manifest.jsonl" || entry.name == "README.txt")
                }
                check(seen.size == 843 && seen.containsAll(pins.keys))
            }
            val required = listOf("aarch64-windows/ntdll.dll", "aarch64-windows/apisetschema.dll",
                "aarch64-windows/kernelbase.dll", "aarch64-windows/kernel32.dll", "aarch64-windows/wineboot.exe",
                "aarch64-windows/cmd.exe", "share/wine/wine.inf")
            check(pins.keys.containsAll(required))
            val created = NativePrefixStaging.stage(archive, dest, pins)
            NativePrefixStaging.verify(dest, pins)
            for (name in required) {
                val file = File(dest, name)
                check(file.isFile && file.canonicalPath == file.absolutePath && !file.canExecute())
                report.append("PF264A_REQUIRED_PATH_OK ").append(name).append('\n')
            }
            report.append("PF264A_LAYOUT_CREATED=").append(created).append('\n')
            report.append("PF264A_DATA_FILES_VERIFIED=").append(pins.size).append('\n')
            report.append("PF264A_ARM64_PE_FILES=").append(peCount).append('\n')
            report.append("PF264A_DATA_BYTES=").append(bytes).append('\n')
            report.append("PF264A_INERT_LAYOUT_READY\n")
            report.append("PF264A_WINEBOOT_NOT_AUTHORIZED\n")
            report.append("No PE execution, prefix creation, preloader execution or policy changes.")
            mapOf("status" to "success", "message" to report.toString())
        } catch (e: Exception) {
            mapOf("status" to "failed", "message" to report.toString() + "\nPF264A_DATA_STAGE_FAILED: " + e.toString())
        } finally {
            temporaryArchive?.delete()
        }
    }

'''
method=method.replace("ARCHIVE_BYTESL",str(ap["bytes"])+"L").replace('"ARCHIVE_SHA"','"'+ap["sha256"]+'"').replace("DATA_BYTESL",str(total)+"L")
assert "PF264A_ARCHIVE_SHA256_OK" in method and "PF264A_DATA_BYTES=" in method
s=one(s,'    private fun testWine263Linkage(): Map<String, Any> {',method+'    private fun testWine263Linkage(): Map<String, Any> {')
assert 'PLAYFORGE_NATIVE_PREFIX_BLOCKED_MEMORY' in s and 'PLAYFORGE_WINE11_PREFIX_BLOCKED_MEMORY' in s and 'result.error("SECURITY_REVIEW",' in s
# Correct literal newline formatting in the previous report.
s=s.replace('PF263A_INERT_ASSETS_VERIFIED=2\\\\n','PF263A_INERT_ASSETS_VERIFIED=2\\n')
s=s.replace('append("\\\\nExit: ")','append("\\nExit: ")').replace('"\\\\nNo PE, WineBoot or preloader execution."','"\\nNo PE, WineBoot or preloader execution."')
p.write_text(s)
p=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
s=p.read_text()
card="""          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('تجهيز بيانات Windows 264A', 'Stage reviewed Windows data 264A')),
            subtitle: Text(t('تحقق وتجهيز آمن للملفات فقط؛ لا تشغيل', 'Verify and stage bundled Windows data; no execution')),
            trailing: _x11Operation == 'stageWine264Data' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('stageWine264Data'),
          )),"""
p.write_text(one(s,"_quickEnginePanel(),","_quickEnginePanel(),\n"+card))
(t/"264a-data-pins.json").write_text(json.dumps({"archive":ap,"files":841,"pe":754,"bytes":total},indent=2)+"\n")
PY
dart format lib/features/runtime/presentation/runtime_tools_screen.dart
flutter analyze --no-pub
git diff --check
echo PF264A_INERT_DATA_STAGING_INTEGRATED
