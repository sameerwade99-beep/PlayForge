#!/usr/bin/env bash
set -euo pipefail
d="$RUNNER_TEMP/260a-candidate"
(cd "$d"; sha256sum --strict -c SHA256SUMS)
python3 - "$d" <<'PY'
from pathlib import Path
import hashlib,sys,json,shutil
d=Path(sys.argv[1])
native=Path("android/app/src/main/jniLibs/arm64-v8a")
pins={
"libplayforge_wine260.so":(14304,"1c658540b34b19fe6358b4c12a76b8ae8884236f45a884690a5c2c52ab6e6021"),
"libplayforge_ntdll260.so":(2899720,"ef8b93d1bb2da6e4e5b0330eb15932e57d99d699f2d7b6d55d33a1e89b358815")}
for name,(size,sha) in pins.items():
    src=d/"native"/name
    b=src.read_bytes()
    assert len(b)==size and hashlib.sha256(b).hexdigest()==sha,name
    dest=native/name
    assert not dest.exists()
    dest.write_bytes(b)
    dest.chmod(0o755)
license=Path("android/app/src/main/assets/licenses/wine260")
license.mkdir(parents=True,exist_ok=False)
for name in ("COPYING.LIB","260a-complete.patch","manifest.json","wine-source-commit.txt"):
    shutil.copyfile(d/name,license/name)
(license/"SOURCE.txt").write_text("Wine 11.0 upstream db11d0fe6a169c457e23d007e20404643d067aa8; corresponding source and patch: https://github.com/sameerwade99-beep/PlayForge-Runtimes/actions/runs/49160759398/artifacts/16695519125\nVersion-only candidate. No PE execution or Windows initialization authorized.\n")
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
a=s.index("    private fun nativeWineLoaderVersionProbe(): String {")
b=s.index("    private fun nativeWineServerVersionProbe(): String {",a)
part=s[a:b]
for old,new in [
("nativeWineLoaderVersionProbe","nativeWine260VersionProbe"),
("libplayforge_native_wine.so","libplayforge_wine260.so"),
("libplayforge_native_ntdll.so","libplayforge_ntdll260.so"),
("960a3f05495200e41ccf8945604ede697761c8a9221838e8f3370e21f331dd42",pins["libplayforge_wine260.so"][1]),
("3c9c535127ca2369503a9ca2e0142afd6c3461d652d70e5de87c77b9fff8cd56",pins["libplayforge_ntdll260.so"][1]),
("2893808L","2899720L"),
("native-wine-loader-version-","native-wine260-version-"),
("PLAYFORGE_ANDROID_NATIVE_WINE_VERSION","PF260B_NATIVE_WINE_VERSION"),
('"\nSHA256: "','"\nSHA256: "')
]:
    if old==new: continue
    assert old in part,old
    part=part.replace(old,new)
part=one(part,'executable.length() in 1L..16777216L','executable.length() == 14304L')
part=one(part,r'"\nLoader SHA256: " + sha + "\nntdll SHA256: " + ntdllSha',r'"\nExit: 0\nLoader SHA256: " + sha + "\nntdll SHA256: " + ntdllSha + "\nVersion only; no WineBoot or PE execution."')
s=s[:b]+part+s[b:]
s=one(s,'val permitted = setOf("testAnonMemory259",','val permitted = setOf("testNativeWine260Version", "testAnonMemory259",')
a='                if (call.method == "testNativeWineLoaderVersion") {'
start=s.index(a)
end=s.index('                if (call.method == "testNativeWineServerVersion") {',start)
dispatch=s[start:end].replace("testNativeWineLoaderVersion","testNativeWine260Version").replace("nativeWineLoaderVersionProbe","nativeWine260VersionProbe").replace("PLAYFORGE_ANDROID_NATIVE_WINE_VERSION_OK","PF260B_NATIVE_WINE_VERSION_OK")
s=s[:start]+dispatch+s[start:]
assert 'PLAYFORGE_NATIVE_PREFIX_BLOCKED_MEMORY' in s and 'PLAYFORGE_WINE11_PREFIX_BLOCKED_MEMORY' in s and 'result.error("SECURITY_REVIEW",' in s
p.write_text(s)
p=Path("android/app/build.gradle.kts")
s=p.read_text()
a='keepDebugSymbols.add("**/libplayforge_anon_memory259.so")'
p.write_text(one(s,a,a+'\n            keepDebugSymbols.add("**/libplayforge_wine260.so")\n            keepDebugSymbols.add("**/libplayforge_ntdll260.so")'))
p=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
s=p.read_text()
a="_quickEnginePanel(),"
card="""          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('اختبار محمل Wine الجديد 260B', 'Test native Wine loader 260B')),
            subtitle: Text(t('عرض الإصدار فقط دون WineBoot أو تشغيل PE', 'Reviewed candidate version only; no WineBoot or PE execution')),
            trailing: _x11Operation == 'testNativeWine260Version' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testNativeWine260Version'),
          )),"""
p.write_text(one(s,a,a+"\n"+card))
PY
dart format lib/features/runtime/presentation/runtime_tools_screen.dart
flutter analyze --no-pub
git diff --check
echo PF260B_VERSION_ONLY_CANDIDATE_INTEGRATED
