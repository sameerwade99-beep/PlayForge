#!/usr/bin/env bash
set -euo pipefail
native=android/app/src/main/jniLibs/arm64-v8a/libplayforge_vulkan_probe.so
NDK=$(find "$ANDROID_HOME/ndk" -mindepth 1 -maxdepth 1 -type d | sort -V | tail -1)
TOOL="$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin"
test -f "$native"
test "$(stat -c %s "$native")" -le 4194304
"$TOOL/llvm-readelf" -W -h -l -d --dyn-syms "$native" > "$RUNNER_TEMP/vulkan258-elf.txt"
grep -q AArch64 "$RUNNER_TEMP/vulkan258-elf.txt"
grep -Fq '/system/bin/linker64' "$RUNNER_TEMP/vulkan258-elf.txt"
grep -Fq 'libvulkan.so' "$RUNNER_TEMP/vulkan258-elf.txt"
! grep -Eq 'UND[[:space:]]+(system|popen|execve|execv|execl|posix_spawn|fork|vfork|socket|connect|dlopen)(@|[[:space:]]|$)' "$RUNNER_TEMP/vulkan258-elf.txt"
sha256sum "$native" | cut -d' ' -f1 > "$RUNNER_TEMP/vulkan258-probe.sha256"
python3 - "$RUNNER_TEMP/vulkan258-probe.sha256" <<'PY'
from pathlib import Path
import re,sys
pin=Path(sys.argv[1]).read_text().strip()
assert re.fullmatch(r"[a-f0-9]{64}",pin)
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
# Deliberately preserve the original SECURITY_REVIEW gate and every other method.
a='val permitted = setOf("testWineVirgl256",'
assert s.count(a)==1
s=one(s,a,'val permitted = setOf("testAndroidVulkan", "testWineVirgl256",')
a=s.index('    private fun testAndroidVulkan():')
b=s.index('\n    // Static presence inventory',a)
part=s[a:b]
part=one(part,'            check(executable.isFile) { "Vulkan probe not packaged for this ABI" }', '''            check(executable.isFile && executable.canonicalFile.parentFile == File(applicationInfo.nativeLibraryDir).canonicalFile) { "Vulkan probe not packaged for this ABI" }
            check(executable.length() in 1L..4194304L) { "Invalid Vulkan probe size" }
            val probeSha = java.security.MessageDigest.getInstance("SHA-256").digest(executable.readBytes()).joinToString("") { "%02x".format(it.toInt() and 255) }
            check(probeSha == "''' + pin + '''") { "Reviewed Vulkan probe integrity mismatch" }''')
part=one(part,'            val builder = ProcessBuilder(executable.absolutePath).redirectErrorStream(true).redirectOutput(output)','            val builder = ProcessBuilder(executable.absolutePath).redirectErrorStream(true).redirectOutput(output)')
part=one(part,'            builder.environment().remove("LD_LIBRARY_PATH")','''            for (key in listOf("LD_LIBRARY_PATH", "LD_PRELOAD", "VK_ICD_FILENAMES", "VK_DRIVER_FILES", "VK_ADD_DRIVER_FILES", "VK_LAYER_PATH", "VK_ADD_LAYER_PATH", "VK_INSTANCE_LAYERS")) builder.environment().remove(key)''')
part=one(part,'                    "\\nExit: " + code + if (completed) "" else " (deadline exceeded)")','                    "\\nPF258_REVIEWED_PROBE_SHA256=" + probeSha + "\\nExit: " + code + if (completed) "" else " (deadline exceeded)")')
s=s[:a]+part+s[b:]
assert 'result.error("SECURITY_REVIEW",' in s
p.write_text(s)
p=Path("android/app/build.gradle.kts")
s=p.read_text()
a='keepDebugSymbols.add("**/libbox64.so")'
p.write_text(one(s,a,a+'\n            keepDebugSymbols.add("**/libplayforge_vulkan_probe.so")'))
p=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
s=p.read_text()
# Remove only the old card containing the exact diagnostic title and callback.
i=s.index("'Vulkan execution test'")
assert s.count("'Vulkan execution test'")==1
matches=list(re.finditer(r'(?m)^[ \t]*Card\(',s[:i]))
start=matches[-1].start()
end=i+re.search(r'(?m)^[ \t]*Card\(',s[i:]).start()
old=s[start:end]
assert old.count("_x11('testAndroidVulkan')")==1
assert "Wine, audio and display" not in old
s=s[:start]+s[end:]
a="_quickEnginePanel(),"
assert s.count(a)==1
card="""          Card(child: ListTile(
            leading: const Icon(Icons.memory),
            title: Text(t('اختبار Vulkan 258', 'Vulkan execution test 258')),
            subtitle: Text(t('فحص Vulkan الأصلي والذاكرة الخارجية؛ دون Wine أو ألعاب', 'Reviewed native Vulkan inventory and triangle; no Wine or games')),
            trailing: _x11Operation == 'testAndroidVulkan' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testAndroidVulkan'),
          )),"""
s=s.replace(a,a+"\n"+card)
assert s.count("_x11('testAndroidVulkan')")==1
p.write_text(s)
PY
dart format lib/features/runtime/presentation/runtime_tools_screen.dart
flutter analyze --no-pub
git diff --check
echo PLAYFORGE_258_FIXED_VULKAN_REVIEW_INTEGRATED
