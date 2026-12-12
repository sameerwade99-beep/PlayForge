#!/usr/bin/env bash
set -euo pipefail
repo=sameerwade99-beep/PlayForge-Runtimes
run=49024299847
artifact=16638182338
digest=4261408616b14cbad22bebd375ecaed66b6545ee1f94720233d46eb1cd9f794c
work="$RUNNER_TEMP/virgl250-native"
mkdir -p "$work/evidence" "$work/sources" "$work/lists/partial"
gh api "repos/$repo/actions/runs/$run" > "$work/run.json"
jq -e '.head_sha=="8134b2fceddad61c8963c79498f01523dc8e3b72" and .status=="completed" and .conclusion=="success"' "$work/run.json"
gh api "repos/$repo/actions/artifacts/$artifact" > "$work/artifact.json"
jq -e --arg digest "sha256:$digest" '.id==16638182338 and .expired==false and .digest==$digest and .size_in_bytes==623625 and .workflow_run.id==49024299847' "$work/artifact.json"
curl -fL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 90 --retry 2 --max-filesize 623625 -H "Authorization: Bearer $GH_TOKEN" -H 'Accept: application/vnd.github+json' "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$work/report.zip"
test "$(stat -c %s "$work/report.zip")" = 623625
echo "$digest  $work/report.zip" | sha256sum -c -
unzip -q "$work/report.zip" -d "$work/evidence"
(
  cd "$work/evidence/android-research-only"
  sha256sum -c ../android-research.sha256
  sha256sum -c <<'PINS'
a22b25765401febaca5b8020bfa36cf0921d2d259439fb148bfd1978bcadc28e  libepoxy.so
8a5d30ccb4068ea894287c5e1b0496ad907bdc2974ed9c66c9e651bb6da3ed0c  libvirglrenderer.so
cba4a61f8b864020fff80c7b338b5021bd109ddc886b7e797161bdaf8b5f2f83  pf250d-probe
PINS
)
# Preserve exact corresponding source and license notices for the added libraries.
cat > "$work/sources.list" <<'LIST'
deb-src [signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] https://archive.ubuntu.com/ubuntu noble main universe
LIST
opts=(-o "Dir::Etc::sourcelist=$work/sources.list" -o Dir::Etc::sourceparts=- -o "Dir::State::lists=$work/lists" -o Acquire::Retries=2)
sudo apt-get "${opts[@]}" update
(
  cd "$work/sources"
  apt-get "${opts[@]}" source --download-only libepoxy=1.5.10-1build1 virglrenderer=1.0.0-1ubuntu2
  sha256sum -c "$work/evidence/source-archives.sha256"
  for p in *.dsc; do dpkg-source -x "$p"; done
)
native=android/app/src/main/jniLibs/arm64-v8a
for name in libepoxy.so libvirglrenderer.so libplayforge_virgl250_probe.so; do test ! -e "$native/$name"; done
install -m 644 "$work/evidence/android-research-only/libepoxy.so" "$native/libepoxy.so"
install -m 644 "$work/evidence/android-research-only/libvirglrenderer.so" "$native/libvirglrenderer.so"
install -m 755 "$work/evidence/android-research-only/pf250d-probe" "$native/libplayforge_virgl250_probe.so"
licenses=android/app/src/main/assets/licenses/virgl250
mkdir -p "$licenses"
cp "$work/sources/libepoxy-1.5.10/debian/copyright" "$licenses/libepoxy-copyright"
cp "$work/sources/virglrenderer-1.0.0/debian/copyright" "$licenses/virglrenderer-copyright"
cp "$work/evidence/source-archives.sha256" "$licenses/"
printf '%s\n' 'Research 250D: exact Ubuntu noble source packages libepoxy 1.5.10-1build1 and virglrenderer 1.0.0-1ubuntu2.' 'Corresponding sources, build evidence and probe source are included in the signed 250 build workflow artifact.' 'Native diagnostic only; no QEMU guest GPU acceleration claim.' > "$licenses/SOURCE.txt"
python3 - <<'PY'
from pathlib import Path
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
p=root/"MainActivity.kt"
s=p.read_text()
def one(text,a,b):
    assert text.count(a)==1,(a,text.count(a))
    return text.replace(a,b)
s=one(s,'val permitted = setOf(', 'val permitted = setOf("testNativeVirgl250", ')
anchor='                if (call.method == "testAndroidVulkan") {'
dispatch='''                if (call.method == "testNativeVirgl250") {
                    if (call.arguments != null || !linuxBootForeground || linuxBootProcess != null ||
                        !wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Fixed native probe requires foreground and idle runtime; no arguments accepted", null)
                    } else {
                        Thread {
                            val report = try {
                                VirglProbe250.run(File(applicationInfo.nativeLibraryDir), cacheDir)
                            } catch (e: Exception) {
                                mapOf("status" to "failed", "message" to "PLAYFORGE_ANDROID_250_NATIVE_VIRGL_FAILED: " + e.toString())
                            } finally {
                                wineCandidateBusy.set(false)
                            }
                            runOnUiThread { result.success(report) }
                        }.start()
                    }
                    return@setMethodCallHandler
                }
'''
s=one(s,anchor,dispatch+anchor)
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
s=ui.read_text()
anchor="_quickEnginePanel(),"
card="""Card(
            child: ListTile(
              leading: const Icon(Icons.memory),
              title: Text(t('اختبار VirGL الأصلي 250', 'Test native VirGL 250')),
              subtitle: Text(t('اختبار EGL وVirGL على الجهاز فقط وليس تسريع Wine',
                  'Native EGL and VirGL capability probe only; not guest GPU acceleration')),
              onTap: _busy ? null : () => _x11('testNativeVirgl250'),
            ),
          ),
          """
ui.write_text(one(s,anchor,anchor+"\n          "+card.rstrip()))
g=Path("android/app/build.gradle.kts")
s=g.read_text()
anchor='keepDebugSymbols.add("**/libplayforge_qemu_fixed_sync.so")'
g.write_text(one(s,anchor,anchor+'\n            keepDebugSymbols.add("**/libepoxy.so")\n            keepDebugSymbols.add("**/libvirglrenderer.so")\n            keepDebugSymbols.add("**/libplayforge_virgl250_probe.so")'))
PY
cat > android/app/src/main/kotlin/com/playforge/playforge/VirglProbe250.kt <<'KOTLIN'
package com.playforge.playforge

import java.io.ByteArrayOutputStream
import java.io.File
import java.security.MessageDigest
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean

// Only the exact packaged executable is accepted. No shell, user path, network
// command, downloaded executable or guest VM is involved.
internal object VirglProbe250 {
    private val pins = mapOf(
        "libepoxy.so" to "a22b25765401febaca5b8020bfa36cf0921d2d259439fb148bfd1978bcadc28e",
        "libvirglrenderer.so" to "8a5d30ccb4068ea894287c5e1b0496ad907bdc2974ed9c66c9e651bb6da3ed0c",
        "libplayforge_virgl250_probe.so" to "cba4a61f8b864020fff80c7b338b5021bd109ddc886b7e797161bdaf8b5f2f83"
    )
    private fun sha(file: File): String {
        val md = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { stream ->
            val b = ByteArray(65536)
            while (true) {
                val n = stream.read(b)
                if (n < 0) break
                md.update(b, 0, n)
            }
        }
        return md.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
    }

    fun run(nativeDir: File, privateCache: File): Map<String, String> {
        val dir = nativeDir.canonicalFile
        for ((name, digest) in pins) {
            val file = File(dir, name)
            check(file.canonicalFile.parentFile == dir && file.isFile && sha(file) == digest) {
                "Packaged native library identity mismatch: " + name
            }
        }
        val executable = File(dir, "libplayforge_virgl250_probe.so")
        check(executable.canExecute()) { "Native diagnostic is not executable" }
        val builder = ProcessBuilder(executable.absolutePath)
            .directory(privateCache)
            .redirectErrorStream(true)
        builder.environment().apply {
            clear()
            put("LD_LIBRARY_PATH", dir.absolutePath)
            put("ANDROID_ROOT", "/system")
        }
        val child = builder.start()
        val captured = ByteArrayOutputStream()
        val truncated = AtomicBoolean(false)
        val complete = AtomicBoolean(false)
        val reader = Thread {
            try {
                child.inputStream.use { stream ->
                    val b = ByteArray(4096)
                    while (true) {
                        val n = stream.read(b)
                        if (n < 0) break
                        if (captured.size() + n > 65536) {
                            truncated.set(true)
                            child.destroyForcibly()
                            break
                        }
                        captured.write(b, 0, n)
                    }
                }
                complete.set(true)
            } catch (_: Exception) {
                // An interrupted pipe cannot count as complete evidence.
            }
        }.apply { isDaemon = true; start() }
        var exited = false
        try {
            child.outputStream.close()
            exited = child.waitFor(45, TimeUnit.SECONDS)
        } finally {
            if (child.isAlive) child.destroyForcibly()
            child.waitFor(3, TimeUnit.SECONDS)
            reader.join(3000)
        }
        val outputComplete = complete.get() && !reader.isAlive && !truncated.get()
        val output = if (!reader.isAlive) captured.toString("UTF-8") else "Output reader did not terminate"
        val lines = output.lineSequence().map { it.trim() }.toList()
        val renderer = lines.filter { it.startsWith("PF250D_ANDROID_GL_RENDERER=") }
        val version = lines.filter { it.startsWith("PF250D_ANDROID_GL_VERSION=") }
        val caps = lines.filter { it.matches(Regex("PF250D_VIRGL_CAPS_OK version=[1-9][0-9]* bytes=[1-9][0-9]* nonzero=[1-9][0-9]*")) }
        val good = exited && !child.isAlive && child.exitValue() == 0 && outputComplete &&
            renderer.size == 1 && version.size == 1 && caps.size == 1 &&
            lines.count { it == "PF250D_NATIVE_EGL_PIXEL_OK" } == 1 &&
            lines.count { it == "PF250D_ANDROID_NATIVE_PROBE_OK" } == 1
        val marker = if (good) "PLAYFORGE_ANDROID_250_NATIVE_VIRGL_OK" else "PLAYFORGE_ANDROID_250_NATIVE_VIRGL_FAILED"
        val code = if (child.isAlive) "running" else child.exitValue().toString()
        return mapOf(
            "status" to if (good) "ok" else "failed",
            "message" to ("$marker\nProcess exit: $code\nOutput complete: $outputComplete\nTimed out: " +
                (!exited) + "\nVerified packaged binaries: true\n" + output +
                "\nNative EGL and VirGL capability test only; Wine guest GPU acceleration not verified.")
        )
    }
}
KOTLIN
# Re-run Dart validation after the scoped addition.
dart format lib/features/runtime/presentation/runtime_tools_screen.dart
flutter analyze --no-pub
git diff --check
echo PLAYFORGE_250_NATIVE_VIRGL_INTEGRATION_PREPARED
