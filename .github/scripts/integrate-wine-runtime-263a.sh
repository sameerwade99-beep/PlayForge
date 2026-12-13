#!/usr/bin/env bash
set -euo pipefail
repo=sameerwade99-beep/PlayForge-Runtimes
for item in '49168131784 research-262b-normalized-native-candidate 262b' '49168638025 research-262c-android-path-contract-report 262c' '49169510579 research-262d2-preloader-direct-link-report 262d2'; do
  read -r run artifact dir <<< "$item"
  mkdir -p "$RUNNER_TEMP/$dir"
  gh run download "$run" -R "$repo" -n "$artifact" -D "$RUNNER_TEMP/$dir"
done
(cd "$RUNNER_TEMP/262b"; sha256sum --strict -c SHA256SUMS)
(cd "$RUNNER_TEMP/262c"; sha256sum --strict -c candidate.sha256)
d=android/app/src/main
cat > "$d/cpp/wine263_linkage.c" <<'C'
#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <limits.h>
int main(void) {
    setvbuf(stdout, NULL, _IONBF, 0);
    char dir[PATH_MAX], path[PATH_MAX];
    ssize_t len=readlink("/proc/self/exe",dir,sizeof(dir)-1);
    if(len<=0 || len >= (ssize_t)sizeof(dir)-1) return 3;
    dir[len]=0;
    char *slash=strrchr(dir,'/');
    if(!slash) return 3;
    *slash=0;
    const char *names[]={"libplayforge_ntdll260.so","libplayforge_wine262_win32u.so","libplayforge_wine262_winevulkan.so"};
    void *handles[3]={0};
    int failures=0;
    for(unsigned i=0;i<3;i++) {
        if(snprintf(path,sizeof(path),"%s/%s",dir,names[i]) >= (int)sizeof(path)) return 3;
        dlerror();
        handles[i]=dlopen(path,RTLD_NOW|RTLD_LOCAL);
        if(!handles[i]) {
            const char *err=dlerror();
            printf("PF263A_DLOPEN_FAILED %s: %s\n",names[i],err?err:"unknown");
            failures++;
        } else printf("PF263A_DLOPEN_OK %s\n",names[i]);
    }
    printf("PF263A_DLOPEN_FAILURES=%d\n",failures);
    if(!failures) puts("PF263A_NATIVE_LINKAGE_OK");
    /* No calls into Wine exports, no PE, no WineBoot, no preloader execution. */
    return failures?2:0;
}
C
NDK=$(find "$ANDROID_HOME/ndk" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1)
"$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android31-clang" -std=c11 -Wall -Wextra -Werror -fPIE -pie -Wl,-z,max-page-size=16384,-z,noexecstack "$d/cpp/wine263_linkage.c" -ldl -o "$d/jniLibs/arm64-v8a/libplayforge_wine263_linkage.so"
python3 - "$RUNNER_TEMP" <<'PY'
from pathlib import Path
import hashlib,json,sys,shutil,re
t=Path(sys.argv[1])
root=Path("android/app/src/main")
native=root/"jniLibs/arm64-v8a"
assets=root/"assets/diagnostic/wine263"
assets.mkdir(parents=True,exist_ok=False)
def sha(p):
    with p.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
b=t/"262b"; c=t/"262c"; d=t/"262d2"
link=json.loads((b/"linkage.json").read_text())
assert link["native_count"]==27
crows={r["name"]:r for r in json.loads((c/"candidate-manifest.json").read_text())}
assert set(crows)=={"libplayforge_ntdll260.so","libplayforge_wine260.so","libplayforge_wineserver260.so"}
pins={}
for r in link["native"]:
    name=r["file"]
    assert re.fullmatch(r"libplayforge_[a-zA-Z0-9_]+\.so",name)
    src=b/"native-apk-candidates"/name
    assert sha(src)==r["sha256"] and src.stat().st_size==r["bytes"]
    if name in crows:
        src=c/"candidate"/name
        assert sha(src)==crows[name]["sha256"] and src.stat().st_size==crows[name]["bytes"]
        if name!="libplayforge_ntdll260.so": assert sha(src)==r["sha256"]
    # The existing APK security hold permits only the original WineServer.
    # Keep the new server in the research artifact, not in this APK.
    if name=="libplayforge_wineserver260.so":
        assert not (native/name).exists()
        print("PF263A3_NEW_WINESERVER_EXCLUDED")
        continue
    dest=native/name
    if dest.exists():
        assert name in {"libplayforge_wine260.so","libplayforge_ntdll260.so"}
        # Prior version-only candidate is superseded, not the original Wine runtime.
        assert sha(dest) in {"1c658540b34b19fe6358b4c12a76b8ae8884236f45a884690a5c2c52ab6e6021","ef8b93d1bb2da6e4e5b0330eb15932e57d99d699f2d7b6d55d33a1e89b358815"}
    shutil.copyfile(src,dest)
    pins[name]=dict(sha256=sha(dest),bytes=dest.stat().st_size)
probe=native/"libplayforge_wine263_linkage.so"
pins[probe.name]=dict(sha256=sha(probe),bytes=probe.stat().st_size)
pre=d/"preloader-static-pie.unexecuted"
assert sha(pre)=="072d5b1700926cee9726831cdf94132f45952472adf0c2bd259b3d2072bf67cc" and pre.stat().st_size==39368
data=b/"arm64-windows-data262.zip"
assert sha(data)==link["data_sha256"]
shutil.copyfile(pre,assets/"preloader.bin")
shutil.copyfile(data,assets/"windows-data.zip")
assetpins={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in assets.iterdir()}
manifest=dict(native=pins,assets=assetpins,scope="Fixed native dlopen diagnostic only. New WineServer excluded from APK. Preloader and Windows archive inert, no extraction, WineBoot or PE execution.")
(t/"263a-manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
lic=root/"assets/licenses/wine263"
lic.mkdir(parents=True,exist_ok=False)
for n in ("COPYING.LIB","262c-complete.patch","candidate-manifest.json"):
    shutil.copyfile(c/n,lic/n)
shutil.copyfile(b/"linkage.json",lic/"linkage.json")
shutil.copyfile(d/"preloader-comparison.json",lic/"preloader-comparison.json")
(lic/"SOURCE.txt").write_text("Wine 11.0 upstream db11d0fe6a169c457e23d007e20404643d067aa8; source and build records: https://github.com/sameerwade99-beep/PlayForge-Runtimes/actions/runs/49168638025 and https://github.com/sameerwade99-beep/PlayForge-Runtimes/actions/runs/49168131784 and https://github.com/sameerwade99-beep/PlayForge-Runtimes/actions/runs/49169510579\n")
p=root/"kotlin/com/playforge/playforge/MainActivity.kt"
s=p.read_text()
# Update only the old isolated candidate's version-test pin; original Wine is unchanged.
s=one(s,"ef8b93d1bb2da6e4e5b0330eb15932e57d99d699f2d7b6d55d33a1e89b358815",pins["libplayforge_ntdll260.so"]["sha256"])
s=one(s,"2899720L",str(pins["libplayforge_ntdll260.so"]["bytes"])+"L")
s=one(s,'val permitted = setOf("testNativeWine260Version",','val permitted = setOf("testWine263Linkage", "testNativeWine260Version",')
anchor='                if (call.method == "testNativeWine260Version") {'
dispatch='''                if (call.method == "testWine263Linkage") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Another diagnostic is running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        val report = try { testWine263Linkage() } finally { wineCandidateBusy.set(false) }
                        runOnUiThread { result.success(report) }
                    }.start()
                    return@setMethodCallHandler
                }
'''
s=one(s,anchor,dispatch+anchor)
method='''    private fun testWine263Linkage(): Map<String, Any> {
        var child: Process? = null
        var workspace: File? = null
        val report = StringBuilder()
        return try {
            fun hash(input: java.io.InputStream): String {
                val d = java.security.MessageDigest.getInstance("SHA-256")
                input.use { stream ->
                    val buf = ByteArray(65536)
                    while (true) {
                        val n = stream.read(buf)
                        if (n < 0) break
                        d.update(buf, 0, n)
                    }
                }
                return d.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
            }
            val pins = mapOf(
'''+',\n'.join('                "'+n+'" to ("'+r["sha256"]+'" to '+str(r["bytes"])+'L)' for n,r in sorted(pins.items()))+'''
            )
            val root = File(applicationInfo.nativeLibraryDir).canonicalFile
            for ((name, pin) in pins) {
                val f = File(root, name)
                check(f.isFile && f.canonicalFile.parentFile == root && f.length() == pin.second && hash(f.inputStream()) == pin.first) { "Native hash mismatch: $name" }
            }
            report.append("PF263A_NATIVE_FILES_VERIFIED=").append(pins.size).append('\\n')
            val assetPins = mapOf(
'''+',\n'.join('                "'+n+'" to "'+r["sha256"]+'"' for n,r in sorted(assetpins.items()))+'''
            )
            for ((name, pin) in assetPins) {
                check(hash(assets.open("diagnostic/wine263/$name")) == pin) { "Asset hash mismatch: $name" }
            }
            report.append("PF263A_INERT_ASSETS_VERIFIED=2\\\\n")
            val dir = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "wine263-link-").toFile()
            workspace = dir
            val log = File(dir, "report.txt")
            val builder = ProcessBuilder(File(root, "libplayforge_wine263_linkage.so").absolutePath)
                .directory(dir).redirectErrorStream(true).redirectOutput(log)
            builder.environment().clear()
            builder.environment()["PATH"] = "/system/bin"
            builder.environment()["HOME"] = dir.absolutePath
            builder.environment()["TMPDIR"] = dir.absolutePath
            val running = builder.start()
            child = running
            running.outputStream.close()
            val done = running.waitFor(15, java.util.concurrent.TimeUnit.SECONDS)
            if (!done) running.destroyForcibly()
            check(log.length() <= 16384L)
            val output = log.readText(Charsets.UTF_8)
            val code = if (done) running.exitValue() else -1
            report.append(output).append("\\\\nExit: ").append(code)
            val ok = done && code == 0 && output.lines().contains("PF263A_NATIVE_LINKAGE_OK") &&
                output.lines().count { it.startsWith("PF263A_DLOPEN_OK ") } == 3
            mapOf("status" to if (ok) "success" else "failed", "message" to report.toString() + "\\\\nNo PE, WineBoot or preloader execution.")
        } catch (e: Exception) {
            mapOf("status" to "failed", "message" to report.toString() + "\\\\nPF263A_DIAGNOSTIC_FAILED: " + e.toString())
        } finally {
            child?.destroyForcibly()
            workspace?.deleteRecursively()
        }
    }

'''
s=one(s,'    private fun nativeWine260VersionProbe(): String {',method+'    private fun nativeWine260VersionProbe(): String {')
assert 'PLAYFORGE_NATIVE_PREFIX_BLOCKED_MEMORY' in s and 'PLAYFORGE_WINE11_PREFIX_BLOCKED_MEMORY' in s and 'result.error("SECURITY_REVIEW",' in s
p.write_text(s)
p=Path("android/app/build.gradle.kts")
s=p.read_text()
anchor='keepDebugSymbols.add("**/libplayforge_ntdll260.so")'
s=one(s,anchor,anchor+''.join('\n            keepDebugSymbols.add("**/'+n+'")' for n in sorted(pins) if n not in {"libplayforge_ntdll260.so","libplayforge_wine260.so"}))
p.write_text(s)
p=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
s=p.read_text()
s=one(s,"Test native Wine loader 260B","Test native Wine loader (updated candidate)")
s=one(s,"اختبار محمل Wine الجديد 260B","اختبار إصدار محمل Wine المعدّل")
card="""          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('اختبار ربط مكتبات Wine 263A', 'Test Wine native linkage 263A')),
            subtitle: Text(t('فحص البصمات والتحميل الديناميكي فقط', 'Verify bundled hashes and fixed native library loading; no WineBoot')),
            trailing: _x11Operation == 'testWine263Linkage' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testWine263Linkage'),
          )),"""
p.write_text(one(s,"_quickEnginePanel(),","_quickEnginePanel(),\n"+card))
PY
dart format lib/features/runtime/presentation/runtime_tools_screen.dart
flutter analyze --no-pub
git diff --check
echo PF263A_PACKAGE_INTEGRATED
