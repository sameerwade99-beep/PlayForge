#!/usr/bin/env bash
set -euo pipefail
src=android/app/src/main/cpp/anon_memory259.c
native=android/app/src/main/jniLibs/arm64-v8a/libplayforge_anon_memory259.so
cat > "$src" <<'C'
#define _GNU_SOURCE
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>
int main(void) {
    setvbuf(stdout, NULL, _IONBF, 0);
    puts("PF259B_FIXED_ANONYMOUS_MEMORY_TEST");
#if !defined(__aarch64__)
    puts("PF259B_UNSUPPORTED_ARCH");
    return 4;
#else
    long page = sysconf(_SC_PAGESIZE);
    if (page < 4096 || page > 65536) return 4;
    printf("PF259B_PAGE_SIZE=%ld\n", page);
    void *mem = mmap(NULL, (size_t)page, PROT_READ|PROT_WRITE,
                     MAP_PRIVATE|MAP_ANONYMOUS, -1, 0);
    if (mem == MAP_FAILED) { printf("PF259B_ANON_MMAP_FAILED errno=%d\n", errno); return 2; }
    /* Fixed, internal AArch64 function: BTI c; mov w0,#42; ret.
       No file contents, user data, or alternate path after denial. */
    const uint32_t code[] = {0xd503245fu, 0x52800540u, 0xd65f03c0u};
    memcpy(mem, code, sizeof(code));
    __builtin___clear_cache((char*)mem, (char*)mem+sizeof(code));
    errno=0;
    int rc=mprotect(mem,(size_t)page,PROT_READ|PROT_EXEC);
    int saved=errno;
    printf("ANON_RW_TO_RX mprotect rc=%d errno=%d (%s)\n",rc,saved,strerror(saved));
    if (rc != 0) {
        munmap(mem,(size_t)page);
        puts("PF259B_ANON_RX_REFUSED");
        return 2;
    }
    __builtin___clear_cache((char*)mem, (char*)mem+sizeof(code));
    int (*fn)(void) = (int (*)(void))mem;
    int value=fn();
    printf("PF259B_FIXED_FUNCTION_RETURN=%d\n",value);
    if (munmap(mem,(size_t)page)!=0) return 3;
    if (value!=42) return 3;
    puts("PF259B_ANON_EXEC_OK");
    return 0;
#endif
}
C
NDK=$(find "$ANDROID_HOME/ndk" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1)
TOOL="$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin"
"$TOOL/aarch64-linux-android31-clang" -std=c11 -Wall -Wextra -Werror -fPIE -pie -Wl,-z,max-page-size=16384,-z,noexecstack "$src" -o "$native"
"$TOOL/llvm-readelf" -W -h -l -d "$native" > "$RUNNER_TEMP/anon259-elf.txt"
grep -q AArch64 "$RUNNER_TEMP/anon259-elf.txt"
grep -Fq '/system/bin/linker64' "$RUNNER_TEMP/anon259-elf.txt"
! grep -q TEXTREL "$RUNNER_TEMP/anon259-elf.txt"
sha256sum "$native" | cut -d' ' -f1 > "$RUNNER_TEMP/anon259.sha256"
python3 - "$RUNNER_TEMP/anon259.sha256" <<'PY'
from pathlib import Path
import re,sys
pin=Path(sys.argv[1]).read_text().strip()
assert re.fullmatch("[a-f0-9]{64}",pin)
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
a='val permitted = setOf("testAndroidVulkan",'
s=one(s,a,'val permitted = setOf("testAnonMemory259", "testAndroidVulkan",')
a='                if (call.method == "testAndroidVulkan") {'
dispatch='''                if (call.method == "testAnonMemory259") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Another diagnostic is running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        val report = try { testAnonMemory259() } finally { wineCandidateBusy.set(false) }
                        runOnUiThread { result.success(report) }
                    }.start()
                    return@setMethodCallHandler
                }
'''
s=one(s,a,dispatch+a)
a='    private fun testAndroidVulkan(): Map<String, Any> {'
method='''    // Independent fixed-function diagnostic; does not authorize Wine or PE execution.
    private fun testAnonMemory259(): Map<String, Any> {
        var child: Process? = null
        var workspace: File? = null
        return try {
            val executable = File(applicationInfo.nativeLibraryDir, "libplayforge_anon_memory259.so")
            check(executable.isFile && executable.canonicalFile.parentFile == File(applicationInfo.nativeLibraryDir).canonicalFile)
            check(executable.length() in 1L..1048576L)
            val sha = java.security.MessageDigest.getInstance("SHA-256").digest(executable.readBytes()).joinToString("") { "%02x".format(it.toInt() and 255) }
            check(sha == "''' + pin + '''") { "Probe SHA256 mismatch" }
            val dir = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "anon259-").toFile()
            workspace = dir
            val log = File(dir, "report.txt")
            val builder = ProcessBuilder(executable.absolutePath).directory(dir).redirectErrorStream(true).redirectOutput(log)
            builder.environment().clear()
            builder.environment()["PATH"] = "/system/bin"
            builder.environment()["HOME"] = dir.absolutePath
            builder.environment()["TMPDIR"] = dir.absolutePath
            val running = builder.start()
            child = running
            running.outputStream.close()
            val done = running.waitFor(5, java.util.concurrent.TimeUnit.SECONDS)
            if (!done) running.destroyForcibly()
            check(log.length() <= 8192L)
            val report = log.readText(Charsets.UTF_8)
            val exit = if (done) running.exitValue() else -1
            val ok = done && exit == 0 && report.lines().contains("PF259B_FIXED_FUNCTION_RETURN=42") && report.lines().contains("PF259B_ANON_EXEC_OK")
            mapOf("status" to if (ok) "success" else "failed", "message" to report + "\\nExit: " + exit + "\\nProbe SHA256: " + sha + "\\nWineBoot not started. Existing memory preflight unchanged.")
        } catch (e: Exception) {
            mapOf("status" to "failed", "message" to "PF259B_DIAGNOSTIC_FAILED: " + e.toString())
        } finally {
            child?.destroyForcibly()
            workspace?.deleteRecursively()
        }
    }

'''
s=one(s,a,method+a)
assert 'PLAYFORGE_WINE11_PREFIX_BLOCKED_MEMORY' in s
assert 'PLAYFORGE_NATIVE_PREFIX_BLOCKED_MEMORY' in s
assert 'result.error("SECURITY_REVIEW",' in s
p.write_text(s)
p=Path("android/app/build.gradle.kts")
s=p.read_text()
a='keepDebugSymbols.add("**/libplayforge_vulkan_probe.so")'
p.write_text(one(s,a,a+'\n            keepDebugSymbols.add("**/libplayforge_anon_memory259.so")'))
p=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
s=p.read_text()
a="_quickEnginePanel(),"
card="""          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('اختبار ذاكرة ARM64 المجهولة 259B', 'Test anonymous ARM64 memory 259B')),
            subtitle: Text(t('دالة ثابتة فقط؛ دون تهيئة Windows أو تغيير الحماية', 'Fixed internal function only; no WineBoot or security policy changes')),
            trailing: _x11Operation == 'testAnonMemory259' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testAnonMemory259'),
          )),"""
p.write_text(one(s,a,a+"\n"+card))
PY
dart format lib/features/runtime/presentation/runtime_tools_screen.dart
flutter analyze --no-pub
git diff --check
echo PLAYFORGE_259B_INDEPENDENT_MEMORY_DIAGNOSTIC_PREPARED
