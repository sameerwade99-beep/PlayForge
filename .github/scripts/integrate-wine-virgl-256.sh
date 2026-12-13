#!/usr/bin/env bash
set -euo pipefail
repo=sameerwade99-beep/PlayForge-Runtimes
work="$RUNNER_TEMP/qemu256"
mkdir -p "$work/engine"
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
fetch 49126700390 a9e4da5ef49cf1d1e073b1e576315d60d8d769e2 16682121058 179905297 a5b1d49e908ca8cff708a760f3ef054b6ae196d623ed60381fa3ecb1d72bb918 "$work/engine"
native=android/app/src/main/jniLibs/arm64-v8a
cmp "$work/engine/libepoxy.so" "$native/libepoxy.so"
test ! -e "$native/libplayforge_qemu_virgl256.so"
test ! -e "$native/libvirglrende256.so"
grep -Fq PF251C_VIRGL_CALLBACK_INIT_RESULT "$work/engine/251-renderer-marker.txt"
grep -Fq PF256B_NATIVE_CAPABILITY_POLICY "$work/engine/256b-renderer-marker.txt"
! strings "$work/engine/libvirglrenderer.so" | grep -F PF252A_DUAL_SRC_BLEND_DISABLED
# Isolate the new renderer from the earlier hash-pinned native 250 probe.
# Only replace the exact same-length dynamic string referenced by DT_NEEDED
# or DT_SONAME; preserve ELF layout, permissions and PT_LOAD alignment.
python3 - "$work" "$native" <<'PY'
import sys,struct,hashlib,json,subprocess
from pathlib import Path
work,native=map(Path,sys.argv[1:])
manifest=json.loads((work/"engine/manifest.json").read_text())["files"]
old=b"libvirglrenderer.so"
new=b"libvirglrende256.so"
assert len(old)==len(new)
records=[]
for srcname,dstname,tag in [
 ("qemu-android-virgl-251a","libplayforge_qemu_virgl256.so",1),
 ("libvirglrenderer.so","libvirglrende256.so",14)]:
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
print("PF256_ISOLATED_RENDERER_LINKAGE_OK")
PY
python3 - <<'PY'
from pathlib import Path
p=Path("android/app/build.gradle.kts")
s=p.read_text()
a='keepDebugSymbols.add("**/libvirglrende253.so")'
assert s.count(a)==1
p.write_text(s.replace(a,a+'\n            keepDebugSymbols.add("**/libvirglrende256.so")\n            keepDebugSymbols.add("**/libplayforge_qemu_virgl256.so")'))
PY
python3 - "$work" <<'PY'
import sys,re
from pathlib import Path
w=Path(sys.argv[1])
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
src=root/"WineVirgl255.kt"
dst=root/"WineVirgl256.kt"
assert not dst.exists()
s=src.read_text()
def change_pin(s,old,new,digest):
    assert re.fullmatch(r"[a-f0-9]{64}",digest)
    pat=r'"'+re.escape(old)+r'" to "[a-f0-9]{64}"'
    s,n=re.subn(pat,'"'+new+'" to "'+digest+'"',s)
    assert n==1,(old,n)
    return s.replace('"'+old+'"','"'+new+'"')
s=change_pin(s,"libplayforge_qemu_virgl251.so","libplayforge_qemu_virgl256.so",(w/"engine-pin.txt").read_text().strip())
s=change_pin(s,"libvirglrende253.so","libvirglrende256.so",(w/"renderer-pin.txt").read_text().strip())
s=s.replace("WineVirgl255","WineVirgl256").replace("PLAYFORGE_ANDROID_255_WINE_D3D11_VIRGL","PLAYFORGE_ANDROID_256_WINE_D3D11_VIRGL").replace("winevirgl255-","winevirgl256-")
assert 'diagnostic/winevirgl255/$assetName' in s
old='lines.any { it.startsWith("PF252A_ANDROID_GL_LIMITS ") } &&'
assert s.count(old)==1
s=s.replace(old,old+'\n                lines.count { it=="PF256B_NATIVE_CAPABILITY_POLICY=upstream_no_forced_bits" }==1 &&\n                lines.none { it.contains("PF252A_DUAL_SRC_BLEND_DISABLED") } &&')
dst.write_text(s)
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
p=root/"MainActivity.kt"
s=p.read_text()
s=one(s,'val permitted = setOf("testWineVirgl255",','val permitted = setOf("testWineVirgl256", "testWineVirgl255",')
anchor='                if (call.method == "testWineVirgl255") {'
dispatch='''                if (call.method == "testWineVirgl256") {
                    if (call.arguments != null || !linuxBootForeground || linuxBootProcess != null ||
                        !wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Fixed guest probe requires foreground and idle runtime; no arguments accepted", null)
                    } else {
                        Thread {
                            var owned: Process? = null
                            val report = try {
                                WineVirgl256.run(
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
                                mapOf("status" to "failed", "message" to "PLAYFORGE_ANDROID_256_WINE_D3D11_VIRGL_FAILED: " + e.toString())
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
              title: Text(t('اختبار Wine VirGL 256 (FL10_1)', 'Test Wine VirGL 256 (FL10_1)')),
              subtitle: Text(t('اختبار يدوي دون اتصال؛ 10 GiB مساحة و6 GiB ذاكرة متاحة',
                  'Manual offline fixed Wine D3D11 probe; 10 GiB free disk, 6 GiB available RAM')),
              onTap: _busy ? null : () => _x11('testWineVirgl256'),
            ),
          ),"""
p.write_text(one(s,anchor,anchor+"\n          "+card))
PY
dart format lib/features/runtime/presentation/runtime_tools_screen.dart
flutter analyze --no-pub
git diff --check
echo PLAYFORGE_256_WINE_VIRGL_INTEGRATION_PREPARED
