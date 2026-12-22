#!/usr/bin/env bash
set -euo pipefail
build_number="${PLAYFORGE_BUILD_NUMBER:-338}"
[[ "$build_number" =~ ^[1-9][0-9]*$ ]]
export PLAYFORGE_BUILD_NUMBER="$build_number"
python3 - <<'PY267'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof267/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl267/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl267.kt').read_text()
PY267
python3 - <<'PY268'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof268/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl268/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl268.kt').read_text()
PY268
python3 - <<'PY269'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof269/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl269/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl269.kt').read_text()
PY269
python3 - <<'PY270'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof270/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl270/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl270.kt').read_text()
PY270
python3 - <<'PY272'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof272/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl272/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl272.kt').read_text()
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl273.kt').read_text()
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl274.kt').read_text()
PY272
python3 - <<'PY276'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof276/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl276/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl276.kt').read_text()
PY276
python3 - <<'PY277'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof277/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl277/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl277.kt').read_text()
PY277
python3 - <<'PY278'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof278/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl278/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl278.kt').read_text()
PY278
python3 - <<'PY279'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof279/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl279/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl279.kt').read_text()
PY279
python3 - <<'PY285'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof285/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl285/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl285.kt').read_text()
PY285
python3 - <<'PY286'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof286/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl286/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl286.kt').read_text()
PY286
python3 - <<'PY287'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof287/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl287/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl287.kt').read_text()
PY287
python3 - <<'PY288'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof288/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl288/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl288.kt').read_text()
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl289.kt').read_text()
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl290.kt').read_text()
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl291.kt').read_text()
PY288
python3 - <<'PY292'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof292/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl292/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl292.kt').read_text()
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl293.kt').read_text()
PY292
python3 - <<'PY294'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof294/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl294/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl294.kt').read_text()
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl295.kt').read_text()
PY294
python3 - <<'PY296'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof296/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl296/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl296.kt').read_text()
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl299.kt').read_text()
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl301.kt').read_text()
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl301.kt').read_text()
PY296
python3 - <<'PY297'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof297/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl297/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl297.kt').read_text()
PY297
python3 - <<'PY298'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof298/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl298/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl298.kt').read_text()
PY298
python3 - <<'PY280'
import hashlib, os, pathlib, zipfile
digest = pathlib.Path(os.environ['RUNNER_TEMP'],'proof280/initramfs.sha256').read_text()
with zipfile.ZipFile('PlayForge-preview.apk') as z:
    name = 'assets/diagnostic/winevirgl280/initramfs.bin'
    assert z.namelist().count(name) == 1
    assert hashlib.sha256(z.read(name)).hexdigest() == digest
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl280.kt').read_text()
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl281.kt').read_text()
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl282.kt').read_text()
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl283.kt').read_text()
    assert digest in pathlib.Path('android/app/src/main/kotlin/com/playforge/playforge/WineVirgl284.kt').read_text()
PY280
python3 - "$RUNNER_TEMP/263a-manifest.json" <<'PY'
import hashlib,json,sys,zipfile
pins=json.load(open(sys.argv[1]))
with zipfile.ZipFile("PlayForge-preview.apk") as z:
    for group,base in (("native","lib/arm64-v8a/"),("assets","assets/diagnostic/wine263/")):
        for name,pin in pins[group].items():
            p=base+name
            assert z.namelist().count(p)==1,p
            assert z.getinfo(p).file_size==pin["bytes"],p
            with z.open(p) as f: assert hashlib.file_digest(f,"sha256").hexdigest()==pin["sha256"],p
    assert not any(n.lower().endswith(("/ntdll.dll","/wineboot.exe","/cmd.exe")) for n in z.namelist())
    assert len(pins["native"])==27 and len(pins["assets"])==2
    assert "libplayforge_wineserver260.so" not in pins["native"]
    assert "lib/arm64-v8a/libplayforge_wineserver260.so" not in z.namelist()
print("PF263A_APK_PAYLOADS_VERIFIED")
PY
python3 - "$RUNNER_TEMP/anon259.sha256" <<'PY'
import hashlib,sys,zipfile,pathlib
pin=pathlib.Path(sys.argv[1]).read_text().strip()
with zipfile.ZipFile("PlayForge-preview.apk") as z:
    n="lib/arm64-v8a/libplayforge_anon_memory259.so"
    assert z.namelist().count(n)==1
    assert hashlib.sha256(z.read(n)).hexdigest()==pin
print("PLAYFORGE_259B_APK_DIAGNOSTIC_HASH_OK")
PY
set -euo pipefail
APKSIGNER=$(find "$ANDROID_HOME/build-tools" -name apksigner | sort -V | tail -1)
"$APKSIGNER" verify --print-certs PlayForge-preview.apk | tee "$RUNNER_TEMP/new-certs.txt"
# Reject a partial prior build before extracting any of its files.
# The archive was retrieved, checked and used before APK packaging.
test -s "$RUNNER_TEMP/previous-310.zip"
echo "0e3a32b0ebdcf0c38e6d27dec68fa66305cf29aac95fdbfa91d307c92a72a372  $RUNNER_TEMP/previous-310.zip" | sha256sum -c -
(cd "$RUNNER_TEMP/previous-preview"; sha256sum -c SHA256SUMS)
"$APKSIGNER" verify --print-certs "$RUNNER_TEMP/previous-preview/PlayForge-preview-310.apk" > "$RUNNER_TEMP/old-certs.txt"
sed -nE 's/^(Signer #[0-9]+|V[0-9]+ Signer):? certificate SHA-256 digest: ([0-9a-fA-F]{64})$/\2/p' "$RUNNER_TEMP/new-certs.txt" | sort -u > "$RUNNER_TEMP/new-digests.txt"
sed -nE 's/^(Signer #[0-9]+|V[0-9]+ Signer):? certificate SHA-256 digest: ([0-9a-fA-F]{64})$/\2/p' "$RUNNER_TEMP/old-certs.txt" | sort -u > "$RUNNER_TEMP/old-digests.txt"
test -s "$RUNNER_TEMP/old-digests.txt"
test -s "$RUNNER_TEMP/new-digests.txt"
diff -u "$RUNNER_TEMP/old-digests.txt" "$RUNNER_TEMP/new-digests.txt"
grep -Fxq "6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477" "$RUNNER_TEMP/new-digests.txt"
echo "Preview signing certificate matches build 310"
AAPT=$(find "$ANDROID_HOME/build-tools" -name aapt | sort -V | tail -1)
"$AAPT" dump badging PlayForge-preview.apk > "$RUNNER_TEMP/new-badging.txt"
"$AAPT" dump badging "$RUNNER_TEMP/previous-preview/PlayForge-preview-310.apk" > "$RUNNER_TEMP/old-badging.txt"
python3 - "$RUNNER_TEMP/old-badging.txt" "$RUNNER_TEMP/new-badging.txt" <<'PY'
import os, re, sys
def info(path):
    line = next(l for l in open(path) if l.startswith("package:"))
    return re.search(r"name='([^']+)'", line)[1], int(re.search(r"versionCode='([0-9]+)'", line)[1])
old, new = map(info, sys.argv[1:])
assert old[0] == new[0], "Application ID mismatch"
expected = int(os.environ["PLAYFORGE_BUILD_NUMBER"])
assert old == ("com.playforge.playforge", 310) and new == ("com.playforge.playforge", expected), f"Expected preview {expected} package"
print("Application ID and upgrade version verified:", old, new)
PY

set -euo pipefail
mkdir -p "$RUNNER_TEMP/preview${build_number}-diagnostic"
dest="$RUNNER_TEMP/preview${build_number}-diagnostic"
mkdir -p "$dest/library301-source"
# Only independently reviewed scratch311 and data312 payloads may be added; all earlier protected entries remain exact.
python3 - "$RUNNER_TEMP/pf309b-reviewed/manifest.json" "$RUNNER_TEMP/previous-preview/PlayForge-preview-310.apk" <<'PY308'
import hashlib,json,sys,zipfile
m=json.load(open(sys.argv[1]))
def digest(z,n):
    with z.open(n) as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()
with zipfile.ZipFile(sys.argv[2]) as old, zipfile.ZipFile("PlayForge-preview.apk") as new:
    def protected(z):
        return {n for n in z.namelist() if (n.startswith("assets/diagnostic/") or n.startswith("lib/arm64-v8a/libplayforge_")) and not n.endswith("/")}
    added={f"assets/diagnostic/fixed309/profile{cpu}/{asset}":m["profiles"][cpu]["entries"][name] for cpu in ("4","8") for asset,name in (("boot.bin","boot.cpio.gz"),("game.bin","game.raw"))}
    scratch="lib/arm64-v8a/libplayforge_qemu_scratch311.so"
    assert scratch not in protected(old)
    data_engine="lib/arm64-v8a/libplayforge_qemu_data312.so"
    extra={"assets/diagnostic/fixed312/boot.bin":(1178142,"fda41024fae7a185179c28c0eae5c35cc79190eb7fdbfc38795dd5e5140add76"),"assets/diagnostic/fixed312/game.bin":(9483774,"4b4ad17e4adf8b8e72679511bd02086060b98eb2aff8ff56f95b17db3be1d77d"),data_engine:(67460024,"3bbfffa652bdf9ffa40cdcee8f6a4caf59d0c63036aa98cc8242517094b118bc")}
    session_extra={"assets/diagnostic/fixed313/trusted.bin"} | {f"assets/diagnostic/fixed313/{label}/{name}" for label in ("root","nested") for name in ("game.bin","config.bin","expected.sha256")}
    session315={"assets/diagnostic/fixed315/trusted.bin"} | {f"assets/diagnostic/fixed315/{label}/{name}" for label in ("root","nested") for name in ("game.bin","config.bin","expected.sha256")}
    assert ((protected(new)-{"assets/library338/trusted.bin"})-{"assets/library334/trusted.bin"})==protected(old)|{scratch}|set(extra)|session_extra|session315 and set(added)<=protected(old), ((protected(new)-{"assets/library338/trusted.bin"})-protected(old),protected(old)-(protected(new)-{"assets/library338/trusted.bin"}))
    for name,(size,sha) in extra.items():
        assert new.namelist().count(name)==1 and new.getinfo(name).file_size==size and digest(new,name)==sha,name
    assert new.namelist().count(scratch)==1 and new.getinfo(scratch).file_size==67457312
    assert digest(new,scratch)=="3133876470ae207640c6fa89d212ba924de44bf29f61939591068864af3521bc"
    for name in ("COPYING","GLib-LGPL-2.1.txt","libffi-LICENSE","manifest.json","fixed-sync-io.patch","coroutine-provenance.patch","owner-trace-177.patch","io-trace-177.patch","fragment-184.patch","SOURCE.txt"):
        for engine in ("qemu-scratch311","qemu-data312"):
            n="assets/licenses/"+engine+"/"+name
            assert new.namelist().count(n)==1
    differences=[]
    for n in sorted(protected(old)):
        assert old.namelist().count(n)==new.namelist().count(n)==1
        a,b=digest(old,n),digest(new,n)
        if old.getinfo(n).file_size!=new.getinfo(n).file_size or a!=b:
            differences.append((n,a,b))
    assert not differences, differences
    for n,k in added.items():
        assert new.namelist().count(n)==1
        assert new.getinfo(n).file_size==k["bytes"] and digest(new,n)==k["sha256"],n
print("PF311_APK_FIXED_PROFILES_AND_PRESERVED_ENGINE_OK")
PY308
cp -r "$RUNNER_TEMP/pf310a-evidence" "$dest/"
mkdir -p "$dest/scratch311-source"
cp -a "$RUNNER_TEMP/scratch311-candidate/." "$dest/scratch311-source/"
cp android/app/src/main/kotlin/com/playforge/playforge/FixedProfile309.kt android/app/src/test/java/com/playforge/playforge/FixedProfileEvidence309Test.kt "$dest/scratch311-source/"
cp -r "$RUNNER_TEMP/pf308a-reviewed" "$RUNNER_TEMP/pf308b-source" "$RUNNER_TEMP/pf309b-reviewed" "$RUNNER_TEMP/pf309b-evidence" "$RUNNER_TEMP/pf309-source" "$dest/"

# Independently parse the Android JVM writer output with the host tar reader.
python3 - "$RUNNER_TEMP/pf307-android-writer" <<'PY307'
import hashlib, pathlib, sys, tarfile
root=pathlib.Path(sys.argv[1])
expected={"Game Probe.exe":b"MZ fixture","Game Data/asset.dat":bytes(i%256 for i in range(513)),"a"*110+"/zero.bin":b""}
with tarfile.open(root/"game.raw") as t:
    members=t.getmembers()
    assert len(members)==len(expected) and {m.name for m in members}==set(expected)
    for m in members:
        assert m.isfile() and m.mode==0o600
        assert t.extractfile(m).read()==expected[m.name]
checks=(root/"expected.sha256").read_text().splitlines()
assert checks==[hashlib.sha256(expected[n]).hexdigest()+"  "+n for n in sorted(expected)]
print("PF307_ANDROID_JVM_USTAR_INDEPENDENT_READER_OK")
PY307
cp -r "$RUNNER_TEMP/pf307-android-writer" "$dest/"
cp -r "$RUNNER_TEMP/pf307b-reviewed" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/GameLibrary301.kt "$dest/library301-source/"
cp android/app/src/test/java/com/playforge/playforge/GamePe301Test.kt "$dest/library301-source/"
cp lib/features/library/presentation/game_library_screen.dart test/game_library301_test.dart research/library301/integrate.py "$dest/library301-source/"
printf '%s\n' 'SAF import, private staged snapshot, Android data disk writer and requested engine profile. ARM64 host fixed Wine execution proof is separate; fixed Android profile diagnostics are included but not yet validated on device. Android user game execution, applied engine settings, real controls and on-device frame regression remain NOT VERIFIED.' > "$dest/library301-source/SCOPE.txt"
cp -r "$RUNNER_TEMP/src271" "$dest/"
cp test/virgl271_test.dart "$dest/src271/"
cp -r "$RUNNER_TEMP/proof270" "$dest/"
cp -r "$RUNNER_TEMP/src270" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl270.kt "$dest/proof270/"
cp -r "$RUNNER_TEMP/proof272" "$dest/"
cp -r "$RUNNER_TEMP/src272" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl272.kt "$dest/proof272/"
cp -r "$RUNNER_TEMP/src273" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl273.kt "$dest/src273/"
cp -r "$RUNNER_TEMP/src274" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl274.kt "$dest/src274/"
cp test/virgl274_test.dart "$dest/src274/"
cp -r "$RUNNER_TEMP/src275" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl274.kt "$dest/src275/"
cp -r "$RUNNER_TEMP/src276" "$RUNNER_TEMP/proof276" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl276.kt "$dest/src276/"
cp -r "$RUNNER_TEMP/src277" "$RUNNER_TEMP/proof277" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl277.kt "$dest/src277/"
cp -r "$RUNNER_TEMP/src278" "$RUNNER_TEMP/proof278" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl278.kt "$dest/src278/"
cp -r "$RUNNER_TEMP/src279" "$RUNNER_TEMP/proof279" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl279.kt "$dest/src279/"
cp -r "$RUNNER_TEMP/src280" "$RUNNER_TEMP/proof280" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl280.kt "$dest/src280/"
cp -r "$RUNNER_TEMP/src281" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl281.kt "$dest/src281/"
cp -r "$RUNNER_TEMP/src282" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl282.kt "$dest/src282/"
cp -r "$RUNNER_TEMP/src283" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl283.kt "$dest/src283/"
cp -r "$RUNNER_TEMP/src284" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl284.kt "$dest/src284/"
cp test/virgl284_test.dart "$dest/src284/"
cp -r "$RUNNER_TEMP/src285" "$RUNNER_TEMP/proof285" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl285.kt "$dest/src285/"
cp -r "$RUNNER_TEMP/src286" "$RUNNER_TEMP/proof286" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl286.kt "$dest/src286/"
cp -r "$RUNNER_TEMP/src287" "$RUNNER_TEMP/proof287" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl287.kt "$dest/src287/"
cp -r "$RUNNER_TEMP/src288" "$RUNNER_TEMP/proof288" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl288.kt "$dest/src288/"
cp -r "$RUNNER_TEMP/src289" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl289.kt "$dest/src289/"
cp -r "$RUNNER_TEMP/src290" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl290.kt "$dest/src290/"
cp -r "$RUNNER_TEMP/src291" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl291.kt "$dest/src291/"
cp -r "$RUNNER_TEMP/src292" "$RUNNER_TEMP/proof292" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl292.kt "$dest/src292/"
cp -r "$RUNNER_TEMP/src293" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl293.kt "$dest/src293/"
cp -r "$RUNNER_TEMP/src294" "$RUNNER_TEMP/proof294" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl294.kt "$dest/src294/"
cp -r "$RUNNER_TEMP/src295" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl295.kt "$dest/src295/"
cp -r "$RUNNER_TEMP/src296" "$RUNNER_TEMP/proof296" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl296.kt "$dest/src296/"
cp -r "$RUNNER_TEMP/src297" "$RUNNER_TEMP/proof297" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl297.kt "$dest/src297/"
cp -r "$RUNNER_TEMP/src298" "$RUNNER_TEMP/proof298" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl298.kt "$dest/src298/"
cp -r "$RUNNER_TEMP/src299" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl299.kt "$dest/src299/"
cp -r "$RUNNER_TEMP/src300" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl301.kt "$dest/src300/"
cp -r "$RUNNER_TEMP/src301" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl301.kt "$dest/src301/"
cp -r "$RUNNER_TEMP/proof269" "$dest/"
cp -r "$RUNNER_TEMP/src269" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl269.kt "$dest/proof269/"
cp -r "$RUNNER_TEMP/proof268" "$dest/"
cp -r "$RUNNER_TEMP/src268" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl268.kt "$dest/proof268/"
cp -r "$RUNNER_TEMP/proof267" "$dest/"
cp -r "$RUNNER_TEMP/src267" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/WineVirgl267.kt "$dest/proof267/"
cp -r "$RUNNER_TEMP/surface236" "$dest/"
cp "$RUNNER_TEMP/integrate-surface-236.sh" android/app/src/main/kotlin/com/playforge/playforge/{Surface236Activity,GameSurface237}.kt android/app/src/main/cpp/surface237.c "$RUNNER_TEMP/surface237-elf.txt" "$dest/"
cp PlayForge-preview.apk "$dest/PlayForge-preview-${build_number}.apk"
cp "$RUNNER_TEMP/preview-190-integration.patch" "$RUNNER_TEMP/preview-191-integration.patch" "$RUNNER_TEMP/preview-192-integration.patch" "$RUNNER_TEMP/preview-193-integration.patch" "$RUNNER_TEMP/preview-194-integration.patch" "$RUNNER_TEMP/preview-195-integration.patch" "$RUNNER_TEMP/preview-196-integration.patch" "$RUNNER_TEMP/preview-197-integration.patch" "$RUNNER_TEMP/preview-198-integration.patch" "$dest/"
cp "$RUNNER_TEMP/192-source-review/brace-fix.diff" "$dest/"
cp "$RUNNER_TEMP/preview-187-verify-security.sh" "$RUNNER_TEMP/preview-218-verify-security.sh" "$dest/"
cp -r "$RUNNER_TEMP/game189-decoder-review" "$RUNNER_TEMP/game190-stream-review" "$dest/"
cp "$RUNNER_TEMP/integrate-preview-190.py" "$RUNNER_TEMP/integrate-preview-191.py" "$RUNNER_TEMP/integrate-preview-192.py" "$RUNNER_TEMP/integrate-preview-193.py" "$RUNNER_TEMP/integrate-preview-194.py" "$RUNNER_TEMP/integrate-preview-195.py" "$RUNNER_TEMP/integrate-preview-196.py" "$RUNNER_TEMP/integrate-preview-197.py" "$RUNNER_TEMP/integrate-preview-198.py" "$dest/"
cp "$RUNNER_TEMP/preview-199-integration.patch" "$RUNNER_TEMP/integrate-preview-199.py" "$dest/"
cp -r "$RUNNER_TEMP/game199-stream-review" "$RUNNER_TEMP/game199-session-review" "$RUNNER_TEMP/game202-stream-review" "$RUNNER_TEMP/game202-control-review" "$dest/"
cp "$RUNNER_TEMP/preview-204-integration.patch" "$RUNNER_TEMP/integrate-preview-204.py" "$RUNNER_TEMP/preview-218-integration.patch" "$RUNNER_TEMP/integrate-preview-213.py" "$dest/"
cp -r "$RUNNER_TEMP/binary209-review" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/{BinaryHd209.kt,BinaryHd210Bridge.kt,GameFrameAckRange218.kt} "$dest/"
cp "$RUNNER_TEMP/integrate-preview-218.py" "$RUNNER_TEMP/preview216/214-interactive-stream-proof.json" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/{GameFrame202Stream.kt,GameFrame202Session.kt,GameControl202Evidence.kt} "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/{GameFrame199Stream.kt,GameFrame199Session.kt} "$dest/"
cp -r "$RUNNER_TEMP/game198-control-review" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/{GameControl198Evidence.kt,GameMovement198Gate.kt} "$dest/"
cp -r "$RUNNER_TEMP/game197-control-review" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/{GameControl197Evidence.kt,GameMovement197Gate.kt} "$dest/"
cp -r "$RUNNER_TEMP/game195-control-review" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/{GameControl195Evidence.kt,GameMovement195Gate.kt} "$dest/"
cp -r "$RUNNER_TEMP/game194-control-review" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/{GameControl194Evidence.kt,GameMovement194Gate.kt} "$dest/"
cp -r "$RUNNER_TEMP/game191-control-review" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/{GameControl191Evidence.kt,GameForward191Gate.kt} "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/GameFrame190Stream.kt "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/GameFrame189Decoder.kt "$dest/"
cp "$RUNNER_TEMP/fixed-sync-candidate/corresponding-source.tar.xz" "$dest/qemu-fixed-sync-corresponding-source.tar.xz"
cp "$RUNNER_TEMP/fixed-sync-candidate/build-recipe.yml" "$dest/qemu-fixed-sync-build-recipe.yml"
cp "$RUNNER_TEMP/fixed-sync-candidate/manifest.json" "$dest/qemu-fixed-sync-manifest.json"
cp "$RUNNER_TEMP/large-sync-candidate/corresponding-source.tar.xz" "$dest/qemu-large-sync-corresponding-source.tar.xz"
cp "$RUNNER_TEMP/large-sync-candidate/build-recipe.yml" "$dest/qemu-large-sync-build-recipe.yml"
cp "$RUNNER_TEMP/large-sync-candidate/manifest.json" "$dest/qemu-large-sync-manifest.json"
cp "$RUNNER_TEMP/owner-trace-candidate/corresponding-source.tar.xz" "$dest/qemu-owner-trace-corresponding-source.tar.xz"
cp "$RUNNER_TEMP/owner-trace-candidate/build-recipe.yml" "$dest/qemu-owner-trace-build-recipe.yml"
cp "$RUNNER_TEMP/owner-trace-candidate/manifest.json" "$dest/qemu-owner-trace-manifest.json"
cp "$RUNNER_TEMP/owner-trace-review/symbols-review.txt" "$dest/qemu-owner-trace-symbols.txt"
cp "$RUNNER_TEMP/io-trace-candidate/corresponding-source.tar.xz" "$dest/qemu-io-trace-corresponding-source.tar.xz"
cp "$RUNNER_TEMP/io-trace-candidate/build-recipe.yml" "$dest/qemu-io-trace-build-recipe.yml"
cp "$RUNNER_TEMP/io-trace-candidate/manifest.json" "$dest/qemu-io-trace-manifest.json"
cp "$RUNNER_TEMP/io-trace-review/symbols-review.txt" "$dest/qemu-io-trace-symbols.txt"
cp "$RUNNER_TEMP/fragment-candidate/corresponding-source.tar.xz" "$dest/qemu-fragment-corresponding-source.tar.xz"
cp "$RUNNER_TEMP/fragment-candidate/build-recipe.yml" "$dest/qemu-fragment-build-recipe.yml"
cp "$RUNNER_TEMP/fragment-candidate/manifest.json" "$dest/qemu-fragment-manifest.json"
cp "$RUNNER_TEMP/fragment-review/symbols-review.txt" "$dest/qemu-fragment-symbols.txt"
cp "$RUNNER_TEMP/fragment-review/"{fragment-184.patch,fragment-host-positive.log,fragment-host-disabled.log,fragment-host-other.log,fragment-host-symlink.log} "$dest/"
cp "$RUNNER_TEMP/wine11-170-fixture/android-wine11-170-manifest.json" "$dest/wine11-170-manifest.json"
cp "$RUNNER_TEMP/wine11-170-fixture/root-bootstrap-init" "$dest/wine11-170-bootstrap-source.txt"
mkdir -p "$dest/wine11-174-gui-evidence"
cp "$RUNNER_TEMP/wine11-174-evidence/"{init,init-original,init-gui,pf-gui.c,pf-xwd.c,GUI174_BOOTSTRAP_SHA256,gui173-guest.log,gui173-frame.png} "$dest/wine11-174-gui-evidence/"
mkdir -p "$dest/wine11-178-gui-evidence"
cp "$RUNNER_TEMP/wine11-178-evidence/"{init,init-original,init-gui,pf-gui.c,pf-xwd.c,GUI178_BOOTSTRAP_SHA256,gui173-guest.log,frame-manifest.json,frame-*.png} "$dest/wine11-178-gui-evidence/"
mkdir -p "$dest/wine11-181-gui-evidence"
cp "$RUNNER_TEMP/wine11-181-evidence/"{init,init-original,init-gui,pf-gui.c,pf-xwd.c,GUI181_BOOTSTRAP_SHA256,gui173-guest.log,frame-manifest.json,frame-*.png} "$dest/wine11-181-gui-evidence/"
mkdir -p "$dest/wine11-185-input-evidence"
cp "$RUNNER_TEMP/wine11-185-evidence/"{init,init-original,init-gui,pf-gui.c,pf-xwd.c,pf-input.c,GUI185_BOOTSTRAP_SHA256,gui173-guest.log,frame-manifest.json,frame-*.png,libxtst6-copyright.txt,libxtst6_1.2.3-1.1_amd64.deb,input-elf.txt,xtst-elf.txt,xtst-library.sha256} "$dest/wine11-185-input-evidence/"
cp "$RUNNER_TEMP/linux-disk-source-bundle/playforge-126-linux-disk-corresponding-source.tar" "$dest/"
mkdir -p "$dest/wine11-187-external-evidence"
cp "$RUNNER_TEMP/wine11-187-evidence/"{187-external.png,187-original.txt,187-original.txt.extracted,187-test.7z,187-window-ready,187-window-closed,observe187.c,7zip-release.json,7zip-installer.sha256,7zip-payload.sha256,GUI187_BOOTSTRAP_SHA256,gui173-guest.log,init,init-gui} "$dest/wine11-187-external-evidence/"
cp "$RUNNER_TEMP/7zip-26.06-corresponding-source.tar.gz" "$dest/"
cp "$RUNNER_TEMP/integrate-preview-221.py" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/Game*221.kt "$dest/"
cp "$RUNNER_TEMP/runtime220/214-interactive-stream-proof.json" "$dest/220-interactive-stream-proof.json"
cp "$RUNNER_TEMP/integrate-extended-222.py" "$RUNNER_TEMP/extended222-flutter-version.json" "$dest/"
cp "$RUNNER_TEMP/preview-223-vulkan-surface-reviewed.sh" "$dest/"
cp android/build.gradle.kts "$dest/extended222-root-build.gradle.kts"
cp "$RUNNER_TEMP/runtime222/214-interactive-stream-proof.json" "$dest/222-interactive-stream-proof.json"
cp "$RUNNER_TEMP/integrate-virtio-223.py" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/GameVirtioProof223.kt "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/GamePerf225.kt "$dest/"
cp "$RUNNER_TEMP/Perf225Test.kt" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/GamePerf226.kt "$dest/"
cp "$RUNNER_TEMP/Perf226Test.kt" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/Game{Tcg227,Resources242}.kt "$dest/"
cp "$RUNNER_TEMP/Tcg227Test.kt" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/Game{Guest228,Delta245}.kt "$dest/"
cp "$RUNNER_TEMP/Guest228Test.kt" "$dest/"
cp "$RUNNER_TEMP/integrate-raw-234.sh" "$RUNNER_TEMP/Raw234Test.kt" "$RUNNER_TEMP/Exe235Test.kt" android/app/src/main/kotlin/com/playforge/playforge/{GameRaw234,GameExe235}.kt "$dest/"
cp "$RUNNER_TEMP/runtime234/223-virtio-gzip3-proof.json" "$dest/234-live-raw-proof.json"
cp "$RUNNER_TEMP/runtime223/214-interactive-stream-proof.json" "$dest/223-interactive-stream-proof.json"
cp "$RUNNER_TEMP/runtime223/223-virtio-gzip3-proof.json" "$dest/"
mkdir -p "$dest/wine11-248-evidence"
cp "$RUNNER_TEMP/wine11-248-evidence/"{248-game-result.txt,248-fixture.sha256,pf248-game.c,pf248-dll.c,GUI187_BOOTSTRAP_SHA256,gui173-guest.log,init-gui} "$dest/wine11-248-evidence/"
mkdir -p "$dest/wine11-249-evidence"
cp "$RUNNER_TEMP/wine11-249-evidence/"{249-d3d11-rgba.bin,249-d3d11-proof.txt,249-d3d11-proof.json,249-d3d11-wine.log,249-fixture.sha256,249-egl-packages.sha256,249-egl-payload.sha256,pf249-d3d11.c,GUI187_BOOTSTRAP_SHA256,gui173-guest.log,init-gui} "$dest/wine11-249-evidence/"
(cd "$RUNNER_TEMP/wine11-249-evidence"; find 249-egl-licenses -type f -exec cp --parents -t "$dest/wine11-249-evidence" {} +)
cp "$RUNNER_TEMP/249-upstream-run.json" "$RUNNER_TEMP/249-upstream-artifacts.json" "$RUNNER_TEMP/integrate-d3d11-249.py" "$dest/wine11-249-evidence/"
mkdir -p "$dest/virgl250-native-evidence/sources"
work="$RUNNER_TEMP/virgl250-native"
cp "$work/run.json" "$work/artifact.json" "$work/evidence/"{android-research.sha256,source-archives.sha256,source-versions.txt,probe.c,cross.ini,ndk.txt,scope.txt,libepoxy.so.elf.txt,libvirglrenderer.so.elf.txt,pf250d-probe.elf.txt} "$dest/virgl250-native-evidence/"
cp "$work/sources/"*.dsc "$work/sources/"*.tar.* "$dest/virgl250-native-evidence/sources/"
cp "$RUNNER_TEMP/integrate-native-virgl-250.sh" android/app/src/main/kotlin/com/playforge/playforge/VirglProbe250.kt "$dest/virgl250-native-evidence/"
cp "$work/250d-recipe.yml" "$dest/virgl250-native-evidence/"
mkdir -p "$dest/qemu251-engine-evidence" "$dest/qemu251-guest-evidence"
work="$RUNNER_TEMP/qemu251"
cp "$work/engine-pin.txt" "$work/renderer-pin.txt" "$work/isolated-linkage.json" "$dest/qemu251-engine-evidence/"
cp "$work/engine/"{run.json,artifact.json,manifest.json,SHA256SUMS,build-recipe.yml,251-egl-headless.patch,251-virtio-virgl.patch,252a-dual-source.patch,252a-renderer-marker.txt,corresponding-source.tar.xz,source-archives.sha256,source-versions.txt} "$dest/qemu251-engine-evidence/"
cp "$work/guest/"{run.json,artifact.json,SHA256SUMS,SCOPE.txt} "$dest/qemu251-guest-evidence/"
cp -a "$work/guest/evidence" "$dest/qemu251-guest-evidence/"
cp "$RUNNER_TEMP/integrate-qemu-virgl-253.sh" android/app/src/main/kotlin/com/playforge/playforge/QemuVirgl251.kt "$dest/qemu251-engine-evidence/"
mkdir -p "$dest/winevirgl254-evidence"
work="$RUNNER_TEMP/winevirgl254"
cp "$work/run.json" "$work/artifact.json" "$work/asset-pins.json" "$dest/winevirgl254-evidence/"
cp -a "$work/portable" "$dest/winevirgl254-evidence/"
cp "$RUNNER_TEMP/integrate-wine-virgl-254.sh" android/app/src/main/kotlin/com/playforge/playforge/WineVirgl254.kt "$dest/winevirgl254-evidence/"
mkdir -p "$dest/winevirgl255-evidence"
work="$RUNNER_TEMP/winevirgl255"
cp "$work/run.json" "$work/artifact.json" "$work/asset-pins.json" "$dest/winevirgl255-evidence/"
cp -a "$work/portable" "$dest/winevirgl255-evidence/"
cp "$RUNNER_TEMP/integrate-wine-virgl-255.sh" android/app/src/main/kotlin/com/playforge/playforge/WineVirgl255.kt "$dest/winevirgl255-evidence/"
mkdir -p "$dest/qemu256-engine-evidence"
work="$RUNNER_TEMP/qemu256"
cp "$work/engine-pin.txt" "$work/renderer-pin.txt" "$work/isolated-linkage.json" "$dest/qemu256-engine-evidence/"
cp "$work/engine/"{run.json,artifact.json,manifest.json,SHA256SUMS,build-recipe.yml,251-egl-headless.patch,251-virtio-virgl.patch,256b-upstream-renderer.sha256,256b-capability-policy.txt,256b-renderer-marker.txt,corresponding-source.tar.xz,source-archives.sha256,source-versions.txt} "$dest/qemu256-engine-evidence/"
cp "$RUNNER_TEMP/integrate-wine-virgl-256.sh" android/app/src/main/kotlin/com/playforge/playforge/WineVirgl256.kt "$dest/qemu256-engine-evidence/"
mkdir -p "$dest/vulkan257-host-inventory"
cp "$RUNNER_TEMP/integrate-vulkan-host-inventory-257.sh" "$RUNNER_TEMP/vulkan-host.log" "$dest/vulkan257-host-inventory/"
cp android/app/src/main/cpp/vulkan_probe.c "$dest/vulkan257-host-inventory/"
cp "$RUNNER_TEMP/"{integrate-reviewed-vulkan-258.sh,vulkan258-probe.sha256,vulkan258-elf.txt} "$dest/vulkan257-host-inventory/"
mkdir -p "$dest/anon259b-memory"
cp "$RUNNER_TEMP/"{integrate-anonymous-memory-259b.sh,anon259.sha256,anon259-elf.txt} "$dest/anon259b-memory/"
cp android/app/src/main/cpp/anon_memory259.c "$dest/anon259b-memory/"
mkdir -p "$dest/wine260a-candidate"
cp -a "$RUNNER_TEMP/260a-candidate/." "$dest/wine260a-candidate/"
cp "$RUNNER_TEMP/integrate-native-loader-260b.sh" "$dest/wine260a-candidate/"
mkdir -p "$dest/wine263a-candidate"
cp "$RUNNER_TEMP/"{integrate-wine-runtime-263a.sh,263a-manifest.json} "$dest/wine263a-candidate/"
cp android/app/src/main/cpp/wine263_linkage.c "$dest/wine263a-candidate/"
cp -a "$RUNNER_TEMP/"{262b,262c,262d2} "$dest/wine263a-candidate/"
cp "$RUNNER_TEMP/"{integrate-wine-data-264a.sh,264a-data-pins.json} "$dest/wine263a-candidate/"
printf '%s\n' '264A: verified inert Windows data staging in isolated app-private directory. Original security gates remain unchanged; extra WineServer excluded. No WineBoot, Prefix, CMD, preloader or PE execution.' > "$dest/SCOPE.txt"
# Match all 312 protected entries and certificate; only the seven pinned session assets may be new.
repo="$GITHUB_REPOSITORY"
gh api "repos/$repo/actions/runs/50148056720" | jq -e '.conclusion=="success" and .head_sha=="c28d442755a89db03a060fd1c22723c5a1abc19f"'
gh api "repos/$repo/actions/artifacts/17162395794" | jq -e '.workflow_run.id==50148056720 and .expired==false and .name=="playforge-312-stream-build-only" and .digest=="sha256:8a64cc601ae6a0a959fdf2214ca31aa38c7c73b0d85b51c970a4e73fd395630c" and .size_in_bytes==2945638110'
rm -rf "$RUNNER_TEMP/previous-preview" "$RUNNER_TEMP/previous-310.zip"
curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 2945638110 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17162395794/zip" -o "$RUNNER_TEMP/previous-312.zip"
echo "8a64cc601ae6a0a959fdf2214ca31aa38c7c73b0d85b51c970a4e73fd395630c  $RUNNER_TEMP/previous-312.zip" | sha256sum -c -
unzip -p "$RUNNER_TEMP/previous-312.zip" PlayForge-preview-312.apk > "$RUNNER_TEMP/previous-312.apk"
rm "$RUNNER_TEMP/previous-312.zip"
"$APKSIGNER" verify --print-certs "$RUNNER_TEMP/previous-312.apk" > "$RUNNER_TEMP/312-certs.txt"
sed -nE 's/^(Signer #[0-9]+|V[0-9]+ Signer):? certificate SHA-256 digest: ([0-9a-fA-F]{64})$/\2/p' "$RUNNER_TEMP/312-certs.txt" | sort -u > "$RUNNER_TEMP/312-digests.txt"
test -s "$RUNNER_TEMP/312-digests.txt"
diff -u "$RUNNER_TEMP/312-digests.txt" "$RUNNER_TEMP/new-digests.txt"
"$AAPT" dump badging "$RUNNER_TEMP/previous-312.apk" > "$RUNNER_TEMP/312-badging.txt"
grep -E "^package: name='com.playforge.playforge' versionCode='312'" "$RUNNER_TEMP/312-badging.txt"
python3 - "$RUNNER_TEMP/previous-312.apk" "$RUNNER_TEMP/pf313b-payload" <<'PY313'
import hashlib,sys,zipfile,pathlib
def sha(z,n):
    with z.open(n) as f: return hashlib.file_digest(f,"sha256").hexdigest()
def protected(z):
    return {n for n in z.namelist() if (n.startswith("assets/diagnostic/") or n.startswith("lib/arm64-v8a/libplayforge_")) and not n.endswith("/")}
p=pathlib.Path(sys.argv[2])
base="assets/diagnostic/fixed313/"
names={"trusted.bin"}|{f"{label}/{name}" for label in ("root","nested") for name in ("game.bin","config.bin","expected.sha256")}
with zipfile.ZipFile(sys.argv[1]) as old,zipfile.ZipFile("PlayForge-preview.apk") as new:
    session315={"assets/diagnostic/fixed315/trusted.bin"} | {f"assets/diagnostic/fixed315/{label}/{name}" for label in ("root","nested") for name in ("game.bin","config.bin","expected.sha256")}
    assert ((protected(new)-{"assets/library338/trusted.bin"})-{"assets/library334/trusted.bin"})==protected(old)|{base+n for n in names}|session315
    for n in protected(old):
        assert old.namelist().count(n)==new.namelist().count(n)==1
        assert old.getinfo(n).file_size==new.getinfo(n).file_size and sha(old,n)==sha(new,n),n
    for n in names:
        assert new.namelist().count(base+n)==1 and new.read(base+n)==(p/n).read_bytes()
print("PF313_APK_PRESERVED_312_PAYLOADS_AND_SIGNING_OK")
PY313
rm "$RUNNER_TEMP/previous-312.apk"

# Independently compare the immediately preceding signed APK.
gh api "repos/$repo/actions/runs/50167705507" | jq -e '.conclusion=="success" and .head_sha=="1294633053596685c73ac94f63c9a7d7732e83e9"'
gh api "repos/$repo/actions/artifacts/17172040661" | jq -e '.workflow_run.id==50167705507 and .expired==false and .name=="playforge-313-stream-build-only" and .digest=="sha256:267fcf8a19cbeb388bb65aa03c7d0018952af1a4e3fe5dade4001a879144b3ca" and .size_in_bytes==2948391646'
curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 2948391646 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17172040661/zip" -o "$RUNNER_TEMP/previous-313.zip"
echo "267fcf8a19cbeb388bb65aa03c7d0018952af1a4e3fe5dade4001a879144b3ca  $RUNNER_TEMP/previous-313.zip" | sha256sum -c -
unzip -p "$RUNNER_TEMP/previous-313.zip" PlayForge-preview-313.apk > "$RUNNER_TEMP/previous-313.apk"
rm "$RUNNER_TEMP/previous-313.zip"
echo "88e9d0c68cd9cb90a7c02c3fada7122a776425cf7c1836bd53e5cccffd4b6907  $RUNNER_TEMP/previous-313.apk" | sha256sum -c -
"$APKSIGNER" verify --print-certs "$RUNNER_TEMP/previous-313.apk" > "$RUNNER_TEMP/313-certs.txt"
sed -nE 's/^(Signer #[0-9]+|V[0-9]+ Signer):? certificate SHA-256 digest: ([0-9a-fA-F]{64})$/\2/p' "$RUNNER_TEMP/313-certs.txt" | sort -u > "$RUNNER_TEMP/313-digests.txt"
diff -u "$RUNNER_TEMP/313-digests.txt" "$RUNNER_TEMP/new-digests.txt"
"$AAPT" dump badging "$RUNNER_TEMP/previous-313.apk" | grep -E "^package: name='com.playforge.playforge' versionCode='313'"
python3 - "$RUNNER_TEMP/previous-313.apk" <<'PY314'
import hashlib,sys,zipfile
def protected(z):
    return {n for n in z.namelist() if (n.startswith("assets/diagnostic/") or n.startswith("lib/arm64-v8a/libplayforge_")) and not n.endswith("/")}
def sha(z,n):
    with z.open(n) as f: return hashlib.file_digest(f,"sha256").hexdigest()
with zipfile.ZipFile(sys.argv[1]) as old, zipfile.ZipFile("PlayForge-preview.apk") as new:
    session315={"assets/diagnostic/fixed315/trusted.bin"} | {f"assets/diagnostic/fixed315/{label}/{name}" for label in ("root","nested") for name in ("game.bin","config.bin","expected.sha256")}
    assert ((protected(new)-{"assets/library338/trusted.bin"})-{"assets/library334/trusted.bin"})==protected(old)|session315
    for n in protected(old):
        assert old.namelist().count(n)==new.namelist().count(n)==1
        assert old.getinfo(n).file_size==new.getinfo(n).file_size and sha(old,n)==sha(new,n),n
print("PF315_APK_PRESERVED_313_PAYLOADS_AND_SIGNING_OK")
PY314
rm "$RUNNER_TEMP/previous-313.apk"
mkdir -p "$dest/android314-source"
cp android/app/src/main/kotlin/com/playforge/playforge/SessionPreparation314.kt android/app/src/test/java/com/playforge/playforge/SessionPreparation314Test.kt "$dest/android314-source/"
cp "$RUNNER_TEMP/integrate-preview-314.sh" "$dest/android314-source/"
cp -a "$RUNNER_TEMP/pf314a-reviewed" "$dest/"
printf '%s\n' '314: imported game data disk and inert Wine session configuration only. No user game execution, graphical output or controls verified. Reviewed data size >64 MiB and <=2560 MiB; profile 8 vCPU / 3072 MiB / 1280x720.' > "$dest/android314-source/SCOPE.txt"

cp -r "$RUNNER_TEMP/pf313b-payload" "$RUNNER_TEMP/pf313b-evidence" "$dest/"
mkdir -p "$dest/android313-source"
cp android/app/src/main/java/com/playforge/playforge/SessionConfig313.java android/app/src/main/kotlin/com/playforge/playforge/{FixedSession313,SessionPins313}.kt "$dest/android313-source/"
printf '%s\n' '313: fixed synthetic sessions only; on-device execution pending. User game and controls not verified.' > "$dest/android313-source/SCOPE.txt"
cp -r "$RUNNER_TEMP/pf312-payload" "$RUNNER_TEMP/pf312-native" "$RUNNER_TEMP/pf312-evidence" "$RUNNER_TEMP/pf312-review" "$dest/"
mkdir -p "$dest/android312-source"
cp android/app/src/main/kotlin/com/playforge/playforge/FixedProfile309.kt android/app/src/test/java/com/playforge/playforge/FixedProfileEvidence309Test.kt "$dest/android312-source/"
printf '%s\n' '312: synthetic data disk only; Android large-data execution, user game execution and controls not yet verified.' > "$dest/android312-source/SCOPE.txt"

# Compare against exact successful 314 signed build as well.
gh api "repos/$repo/actions/runs/50180030263" | jq -e '.conclusion=="success" and .head_sha=="b84bcedf17b1d916837753f4bfd596eb16c4ab24"'
gh api "repos/$repo/actions/artifacts/17174984798" | jq -e '.workflow_run.id==50180030263 and .expired==false and .name=="playforge-314-stream-build-only" and .digest=="sha256:7eb48cd6c89ec35b1e9a7551dcc84cbe2be8cb10be1c8cc11014388c523c464c" and .size_in_bytes==2948446808'
curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 2948446808 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17174984798/zip" -o "$RUNNER_TEMP/previous-314.zip"
echo "7eb48cd6c89ec35b1e9a7551dcc84cbe2be8cb10be1c8cc11014388c523c464c  $RUNNER_TEMP/previous-314.zip" | sha256sum -c -
unzip -p "$RUNNER_TEMP/previous-314.zip" PlayForge-preview-314.apk > "$RUNNER_TEMP/previous-314.apk"
rm "$RUNNER_TEMP/previous-314.zip"
"$APKSIGNER" verify --print-certs "$RUNNER_TEMP/previous-314.apk" > "$RUNNER_TEMP/314-certs.txt"
sed -nE 's/^(Signer #[0-9]+|V[0-9]+ Signer):? certificate SHA-256 digest: ([0-9a-fA-F]{64})$/\2/p' "$RUNNER_TEMP/314-certs.txt" | sort -u > "$RUNNER_TEMP/314-digests.txt"
diff -u "$RUNNER_TEMP/314-digests.txt" "$RUNNER_TEMP/new-digests.txt"
"$AAPT" dump badging "$RUNNER_TEMP/previous-314.apk" | grep -E "^package: name='com.playforge.playforge' versionCode='314'"
python3 - "$RUNNER_TEMP/previous-314.apk" "$RUNNER_TEMP/pf315b-payload" <<'PY315'
import hashlib,sys,zipfile,pathlib
def protected(z):
    return {n for n in z.namelist() if (n.startswith("assets/diagnostic/") or n.startswith("lib/arm64-v8a/libplayforge_")) and not n.endswith("/")}
def sha(z,n):
    with z.open(n) as f: return hashlib.file_digest(f,"sha256").hexdigest()
p=pathlib.Path(sys.argv[2])
base="assets/diagnostic/fixed315/"
names={"trusted.bin"}|{f"{label}/{name}" for label in ("root","nested") for name in ("game.bin","config.bin","expected.sha256")}
with zipfile.ZipFile(sys.argv[1]) as old,zipfile.ZipFile("PlayForge-preview.apk") as new:
    assert ((protected(new)-{"assets/library338/trusted.bin"})-{"assets/library334/trusted.bin"})==protected(old)|{base+n for n in names}
    for n in protected(old):
        assert old.namelist().count(n)==new.namelist().count(n)==1
        assert old.getinfo(n).file_size==new.getinfo(n).file_size and sha(old,n)==sha(new,n),n
    for n in names:
        assert new.namelist().count(base+n)==1 and new.read(base+n)==(p/n).read_bytes()
print("PF315_APK_PRESERVED_314_PAYLOADS_AND_SIGNING_OK")
PY315
rm "$RUNNER_TEMP/previous-314.apk"
mkdir -p "$dest/android315-source"
cp android/app/src/main/kotlin/com/playforge/playforge/{FixedSession315,SessionPins315}.kt android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt "$dest/android315-source/"
cp "$RUNNER_TEMP/integrate-preview-315.sh" "$dest/android315-source/"
cp -a "$RUNNER_TEMP/pf315b-payload" "$RUNNER_TEMP/pf315b-evidence" "$dest/"
printf '%s\n' '315: fixed synthetic Windows process exits 0 and 23 only. Android execution pending. Imported user games, graphical output and controls are not verified or enabled.' > "$dest/android315-source/SCOPE.txt"

mkdir -p "$dest/android316-source"
cp android/app/src/main/kotlin/com/playforge/playforge/{PreparedSession316,FixedSession315,GameLibrary301}.kt "$dest/android316-source/"
cp "$RUNNER_TEMP/integrate-preview-316.sh" "$dest/android316-source/"
cp -a "$RUNNER_TEMP/pf316a-reviewed" "$dest/"
printf '%s\n' '316: fixed synthetic process via prepared disk staging; imported library disk validation only. No imported EXE executed. Android runtime and graphics not yet verified.' > "$dest/android316-source/SCOPE.txt"

mkdir -p "$dest/android317-source"
cp android/app/src/main/kotlin/com/playforge/playforge/{PreparedSession316,FixedSession315,GameLibrary301}.kt android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt "$dest/android317-source/"
cp android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt lib/features/library/presentation/game_library_screen.dart test/game_library301_test.dart "$dest/android317-source/"
cp "$RUNNER_TEMP/integrate-preview-317.sh" "$dest/android317-source/"
printf '%s\n' '317: explicit experimental offline library process session, disposable VM, no display, input, network or persistent saves. Imported game compatibility and Android runtime not yet verified.' > "$dest/android317-source/SCOPE.txt"
python3 - <<'PY318'
from pathlib import Path
import hashlib, os, zipfile
base=Path("android/app/src/main")
name="assets/library318/trusted.bin"
e=Path(os.environ["RUNNER_TEMP"],"pf318a-reviewed")
expected=(base/"assets/diagnostic/wine11-170-bootstrap.bin").read_bytes()+(e/"trusted.cpio.gz").read_bytes()
assert (base/name).read_bytes()==expected
with zipfile.ZipFile("PlayForge-preview.apk") as apk:
    assert [n for n in apk.namelist() if n.startswith("assets/library318/") and not n.endswith("/")] == [name]
    assert apk.read(name)==expected
print("PF318_APK_REVIEWED_WINE_OUTPUT_PAYLOAD_OK",hashlib.sha256(expected).hexdigest())
PY318
mkdir -p "$dest/android318-source"
cp android/app/src/main/kotlin/com/playforge/playforge/FixedSession315.kt android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt "$dest/android318-source/"
cp "$RUNNER_TEMP/integrate-preview-318.sh" "$dest/android318-source/"
cp -a "$RUNNER_TEMP/pf318a-reviewed" "$dest/"
printf '%s\n' '318: bounded Wine application stdout/stderr diagnostics for the offline imported library session. Graphics, controls and game compatibility are not verified.' > "$dest/android318-source/SCOPE.txt"
python3 - <<'PY319'
from pathlib import Path
import hashlib, os, zipfile
base=Path("android/app/src/main")
e=Path(os.environ["RUNNER_TEMP"],"pf319a-reviewed")
name="assets/library319/trusted.bin"
expected=(base/"assets/diagnostic/wine11-170-bootstrap.bin").read_bytes()+(e/"trusted.cpio.gz").read_bytes()
assert (base/name).read_bytes()==expected
prior="assets/library318/trusted.bin"
with zipfile.ZipFile("PlayForge-preview.apk") as apk:
    assert [n for n in apk.namelist() if n.startswith("assets/library319/") and not n.endswith("/")] == [name]
    assert apk.read(name)==expected
    assert hashlib.sha256(apk.read(prior)).hexdigest()=="3d23f96fb8ee963b39db77ea0e2dee203855d0f75504736212ca136d7240bffa"
    digest=hashlib.sha256(expected).hexdigest()
    assert digest == "511080c5e8f3e45268aa2f3199d987e20fdd15a744071d2c94e47edd11a5e4a9"
print("PF319_APK_REVIEWED_SOFTPIPE_BOOT_OK",digest)
PY319
mkdir -p "$dest/android319-source"
cp android/app/src/main/kotlin/com/playforge/playforge/FixedSession315.kt android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt "$dest/android319-source/"
cp "$RUNNER_TEMP/integrate-preview-319.sh" "$RUNNER_TEMP/pf319-verify.py" "$dest/android319-source/"
cp -a "$RUNNER_TEMP/pf319a-reviewed" "$dest/"
printf '%s\n' '319: exact independently host-tested Softpipe GLX/OpenGL 3.3 boot for imported offline Wine sessions. On-device results, EGL loading, Android display transport, game controls, game compatibility and hardware acceleration are not verified.' > "$dest/android319-source/SCOPE.txt"
python3 - <<'PY320'
from pathlib import Path
import hashlib, os, zipfile
base=Path("android/app/src/main")
e=Path(os.environ["RUNNER_TEMP"],"pf320a-reviewed")
name="assets/library320/trusted.bin"
expected=(base/"assets/diagnostic/wine11-170-bootstrap.bin").read_bytes()+(e/"trusted.cpio.gz").read_bytes()
assert (base/name).read_bytes()==expected
with zipfile.ZipFile("PlayForge-preview.apk") as apk:
    assert [n for n in apk.namelist() if n.startswith("assets/library320/") and not n.endswith("/")] == [name]
    assert apk.read(name)==expected
    assert hashlib.sha256(apk.read("assets/library319/trusted.bin")).hexdigest()=="511080c5e8f3e45268aa2f3199d987e20fdd15a744071d2c94e47edd11a5e4a9"
    digest=hashlib.sha256(expected).hexdigest()
    assert digest=="7dca5642fd854662b7aab0980fa6a7972695fc53bdb7972782a0179364e553da"
    licenses={p.relative_to(base).as_posix():p for p in (base/"assets/licenses/pf320").rglob("*") if p.is_file()}
    assert len(licenses)>=23 and {n for n in apk.namelist() if n.startswith("assets/licenses/pf320/") and not n.endswith("/")}==set(licenses)
    for n,p in licenses.items():
        assert apk.read(n)==p.read_bytes(),n
print("PF320_APK_REVIEWED_EGL_VULKAN_BOOT_AND_LICENSES_OK",digest)
PY320
mkdir -p "$dest/android320-source"
cp android/app/src/main/kotlin/com/playforge/playforge/FixedSession315.kt android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt "$dest/android320-source/"
cp "$RUNNER_TEMP/integrate-preview-320.sh" "$RUNNER_TEMP/pf320-verify.py" "$RUNNER_TEMP/pf320-bundle.py" "$dest/android320-source/"
cp -a "$RUNNER_TEMP/pf320a-reviewed" "$dest/"
printf '%s\n' '320: exact independently host-tested Debian EGL and Vulkan CPU software driver supplement, with retained Softpipe/OpenGL 3.3. Android EGL, Vulkan, display transport, game controls, compatibility, sound, and Adreno hardware acceleration await device tests.' > "$dest/android320-source/SCOPE.txt"

# Compare the immediately prior signed APK and allow exactly one reviewed new asset.
gh api "repos/$repo/actions/artifacts/17354580457" | jq -e '.workflow_run.id==50593974119 and .expired==false and .name=="PlayForge-preview-321.apk" and .size_in_bytes==1008508965 and .digest=="sha256:2dcbfc7fc193c9a5343840c6f642b4df405dd5a277905fdc352e6704090d9a17"'
old321="$RUNNER_TEMP/previous-321.apk"
if ! curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 1008508965 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17354580457/zip" -o "$old321" || ! echo "2dcbfc7fc193c9a5343840c6f642b4df405dd5a277905fdc352e6704090d9a17  $old321" | sha256sum -c -; then
    rm -f "$old321"
    gh api "repos/$repo/actions/artifacts/17354296511" | jq -e '.workflow_run.id==50593974119 and .expired==false and .size_in_bytes==3065024153 and .digest=="sha256:5a0da8869a5ecb7cfcd70c9f5b181b63cf59a5c73e0dc91d7bc64c2d79c3b687"'
    curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 3065024153 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17354296511/zip" -o "$RUNNER_TEMP/previous-321.zip"
    echo "5a0da8869a5ecb7cfcd70c9f5b181b63cf59a5c73e0dc91d7bc64c2d79c3b687  $RUNNER_TEMP/previous-321.zip" | sha256sum -c -
    unzip -p "$RUNNER_TEMP/previous-321.zip" PlayForge-preview-321.apk > "$old321"
    rm "$RUNNER_TEMP/previous-321.zip"
fi
echo "2dcbfc7fc193c9a5343840c6f642b4df405dd5a277905fdc352e6704090d9a17  $old321" | sha256sum -c -
"$APKSIGNER" verify --print-certs "$old321" > "$RUNNER_TEMP/321-certs.txt"
sed -nE 's/^(Signer #[0-9]+|V[0-9]+ Signer):? certificate SHA-256 digest: ([0-9a-fA-F]{64})$/\2/p' "$RUNNER_TEMP/321-certs.txt" | sort -u > "$RUNNER_TEMP/321-digests.txt"
diff -u "$RUNNER_TEMP/321-digests.txt" "$RUNNER_TEMP/new-digests.txt"
"$AAPT" dump badging "$old321" | grep -E "^package: name='com.playforge.playforge' versionCode='321'"
python3 - "$old321" <<'PY322'
from pathlib import Path
import hashlib,sys,zipfile,os
base=Path("android/app/src/main")
e=Path(os.environ["RUNNER_TEMP"],"pf322a-reviewed")
name="assets/library322/trusted.bin"
expected=(base/"assets/diagnostic/wine11-170-bootstrap.bin").read_bytes()+(e/"trusted.cpio.gz").read_bytes()
assert (base/name).read_bytes()==expected
assert hashlib.sha256((e/"trusted.cpio.gz").read_bytes()).hexdigest()=="a8b733a98725cd9592a2b1e1a544ac78d831ad82a049bd6cc03cdea8bc5eee83"
def protected(z):
    return {n for n in z.namelist() if (n.startswith(("assets/diagnostic/","assets/library","assets/licenses/pf320/","lib/arm64-v8a/libplayforge_"))) and not n.endswith("/")}
def digest(z,n):
    with z.open(n) as f: return hashlib.file_digest(f,"sha256").hexdigest()
with zipfile.ZipFile(sys.argv[1]) as old, zipfile.ZipFile("PlayForge-preview.apk") as new:
    assert name not in protected(old)
    assert ((protected(new)-{"assets/library338/trusted.bin"})-{"assets/library334/trusted.bin"})==protected(old)|{name,"assets/library323/trusted.bin","assets/library324/trusted.bin","assets/library325/trusted.bin","assets/library328/trusted.bin","assets/library330/trusted.bin"},(protected(old)-(protected(new)-{"assets/library338/trusted.bin"}),(protected(new)-{"assets/library338/trusted.bin"})-protected(old))
    for n in sorted(protected(old)):
        assert old.namelist().count(n)==new.namelist().count(n)==1,n
        assert old.getinfo(n).file_size==new.getinfo(n).file_size and digest(old,n)==digest(new,n),n
    assert new.namelist().count(name)==1 and new.read(name)==expected
s=(base/"kotlin/com/playforge/playforge/FixedSession315.kt").read_text()
assert 'LibraryCpu321.model(imported != null)' in s and '"-cpu", guestCpuModel, "-smp"' in s
assert 'if (imported) "Nehalem,-vmx" else "max"' in s
assert hashlib.sha256(expected).hexdigest()=="f891d4799bf3279089a00e77cbf48c657ea2620c2ec54f95b3468e44d465e587"
assert 'LibraryLaunch322.report(rawLog)' in s
print("PF322_APK_PRESERVED_321_ENGINE_GRAPHICS_AND_SIGNING_OK",hashlib.sha256(expected).hexdigest())
PY322
rm "$old321"
mkdir -p "$dest/android321-source" "$dest/android322-source"
cp "$RUNNER_TEMP/integrate-preview-321.sh" "$RUNNER_TEMP/pf321-verify.py" "$dest/android321-source/"
cp -a "$RUNNER_TEMP/pf321a-reviewed" "$dest/"
cp android/app/src/main/kotlin/com/playforge/playforge/FixedSession315.kt android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt "$dest/android322-source/"
cp "$RUNNER_TEMP/integrate-preview-322.sh" "$RUNNER_TEMP/pf322-adapt.py" "$RUNNER_TEMP/pf322-verify.py" "$dest/android322-source/"
cp -a "$RUNNER_TEMP/pf322a-reviewed" "$dest/"
printf '%s\n' '322: exact host-tested Godot 4.6.1 Compatibility/OpenGL launch request chosen by fixed executable string checks. Generic Vulkan shader readback and Godot 16/16 pixel readback verified on host. Unchanged signed Debian libraries and Nehalem CPU request. Android game rendering, performance, hardware acceleration, controls and sound remain unverified.' > "$dest/android322-source/SCOPE.txt"

# PF323: revalidate the immediately previous signed APK and every protected payload.
gh api "repos/$repo/actions/artifacts/17370363841" | jq -e '.workflow_run.id==50634655986 and .expired==false and .name=="PlayForge-preview-322.apk" and .size_in_bytes==1031585660 and .digest=="sha256:d1bc5111b54aa1397d7b12adf8748a1e92571574b1fb944d7ddb2c5ef5cdf3cd"'
old322="$RUNNER_TEMP/previous-322.apk"
if ! curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 1031585660 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17370363841/zip" -o "$old322" || ! echo "d1bc5111b54aa1397d7b12adf8748a1e92571574b1fb944d7ddb2c5ef5cdf3cd  $old322" | sha256sum -c -; then
    rm -f "$old322"
    gh api "repos/$repo/actions/artifacts/17370239638" | jq -e '.workflow_run.id==50634655986 and .expired==false and .size_in_bytes==3132090873 and .digest=="sha256:4a3d4e0d6dde3344d73aebe5c684a4efee4f5c24fd123dcd1fe6b46a72a58ff7"'
    curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 3132090873 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17370239638/zip" -o "$RUNNER_TEMP/previous-322.zip"
    echo "4a3d4e0d6dde3344d73aebe5c684a4efee4f5c24fd123dcd1fe6b46a72a58ff7  $RUNNER_TEMP/previous-322.zip" | sha256sum -c -
    unzip -p "$RUNNER_TEMP/previous-322.zip" PlayForge-preview-322.apk > "$old322"
    rm "$RUNNER_TEMP/previous-322.zip"
fi
echo "d1bc5111b54aa1397d7b12adf8748a1e92571574b1fb944d7ddb2c5ef5cdf3cd  $old322" | sha256sum -c -
"$APKSIGNER" verify --print-certs "$old322" > "$RUNNER_TEMP/322-certs.txt"
sed -nE 's/^(Signer #[0-9]+|V[0-9]+ Signer):? certificate SHA-256 digest: ([0-9a-fA-F]{64})$/\2/p' "$RUNNER_TEMP/322-certs.txt" | sort -u > "$RUNNER_TEMP/322-digests.txt"
diff -u "$RUNNER_TEMP/322-digests.txt" "$RUNNER_TEMP/new-digests.txt"
"$AAPT" dump badging "$old322" | grep -E "^package: name='com.playforge.playforge' versionCode='322'"
python3 - "$old322" <<'PY323'
from pathlib import Path
import hashlib,sys,zipfile,os
base=Path("android/app/src/main")
e=Path(os.environ["RUNNER_TEMP"],"pf323a-reviewed")
name="assets/library323/trusted.bin"
expected=(base/"assets/diagnostic/wine11-170-bootstrap.bin").read_bytes()+(e/"trusted.cpio.gz").read_bytes()
assert (base/name).read_bytes()==expected
assert hashlib.sha256((e/"trusted.cpio.gz").read_bytes()).hexdigest()=="b75884150957bb6eec1d669be53a5c82545667764412174ae504ec26e1c251ac"
def protected(z):
    return {n for n in z.namelist() if (n.startswith(("assets/diagnostic/","assets/library","assets/licenses/pf320/","lib/arm64-v8a/libplayforge_"))) and not n.endswith("/")}
def digest(z,n):
    with z.open(n) as f: return hashlib.file_digest(f,"sha256").hexdigest()
with zipfile.ZipFile(sys.argv[1]) as old, zipfile.ZipFile("PlayForge-preview.apk") as new:
    assert name not in protected(old)
    assert ((protected(new)-{"assets/library338/trusted.bin"})-{"assets/library334/trusted.bin"})==protected(old)|{name,"assets/library324/trusted.bin","assets/library325/trusted.bin","assets/library328/trusted.bin","assets/library330/trusted.bin"},(protected(old)-(protected(new)-{"assets/library338/trusted.bin"}),(protected(new)-{"assets/library338/trusted.bin"})-protected(old))
    for n in sorted(protected(old)):
        assert old.namelist().count(n)==new.namelist().count(n)==1,n
        assert old.getinfo(n).file_size==new.getinfo(n).file_size and digest(old,n)==digest(new,n),n
    assert new.namelist().count(name)==1 and new.read(name)==expected
s=(base/"kotlin/com/playforge/playforge/FixedSession315.kt").read_text()
assert 'LibraryCpu321.model(imported != null)' in s and '"-cpu", guestCpuModel, "-smp"' in s
assert 'if (imported) "Nehalem,-vmx" else "max"' in s
assert hashlib.sha256(expected).hexdigest()=="91153e0fafac58f7ead28041491c7d6b988448362b60f35735845435c08feaf8"
assert 'LibraryObservation323.report(rawLog, renderThreads)' in s and 'LibraryLaunch322.report(rawLog)' in s
print("PF323_APK_PRESERVED_322_ENGINE_GRAPHICS_AND_SIGNING_OK",hashlib.sha256(expected).hexdigest())
PY323
rm "$old322"
mkdir -p "$dest/android323-source"
cp android/app/src/main/kotlin/com/playforge/playforge/FixedSession315.kt android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt "$dest/android323-source/"
cp "$RUNNER_TEMP/integrate-preview-323.sh" "$RUNNER_TEMP/pf323-adapt.py" "$RUNNER_TEMP/pf323-verify.py" "$dest/android323-source/"
cp -a "$RUNNER_TEMP/pf323a-reviewed" "$dest/"
printf '%s\n' '323: exact host-tested Godot 4.6.1 Compatibility client with llvmpipe, two requested threads, requested 640x360 and Dummy audio. Generic sessions unchanged. Host Godot shader readback 16/16; guest-wide CPU counters are diagnostic only. X11 root window and hash collection unavailable on the host fixture. Android game rendering, display transport, controls, sound and hardware acceleration remain unverified. Guest timeout and resources unchanged.' > "$dest/android323-source/SCOPE.txt"

# PF324: authenticate previous signed 323 and prove exact preservation of every protected entry.
gh api "repos/$repo/actions/artifacts/17374936024" | jq -e '.workflow_run.id==50644019102 and .expired==false and .name=="PlayForge-preview-323.apk" and .size_in_bytes==1054664183 and .digest=="sha256:b55992e9c21cbb4f6df39831e19ace458e142250dd8751db0e9bb37f9f120aa8"'
old323="$RUNNER_TEMP/previous-323.apk"
if ! curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 1054664183 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17374936024/zip" -o "$old323" || ! echo "b55992e9c21cbb4f6df39831e19ace458e142250dd8751db0e9bb37f9f120aa8  $old323" | sha256sum -c -; then
    rm -f "$old323"
    gh api "repos/$repo/actions/artifacts/17374498362" | jq -e '.workflow_run.id==50644019102 and .expired==false and .size_in_bytes==3199175135 and .digest=="sha256:353e312a5241fe8d8c7008cca8f4b2e550b85a36e81103219026ea94150d383b"'
    curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 3199175135 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17374498362/zip" -o "$RUNNER_TEMP/previous-323.zip"
    echo "353e312a5241fe8d8c7008cca8f4b2e550b85a36e81103219026ea94150d383b  $RUNNER_TEMP/previous-323.zip" | sha256sum -c -
    unzip -p "$RUNNER_TEMP/previous-323.zip" PlayForge-preview-323.apk > "$old323"
    rm "$RUNNER_TEMP/previous-323.zip"
fi
echo "b55992e9c21cbb4f6df39831e19ace458e142250dd8751db0e9bb37f9f120aa8  $old323" | sha256sum -c -
"$APKSIGNER" verify --print-certs "$old323" > "$RUNNER_TEMP/323-certs.txt"
sed -nE 's/^(Signer #[0-9]+|V[0-9]+ Signer):? certificate SHA-256 digest: ([0-9a-fA-F]{64})$/\2/p' "$RUNNER_TEMP/323-certs.txt" | sort -u > "$RUNNER_TEMP/323-digests.txt"
diff -u "$RUNNER_TEMP/323-digests.txt" "$RUNNER_TEMP/new-digests.txt"
"$AAPT" dump badging "$old323" | grep -E "^package: name='com.playforge.playforge' versionCode='323'"
python3 - "$old323" <<'PY324'
from pathlib import Path
import hashlib,sys,zipfile,os
base=Path("android/app/src/main")
e=Path(os.environ["RUNNER_TEMP"],"pf324a-reviewed")
name="assets/library324/trusted.bin"
expected=(base/"assets/diagnostic/wine11-170-bootstrap.bin").read_bytes()+(e/"trusted.cpio.gz").read_bytes()
assert (base/name).read_bytes()==expected
assert hashlib.sha256((e/"trusted.cpio.gz").read_bytes()).hexdigest()=="d72d35c586365dd48cc1a6739015808f190d5a921ddd3ee5a67cfd3c128da8b5"
assert hashlib.sha256((e/"trusted-supplement/pf324-x11-probe").read_bytes()).hexdigest()=="303677b1fa764d621e77a77816aba4d065b50eb544d3e9ef041aad70b0a4968f"
def protected(z):
    return {n for n in z.namelist() if (n.startswith(("assets/diagnostic/","assets/library","assets/licenses/pf320/","lib/arm64-v8a/libplayforge_"))) and not n.endswith("/")}
def digest(z,n):
    with z.open(n) as f: return hashlib.file_digest(f,"sha256").hexdigest()
with zipfile.ZipFile(sys.argv[1]) as old, zipfile.ZipFile("PlayForge-preview.apk") as new:
    assert name not in protected(old)
    assert ((protected(new)-{"assets/library338/trusted.bin"})-{"assets/library334/trusted.bin"})==protected(old)|{name,"assets/library325/trusted.bin","assets/library328/trusted.bin","assets/library330/trusted.bin"},(protected(old)-(protected(new)-{"assets/library338/trusted.bin"}),(protected(new)-{"assets/library338/trusted.bin"})-protected(old))
    for n in sorted(protected(old)):
        assert old.namelist().count(n)==new.namelist().count(n)==1,n
        assert old.getinfo(n).file_size==new.getinfo(n).file_size and digest(old,n)==digest(new,n),n
    assert new.namelist().count(name)==1 and new.read(name)==expected
s=(base/"kotlin/com/playforge/playforge/FixedSession315.kt").read_text()
assert 'LibraryCpu321.model(imported != null)' in s and '"-cpu", guestCpuModel, "-smp"' in s
assert 'if (imported) "Nehalem,-vmx" else "max"' in s
assert hashlib.sha256(expected).hexdigest()=="e0dd753e73cb106d81c15f77c029f50c55e7317c6b7e463d792557baa4bd8e56"
assert 'LibraryX11324.report(rawLog, renderThreads)' in s and 'LibraryObservation323.report(rawLog, renderThreads)' in s and 'LibraryLaunch322.report(rawLog)' in s
print("PF324_APK_PRESERVED_323_ENGINE_GRAPHICS_AND_SIGNING_OK",hashlib.sha256(expected).hexdigest())
PY324
rm "$old323"
mkdir -p "$dest/android324-source"
cp android/app/src/main/kotlin/com/playforge/playforge/FixedSession315.kt android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt "$dest/android324-source/"
cp "$RUNNER_TEMP/integrate-preview-324.sh" "$RUNNER_TEMP/pf324-adapt.py" "$RUNNER_TEMP/pf324-verify.py" "$RUNNER_TEMP/pf324-verify-bundle.py" "$RUNNER_TEMP/pf324-x11-probe.c" "$RUNNER_TEMP/pf324-probe.gd" "$RUNNER_TEMP/pf324-proof.sh" "$dest/android324-source/"
cp -a "$RUNNER_TEMP/pf324a-reviewed" "$dest/"
printf '%s\n' '324: exact host-tested read-only X11 root pixel sampling and comm-matched CPU counters. Original Godot 4.6.1 fixture achieved independent green-to-red root pixel change with visible window and matched process activity. Generic launch unchanged, 323 renderer policy and timeout unchanged. Root samples are not game FPS; process matching is by truncated comm name, not unique identity. No screenshots or window titles leave the guest. Android game rendering, display transport, controls, sound and hardware acceleration remain unverified.' > "$dest/android324-source/SCOPE.txt"

# PF325: authenticate previous signed 324 and prove exact preservation of every protected entry.
gh api "repos/$repo/actions/artifacts/17380093003" | jq -e '.workflow_run.id==50656092993 and .expired==false and .name=="PlayForge-preview-324.apk" and .size_in_bytes==1077750670 and .digest=="sha256:cb3beef703f5421442831e3558a9fb519739c077ec6e0137e6c6937b0400a5f7"'
old324="$RUNNER_TEMP/previous-324.apk"
if ! curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 1077750670 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17380093003/zip" -o "$old324" || ! echo "cb3beef703f5421442831e3558a9fb519739c077ec6e0137e6c6937b0400a5f7  $old324" | sha256sum -c -; then
    rm -f "$old324"
    gh api "repos/$repo/actions/artifacts/17379988465" | jq -e '.workflow_run.id==50656092993 and .expired==false and .size_in_bytes==3266299124 and .digest=="sha256:2d9e7651a3c7b6d1efcba8e91dcae6b5e72e157c119c38f33c7d1e47831c950e"'
    curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 3266299124 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17379988465/zip" -o "$RUNNER_TEMP/previous-324.zip"
    echo "2d9e7651a3c7b6d1efcba8e91dcae6b5e72e157c119c38f33c7d1e47831c950e  $RUNNER_TEMP/previous-324.zip" | sha256sum -c -
    unzip -p "$RUNNER_TEMP/previous-324.zip" PlayForge-preview-324.apk > "$old324"
    rm "$RUNNER_TEMP/previous-324.zip"
fi
echo "cb3beef703f5421442831e3558a9fb519739c077ec6e0137e6c6937b0400a5f7  $old324" | sha256sum -c -
"$APKSIGNER" verify --print-certs "$old324" > "$RUNNER_TEMP/324-certs.txt"
sed -nE 's/^(Signer #[0-9]+|V[0-9]+ Signer):? certificate SHA-256 digest: ([0-9a-fA-F]{64})$/\2/p' "$RUNNER_TEMP/324-certs.txt" | sort -u > "$RUNNER_TEMP/324-digests.txt"
diff -u "$RUNNER_TEMP/324-digests.txt" "$RUNNER_TEMP/new-digests.txt"
"$AAPT" dump badging "$old324" | grep -E "^package: name='com.playforge.playforge' versionCode='324'"
python3 - "$old324" <<'PY325'
from pathlib import Path
import hashlib,sys,zipfile,os
base=Path("android/app/src/main")
e=Path(os.environ["RUNNER_TEMP"],"pf325a-reviewed")
name="assets/library325/trusted.bin"
expected=(base/"assets/diagnostic/wine11-170-bootstrap.bin").read_bytes()+(e/"trusted.cpio.gz").read_bytes()
assert (base/name).read_bytes()==expected
assert hashlib.sha256((e/"trusted.cpio.gz").read_bytes()).hexdigest()=="fa55da3e763f3bb5249f8d2229335002f5c181b8085cf8e1636a4c557115336d"
assert hashlib.sha256((e/"trusted-supplement/pf324-x11-probe").read_bytes()).hexdigest()=="32dbeb37f37cf5f776be8352b3527f34cfe7180f2f2da7c670d2b994134f3a62"
def protected(z):
    return {n for n in z.namelist() if (n.startswith(("assets/diagnostic/","assets/library","assets/licenses/pf320/","lib/arm64-v8a/libplayforge_"))) and not n.endswith("/")}
def digest(z,n):
    with z.open(n) as f: return hashlib.file_digest(f,"sha256").hexdigest()
with zipfile.ZipFile(sys.argv[1]) as old, zipfile.ZipFile("PlayForge-preview.apk") as new:
    assert name not in protected(old)
    assert ((protected(new)-{"assets/library338/trusted.bin"})-{"assets/library334/trusted.bin"})==protected(old)|{name,"assets/library328/trusted.bin","assets/library330/trusted.bin"},(protected(old)-(protected(new)-{"assets/library338/trusted.bin"}),(protected(new)-{"assets/library338/trusted.bin"})-protected(old))
    for n in sorted(protected(old)):
        assert old.namelist().count(n)==new.namelist().count(n)==1,n
        assert old.getinfo(n).file_size==new.getinfo(n).file_size and digest(old,n)==digest(new,n),n
    assert new.namelist().count(name)==1 and new.read(name)==expected
s=(base/"kotlin/com/playforge/playforge/FixedSession315.kt").read_text()
assert 'LibraryCpu321.model(imported != null)' in s and '"-cpu", guestCpuModel, "-smp"' in s
assert 'if (imported) "Nehalem,-vmx" else "max"' in s
assert 'else "library328/trusted.bin"' in Path(os.environ["RUNNER_TEMP"],"pf329-integrated","FixedSession315.kt").read_text()
assert 'LibraryX11324.report(rawLog, renderThreads)' in s and 'LibraryObservation323.report(rawLog, renderThreads)' in s and 'LibraryLaunch322.report(rawLog)' in s
assert 'LibraryFrame325.parse(rawLog)' in s and 'LibraryFrame325.report(rawLog,readback)' in s
assert '"rootSnapshots" to snapshots' in s and 'else 3600000L' in s
print("PF325_APK_PRESERVED_324_ENGINE_GRAPHICS_AND_SIGNING_OK",hashlib.sha256(expected).hexdigest())
PY325
rm "$old324"
mkdir -p "$dest/android325-source"
cp android/app/src/main/kotlin/com/playforge/playforge/FixedSession315.kt android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt "$dest/android325-source/"
cp "$RUNNER_TEMP/integrate-preview-325.sh" "$RUNNER_TEMP/pf325-adapt.py" "$RUNNER_TEMP/pf325-verify.py" "$RUNNER_TEMP/pf325-verify-bundle.py" "$RUNNER_TEMP/pf325-x11-probe.c" "$RUNNER_TEMP/pf325-probe.gd" "$RUNNER_TEMP/pf325-proof.sh" "$dest/android325-source/"
cp android/app/src/main/kotlin/com/playforge/playforge/LibraryFrame325.kt android/app/src/test/java/com/playforge/playforge/LibraryFrame325Test.kt lib/features/library/presentation/game_library_screen.dart "$dest/android325-source/"
cp -a "$RUNNER_TEMP/pf325a-reviewed" "$dest/"
printf '%s\n' '325: independently verified original Godot 4.6.1 fixture, three bounded RGB565 snapshots and green-to-red pixel readback; selected Godot request timeout 2400s, verbose Wine/Godot trace, 30s observation cadence. Android library VM limit 3600s and at most four local decoded root snapshots after verified session completion; no live display, game FPS, controls, sound, hardware acceleration or on-device game compatibility proof.' > "$dest/android325-source/SCOPE.txt"

# PF328: authenticate previous signed 325 and prove exact preservation of every protected entry.
gh api "repos/$repo/actions/artifacts/17384851357" | jq -e '.workflow_run.id==50669087954 and .expired==false and .name=="PlayForge-preview-325.apk" and .size_in_bytes==1100839293 and .digest=="sha256:fdb10a0eb6b357f82238d63c6551b0cbd144b3b1cebf396187fa7becd71fdee2"'
old325="$RUNNER_TEMP/previous-325.apk"
if ! curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 1100839293 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17384851357/zip" -o "$old325" || ! echo "fdb10a0eb6b357f82238d63c6551b0cbd144b3b1cebf396187fa7becd71fdee2  $old325" | sha256sum -c -; then
    rm -f "$old325"
    gh api "repos/$repo/actions/artifacts/17384024575" | jq -e '.workflow_run.id==50669087954 and .expired==false and .size_in_bytes==3333442002 and .digest=="sha256:b835ae798d30a2fc322e9392c72d8602a17106a61580b3e4ce6c8ec6654237df"'
    curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 3333442002 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17384024575/zip" -o "$RUNNER_TEMP/previous-325.zip"
    echo "b835ae798d30a2fc322e9392c72d8602a17106a61580b3e4ce6c8ec6654237df  $RUNNER_TEMP/previous-325.zip" | sha256sum -c -
    unzip -p "$RUNNER_TEMP/previous-325.zip" PlayForge-preview-325.apk > "$old325"
    rm "$RUNNER_TEMP/previous-325.zip"
fi
echo "fdb10a0eb6b357f82238d63c6551b0cbd144b3b1cebf396187fa7becd71fdee2  $old325" | sha256sum -c -
"$APKSIGNER" verify --print-certs "$old325" > "$RUNNER_TEMP/325-certs.txt"
sed -nE 's/^(Signer #[0-9]+|V[0-9]+ Signer):? certificate SHA-256 digest: ([0-9a-fA-F]{64})$/\2/p' "$RUNNER_TEMP/325-certs.txt" | sort -u > "$RUNNER_TEMP/325-digests.txt"
diff -u "$RUNNER_TEMP/325-digests.txt" "$RUNNER_TEMP/new-digests.txt"
"$AAPT" dump badging "$old325" | grep -E "^package: name='com.playforge.playforge' versionCode='325'"
python3 - "$old325" <<'PY328'
from pathlib import Path
import hashlib,sys,zipfile,os
base=Path("android/app/src/main")
e=Path(os.environ["RUNNER_TEMP"],"pf326b-reviewed")
name="assets/library328/trusted.bin"
expected=(base/"assets/diagnostic/wine11-170-bootstrap.bin").read_bytes()+(e/"trusted.cpio.gz").read_bytes()
assert (base/name).read_bytes()==expected
assert hashlib.sha256((e/"trusted.cpio.gz").read_bytes()).hexdigest()=="b36dfa2ed8bb7f9a4e1a9402b9a597d693d63ec3735989a5f5a74fbdab241824"
assert hashlib.sha256((e/"trusted-supplement/pf324-x11-probe").read_bytes()).hexdigest()=="32dbeb37f37cf5f776be8352b3527f34cfe7180f2f2da7c670d2b994134f3a62"
def protected(z):
    return {n for n in z.namelist() if (n.startswith(("assets/diagnostic/","assets/library","assets/licenses/pf320/","lib/arm64-v8a/libplayforge_"))) and not n.endswith("/")}
def digest(z,n):
    with z.open(n) as f: return hashlib.file_digest(f,"sha256").hexdigest()
with zipfile.ZipFile(sys.argv[1]) as old, zipfile.ZipFile("PlayForge-preview.apk") as new:
    assert name not in protected(old)
    assert ((protected(new)-{"assets/library338/trusted.bin"})-{"assets/library334/trusted.bin"})==protected(old)|{name,"assets/library330/trusted.bin"},(protected(old)-(protected(new)-{"assets/library338/trusted.bin"}),(protected(new)-{"assets/library338/trusted.bin"})-protected(old))
    for n in sorted(protected(old)):
        assert old.namelist().count(n)==new.namelist().count(n)==1,n
        assert old.getinfo(n).file_size==new.getinfo(n).file_size and digest(old,n)==digest(new,n),n
    assert new.namelist().count(name)==1 and new.read(name)==expected
    license="assets/licenses/pf326b/libxtst6-copyright.txt"
    assert new.namelist().count(license)==1 and new.read(license)==(e/"pf326b-xtst-copyright.txt").read_bytes()
s=(base/"kotlin/com/playforge/playforge/FixedSession315.kt").read_text()
assert 'LibraryCpu321.model(imported != null)' in s and '"-cpu", guestCpuModel, "-smp"' in s
assert 'if (imported) "Nehalem,-vmx" else "max"' in s
prior_source=Path(os.environ["RUNNER_TEMP"],"pf329-integrated","FixedSession315.kt").read_text()
assert 'else "library328/trusted.bin"' in prior_source and hashlib.sha256(expected).hexdigest() in prior_source
assert 'LibraryX11324.report(rawLog, renderThreads)' in s and 'LibraryObservation323.report(rawLog, renderThreads)' in s and 'LibraryLaunch322.report(rawLog)' in s
assert 'LibraryFrame325.parse(rawLog)' in s and 'LibraryFrame325.report(rawLog,readback)' in s
assert '"rootSnapshots" to snapshots' in s and 'else 3600000L' in s
assert 'LibraryLive328.attach()' in s and 'bridge.filter(buf,n)' in s and 'bridge?.command(SystemClock.elapsedRealtime())' in s
print("PF328_APK_PRESERVED_325_ENGINE_GRAPHICS_AND_SIGNING_OK",hashlib.sha256(expected).hexdigest())
PY328
rm "$old325"
mkdir -p "$dest/android328-source"
cp "$RUNNER_TEMP/pf328-integrated/"* "$dest/android328-source/"
cp "$RUNNER_TEMP/integrate-preview-328.sh" "$RUNNER_TEMP/patch.py" "$RUNNER_TEMP"/pf326b-{adapt.py,verify.py,verify-bundle.py,live.c,drive.py,prepare-xtst.sh,proof.sh,probe.gd} "$dest/android328-source/"
cp -a "$RUNNER_TEMP/pf326b-reviewed" "$dest/"
printf '%s\n' '328: PF326B ARM64-host independent verified XTEST click and RGB565 pixel change; Android bounded requested root previews and single click forwarding; retained Nehalem 8 vCPU 3072 MiB llvmpipe 2 threads compatibility 640x360 Dummy audio. Android device interactive response, live full-rate video, game FPS, hardware acceleration and audio not verified.' > "$dest/android328-source/SCOPE.txt"


# PF329: authenticate the exact successful device-tested 328 build and require unchanged protected inputs.
ref328=8974169edab0c7627508ba0c0ebccbdae53542fa
gh api "repos/$repo/actions/runs/50697671410" | jq -e --arg sha "$ref328" '.conclusion=="success" and .head_sha==$sha'
gh api "repos/$repo/actions/artifacts/17395938913" | jq -e '.workflow_run.id==50697671410 and .expired==false and .name=="PlayForge-preview-328.apk" and .size_in_bytes==1123958027 and .digest=="sha256:0afe8501ec1f9115be89fbf0f1352906ed5bb71dfd356d87e4b5c5137eb6d0bd"'
old328="$RUNNER_TEMP/previous-328.apk"
if ! curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 1123958027 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17395938913/zip" -o "$old328" || ! echo "0afe8501ec1f9115be89fbf0f1352906ed5bb71dfd356d87e4b5c5137eb6d0bd  $old328" | sha256sum -c -; then
    rm -f "$old328"
    gh api "repos/$repo/actions/artifacts/17396660425" | jq -e '.workflow_run.id==50697671410 and .expired==false and .size_in_bytes==3400665915 and .digest=="sha256:40f2531ba6e8d3d61f9b74df09099efb3dad48594a0bd69090bc57b19386b9c5"'
    curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 3400665915 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17396660425/zip" -o "$RUNNER_TEMP/previous-328.zip"
    echo "40f2531ba6e8d3d61f9b74df09099efb3dad48594a0bd69090bc57b19386b9c5  $RUNNER_TEMP/previous-328.zip" | sha256sum -c -
    unzip -p "$RUNNER_TEMP/previous-328.zip" PlayForge-preview-328.apk > "$old328"
    rm "$RUNNER_TEMP/previous-328.zip"
fi
echo "0afe8501ec1f9115be89fbf0f1352906ed5bb71dfd356d87e4b5c5137eb6d0bd  $old328" | sha256sum -c -
"$APKSIGNER" verify --print-certs "$old328" > "$RUNNER_TEMP/328-certs.txt"
sed -nE 's/^(Signer #[0-9]+|V[0-9]+ Signer):? certificate SHA-256 digest: ([0-9a-fA-F]{64})$/\2/p' "$RUNNER_TEMP/328-certs.txt" | sort -u > "$RUNNER_TEMP/328-digests.txt"
diff -u "$RUNNER_TEMP/328-digests.txt" "$RUNNER_TEMP/new-digests.txt"
"$AAPT" dump badging "$old328" | grep -E "^package: name='com.playforge.playforge' versionCode='328'"
python3 - "$old328" <<'PY329'
import sys,zipfile,hashlib
def protected(z):
    return {n for n in z.namelist() if n.startswith(("assets/diagnostic/","assets/library","assets/licenses/","lib/arm64-v8a/libplayforge_","lib/arm64-v8a/libvirgl")) and not n.endswith("/")}
def digest(z,n):
    with z.open(n) as f: return hashlib.file_digest(f,"sha256").hexdigest()
with zipfile.ZipFile(sys.argv[1]) as old, zipfile.ZipFile("PlayForge-preview.apk") as new:
    assert ((protected(new)-{"assets/library338/trusted.bin"})-{"assets/library334/trusted.bin"})==protected(old)|{"assets/library330/trusted.bin"},(protected(old)-(protected(new)-{"assets/library338/trusted.bin"}),(protected(new)-{"assets/library338/trusted.bin"})-protected(old))
    for n in sorted(protected(old)):
        assert old.namelist().count(n)==new.namelist().count(n)==1,n
        assert old.getinfo(n).file_size==new.getinfo(n).file_size and digest(old,n)==digest(new,n),n
print("PF329_APK_PRESERVED_328_ENGINE_GRAPHICS_AND_SIGNING_OK")
PY329
rm "$old328"
mkdir -p "$dest/android329-source"
cp "$RUNNER_TEMP/pf329-integrated/"* "$dest/android329-source/"
cp "$RUNNER_TEMP/integrate-preview-329.sh" "$RUNNER_TEMP/patch329.py" "$dest/android329-source/"
printf '%s\n' '329: fullscreen bounded root sampling; optional 5 second instead of 10 second cadence; 64 command reserve; no repeat tap before fresh verified sample. Unchanged guest payload, engine, resolution and renderer. Not a measured FPS improvement, live video, continuous key control, GPU acceleration, audio or persistent saves. Device validation pending.' > "$dest/android329-source/SCOPE.txt"

# PF330: authenticate the exact successful device-tested 329 build and require unchanged protected inputs plus exact reviewed helper.
ref329=5a93c74945f02e77c48dd0538fbdf4a00717acb4
gh api "repos/$repo/actions/runs/50704898986" | jq -e --arg sha "$ref329" '.conclusion=="success" and .head_sha==$sha'
gh api "repos/$repo/actions/artifacts/17399177640" | jq -e '.workflow_run.id==50704898986 and .expired==false and .name=="PlayForge-preview-329.apk" and .size_in_bytes==1123962867 and .digest=="sha256:fbfa32f7896f4307dc2d00f93544586264974ddaa13089d12c8b5e3fce782478"'
old329="$RUNNER_TEMP/previous-329.apk"
if ! curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 1123962867 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17399177640/zip" -o "$old329" || ! echo "fbfa32f7896f4307dc2d00f93544586264974ddaa13089d12c8b5e3fce782478  $old329" | sha256sum -c -; then
    rm -f "$old329"
    gh api "repos/$repo/actions/artifacts/17398903184" | jq -e '.workflow_run.id==50704898986 and .expired==false and .size_in_bytes==3400691149 and .digest=="sha256:292e3cf0b10989eebdfe9839e77fda3ddd3573608760302f79d5bb2d354c5926"'
    curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 3400691149 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17398903184/zip" -o "$RUNNER_TEMP/previous-329.zip"
    echo "292e3cf0b10989eebdfe9839e77fda3ddd3573608760302f79d5bb2d354c5926  $RUNNER_TEMP/previous-329.zip" | sha256sum -c -
    unzip -p "$RUNNER_TEMP/previous-329.zip" PlayForge-preview-329.apk > "$old329"
    rm "$RUNNER_TEMP/previous-329.zip"
fi
echo "fbfa32f7896f4307dc2d00f93544586264974ddaa13089d12c8b5e3fce782478  $old329" | sha256sum -c -
"$APKSIGNER" verify --print-certs "$old329" > "$RUNNER_TEMP/329-certs.txt"
sed -nE 's/^(Signer #[0-9]+|V[0-9]+ Signer):? certificate SHA-256 digest: ([0-9a-fA-F]{64})$/\2/p' "$RUNNER_TEMP/329-certs.txt" | sort -u > "$RUNNER_TEMP/329-digests.txt"
diff -u "$RUNNER_TEMP/329-digests.txt" "$RUNNER_TEMP/new-digests.txt"
"$AAPT" dump badging "$old329" | grep -E "^package: name='com.playforge.playforge' versionCode='329'"
python3 - "$old329" <<'PY330'
import sys,zipfile,hashlib,os
from pathlib import Path
base=Path('android/app/src/main')
e=Path(os.environ['RUNNER_TEMP'],'pf330a-reviewed')
name='assets/library330/trusted.bin'
expected=(base/'assets/diagnostic/wine11-170-bootstrap.bin').read_bytes()+(e/'trusted.cpio.gz').read_bytes()
assert (base/name).read_bytes()==expected
assert hashlib.sha256((e/'trusted.cpio.gz').read_bytes()).hexdigest()=='beea7b8a661e2ffc9d17ec06202a7a9b0aa814104f91d94e3504fe0640d1b860'
assert hashlib.sha256((e/'trusted-supplement/pf326-live-probe').read_bytes()).hexdigest()=='0fb88c338ffe7c3413f7195f8e11972bddf2841ecd6c8f7ce6b0bcce7914c7c3'
def protected(z):
    return {n for n in z.namelist() if n.startswith(("assets/diagnostic/","assets/library","assets/licenses/","lib/arm64-v8a/libplayforge_","lib/arm64-v8a/libvirgl")) and not n.endswith("/")}
def digest(z,n):
    with z.open(n) as f: return hashlib.file_digest(f,"sha256").hexdigest()
with zipfile.ZipFile(sys.argv[1]) as old, zipfile.ZipFile("PlayForge-preview.apk") as new:
    assert ((protected(new)-{"assets/library338/trusted.bin"})-{"assets/library334/trusted.bin"})==protected(old)|{name},(protected(old)-(protected(new)-{"assets/library338/trusted.bin"}),(protected(new)-{"assets/library338/trusted.bin"})-protected(old))
    for n in sorted(protected(old)):
        assert old.namelist().count(n)==new.namelist().count(n)==1,n
        assert old.getinfo(n).file_size==new.getinfo(n).file_size and digest(old,n)==digest(new,n),n
    assert new.namelist().count(name)==1 and new.read(name)==expected
s=(base/"kotlin/com/playforge/playforge/FixedSession315.kt").read_text()
assert 'else "library330/trusted.bin"' in s and hashlib.sha256(expected).hexdigest() in s
print("PF330_APK_PRESERVED_329_ENGINE_GRAPHICS_AND_SIGNING_OK",hashlib.sha256(expected).hexdigest())
PY330
rm "$old329"
mkdir -p "$dest/android330-source"
cp "$RUNNER_TEMP/pf330-integrated/FixedSession315.kt" android/app/src/main/kotlin/com/playforge/playforge/{GameLibrary301,LibraryLive328}.kt android/app/src/test/java/com/playforge/playforge/LibraryLive328Test.kt lib/features/library/presentation/library_live_328.dart "$dest/android330-source/"
cp "$RUNNER_TEMP/integrate-preview-330.sh" "$RUNNER_TEMP/patch330.py" "$RUNNER_TEMP"/pf330a-{verify.py,live.c,drive.py,proof.sh,probe.gd} "$dest/android330-source/"
cp -a "$RUNNER_TEMP/pf330a-reviewed" "$dest/"
printf '%s\n' '330: 4096 bounded capture/tap attempts and exact new helper handshake; real host Godot click and pixel change beyond sequence 512, strict exhaustion. Device validation pending. No change to rendering speed, graphics backend, game resolution, session timeout or audio. Not 4096 successful clicks or measured FPS.' > "$dest/android330-source/SCOPE.txt"

# PF331: authenticate exact device-tested 330 and preserve all protected payloads.
ref330=83372fcab863c77b2e14d0bba8064c67aebbee2f
gh api "repos/$repo/actions/runs/50744890075" | jq -e --arg sha "$ref330" '.conclusion=="success" and .head_sha==$sha'
gh api "repos/$repo/actions/artifacts/17415523467" | jq -e '.workflow_run.id==50744890075 and .expired==false and .name=="PlayForge-preview-330.apk" and .size_in_bytes==1147060794 and .digest=="sha256:1070eb2fcbfaf6816a9b487eb05bf3eb8f12d94de108f7172423c42f5f705a0e"'
old330="$RUNNER_TEMP/previous-330.apk"
if ! curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 1147060794 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17415523467/zip" -o "$old330" || ! echo "1070eb2fcbfaf6816a9b487eb05bf3eb8f12d94de108f7172423c42f5f705a0e  $old330" | sha256sum -c -; then
    rm -f "$old330"
    gh api "repos/$repo/actions/artifacts/17415628123" | jq -e '.workflow_run.id==50744890075 and .expired==false and .size_in_bytes==3467894305 and .digest=="sha256:e932ba3af0aef444386c74d922665b31db5e925716cf1f611a90a7da25de239d"'
    curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 3467894305 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17415628123/zip" -o "$RUNNER_TEMP/previous-330.zip"
    echo "e932ba3af0aef444386c74d922665b31db5e925716cf1f611a90a7da25de239d  $RUNNER_TEMP/previous-330.zip" | sha256sum -c -
    unzip -p "$RUNNER_TEMP/previous-330.zip" PlayForge-preview-330.apk > "$old330"
    rm "$RUNNER_TEMP/previous-330.zip"
fi
echo "1070eb2fcbfaf6816a9b487eb05bf3eb8f12d94de108f7172423c42f5f705a0e  $old330" | sha256sum -c -
"$APKSIGNER" verify --print-certs "$old330" > "$RUNNER_TEMP/330-certs.txt"
sed -nE 's/^(Signer #[0-9]+|V[0-9]+ Signer):? certificate SHA-256 digest: ([0-9a-fA-F]{64})$/\2/p' "$RUNNER_TEMP/330-certs.txt" | sort -u > "$RUNNER_TEMP/330-digests.txt"
diff -u "$RUNNER_TEMP/330-digests.txt" "$RUNNER_TEMP/new-digests.txt"
"$AAPT" dump badging "$old330" | grep -E "^package: name='com.playforge.playforge' versionCode='330'"
python3 - "$old330" <<'PY331'
import sys, zipfile, hashlib
def protected(z):
    return {n for n in z.namelist() if n.startswith(("assets/diagnostic/","assets/library","assets/licenses/","lib/arm64-v8a/libplayforge_","lib/arm64-v8a/libvirgl")) and not n.endswith("/")}
def digest(z,n):
    with z.open(n) as f: return hashlib.file_digest(f,"sha256").hexdigest()
with zipfile.ZipFile(sys.argv[1]) as old, zipfile.ZipFile("PlayForge-preview.apk") as new:
    assert ((protected(new)-{"assets/library338/trusted.bin"})-{"assets/library334/trusted.bin"})==protected(old),(protected(old)-(protected(new)-{"assets/library338/trusted.bin"}),(protected(new)-{"assets/library338/trusted.bin"})-protected(old))
    for n in sorted(protected(old)):
        assert old.namelist().count(n)==new.namelist().count(n)==1,n
        assert old.getinfo(n).file_size==new.getinfo(n).file_size and digest(old,n)==digest(new,n),n
print("PF331_APK_PRESERVED_330_ENGINE_GRAPHICS_AND_SIGNING_OK")
PY331
rm "$old330"
mkdir -p "$RUNNER_TEMP/pf338-base/android/app/src/main/kotlin/com/playforge/playforge" "$RUNNER_TEMP/pf338-base/android/app/src/test/java/com/playforge/playforge"
cp "$RUNNER_TEMP/pf335-integrated/FixedSession315.kt" "$RUNNER_TEMP/pf338-base/android/app/src/main/kotlin/com/playforge/playforge/"
cp "$RUNNER_TEMP/pf335-integrated/FixedSessionEvidence315Test.kt" "$RUNNER_TEMP/pf338-base/android/app/src/test/java/com/playforge/playforge/"
(cd "$RUNNER_TEMP/pf338-base"; python3 "$RUNNER_TEMP/patch335.py" "$RUNNER_TEMP/pf334-integrated" --verify)
mkdir -p "$dest/android331-source"
cp "$RUNNER_TEMP/pf331-integrated/FixedSession315.kt" "$RUNNER_TEMP/pf331-integrated/FixedSessionEvidence315Test.kt" "$RUNNER_TEMP/integrate-preview-331.sh" "$RUNNER_TEMP/patch331.py" "$RUNNER_TEMP/pf331a-verify.py" "$dest/android331-source/"
cp -a "$RUNNER_TEMP/pf331a-reviewed" "$RUNNER_TEMP/pf331b-reviewed" "$dest/"
printf '%s\n' '331: imported library only requests tcg,thread=multi. Generic fixed diagnostics retain tcg,thread=single. Same 330 guest, XTEST, 4096 command bound, graphics, CPU, RAM, rendering threads, resolution and audio policy. ARM64-host controlled matrix and exact 330 guest serial regression passed. Android startup time, gameplay FPS and hardware acceleration remain unverified.' > "$dest/android331-source/SCOPE.txt"


# PF334: authenticate the immediate predecessor and preserve all protected inputs.
ref331=72e5b21b4331028f4adf4896a4cb3c1b9dcb9069
gh api "repos/$repo/actions/runs/50772964061" | jq -e --arg sha "$ref331" '.conclusion=="success" and .head_sha==$sha'
gh api "repos/$repo/actions/artifacts/17430700562" | jq -e '.workflow_run.id==50772964061 and .expired==false and .name=="PlayForge-preview-331.apk" and .size_in_bytes==1147060714 and .digest=="sha256:7659409f2ab6f1e3e5d6eb3e502ef507be81c8777b63d6bb2fe1ddd3cbf684fc"'
old331="$RUNNER_TEMP/previous-331.apk"
if ! curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 1147060714 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17430700562/zip" -o "$old331" || ! echo "7659409f2ab6f1e3e5d6eb3e502ef507be81c8777b63d6bb2fe1ddd3cbf684fc  $old331" | sha256sum -c -; then
    rm -f "$old331"
    gh api "repos/$repo/actions/artifacts/17430425843" | jq -e '.workflow_run.id==50772964061 and .expired==false and .size_in_bytes==3556024737 and .digest=="sha256:641f96c512147f3c16ee63f9ba8a7a4c25fff763627c566ccedcfda78710ff7d"'
    curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 3556024737 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17430425843/zip" -o "$RUNNER_TEMP/previous-331.zip"
    echo "641f96c512147f3c16ee63f9ba8a7a4c25fff763627c566ccedcfda78710ff7d  $RUNNER_TEMP/previous-331.zip" | sha256sum -c -
    unzip -p "$RUNNER_TEMP/previous-331.zip" PlayForge-preview-331.apk > "$old331"
    rm "$RUNNER_TEMP/previous-331.zip"
fi
echo "7659409f2ab6f1e3e5d6eb3e502ef507be81c8777b63d6bb2fe1ddd3cbf684fc  $old331" | sha256sum -c -
"$APKSIGNER" verify --print-certs "$old331" > "$RUNNER_TEMP/331-certs.txt"
sed -nE 's/^(Signer #[0-9]+|V[0-9]+ Signer):? certificate SHA-256 digest: ([0-9a-fA-F]{64})$/\2/p' "$RUNNER_TEMP/331-certs.txt" | sort -u > "$RUNNER_TEMP/331-digests.txt"
diff -u "$RUNNER_TEMP/331-digests.txt" "$RUNNER_TEMP/new-digests.txt"
"$AAPT" dump badging "$old331" | grep -E "^package: name='com.playforge.playforge' versionCode='331'"
python3 - "$old331" <<'PY334'
import hashlib, os, sys, zipfile
from pathlib import Path
base=Path("android/app/src/main")
name="assets/library334/trusted.bin"
archive=(Path(os.environ["RUNNER_TEMP"])/"pf334a-reviewed/trusted.cpio.gz").read_bytes()
assert hashlib.sha256(archive).hexdigest()=="5238111f54ca5afb3d15c34dec3809fd9404e70d6f90a180ca268ca6e89c8e36"
expected=(base/"assets/diagnostic/wine11-170-bootstrap.bin").read_bytes()+archive
def protected(z):
    return {n for n in z.namelist() if n.startswith(("assets/diagnostic/","assets/library","assets/licenses/","lib/arm64-v8a/libplayforge_","lib/arm64-v8a/libvirgl")) and not n.endswith("/")}
def digest(z,n):
    with z.open(n) as f: return hashlib.file_digest(f,"sha256").hexdigest()
with zipfile.ZipFile(sys.argv[1]) as old, zipfile.ZipFile("PlayForge-preview.apk") as new:
    assert (protected(new)-{"assets/library338/trusted.bin"})==protected(old)|{name},(protected(old)-(protected(new)-{"assets/library338/trusted.bin"}),(protected(new)-{"assets/library338/trusted.bin"})-protected(old))
    for n in sorted(protected(old)):
        assert old.namelist().count(n)==new.namelist().count(n)==1,n
        assert old.getinfo(n).file_size==new.getinfo(n).file_size and digest(old,n)==digest(new,n),n
    assert new.namelist().count(name)==1 and new.read(name)==expected==(base/name).read_bytes()
    assert new.read("assets/library330/trusted.bin")==old.read("assets/library330/trusted.bin")
print("PF334_SIGNED_APK_PRESERVES_331_AND_ADDS_ONLY_REVIEWED_OPTIONAL_GUEST")
PY334
rm "$old331"
mkdir "$dest/android334-source"
cp "$RUNNER_TEMP/pf334-integrated/"{FixedSession315,MainActivity,GameLibrary301}.kt "$RUNNER_TEMP/pf334-integrated/FixedSessionEvidence315Test.kt" "$RUNNER_TEMP/patch334.py" "$RUNNER_TEMP/integrate-preview-334.sh" "$dest/android334-source/"
cp -a "$RUNNER_TEMP/pf334a-reviewed" "$dest/"
printf '%s\n' '334: optional four llvmpipe workers selected at confirmation. Standard Run retains 2 workers and exact 331 boot. MTTCG, Nehalem, 8 vCPU, 3072 MiB, serial bound, resolution and dummy audio unchanged. ARM64 CI fixture and 4096-command regression verified; device performance, game FPS, audio and persistent saves remain unverified.' > "$dest/android334-source/SCOPE.txt"


# PF335: 334 succeeded and all protected APK inputs must remain byte-identical.
ref334=06466cfdc864faa8f8c1f199ef94be8991d26f71
gh api "repos/$repo/actions/runs/50817259770" | jq -e --arg sha "$ref334" '.conclusion=="success" and .head_sha==$sha'
gh api "repos/$repo/actions/artifacts/17446073307" | jq -e '.workflow_run.id==50817259770 and .expired==false and .name=="PlayForge-preview-334.apk" and .size_in_bytes==1170159173 and .digest=="sha256:ce1f8d908d0af38c3bee5e267ab07fe9f0ee31e6134963ea1d1f50c472a1750e"'
old334="$RUNNER_TEMP/previous-334.apk"
if ! curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 1170159173 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17446073307/zip" -o "$old334" || ! echo "ce1f8d908d0af38c3bee5e267ab07fe9f0ee31e6134963ea1d1f50c472a1750e  $old334" | sha256sum -c -; then
    rm -f "$old334"
    gh api "repos/$repo/actions/artifacts/17447266986" | jq -e '.workflow_run.id==50817259770 and .expired==false and .size_in_bytes==3623316717 and .digest=="sha256:a9b5f9a8e239e831434cca801d2a6c977ca53b9cfceb4ade5b40801b00084fc1"'
    curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 3623316717 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17447266986/zip" -o "$RUNNER_TEMP/previous-334.zip"
    echo "a9b5f9a8e239e831434cca801d2a6c977ca53b9cfceb4ade5b40801b00084fc1  $RUNNER_TEMP/previous-334.zip" | sha256sum -c -
    unzip -p "$RUNNER_TEMP/previous-334.zip" PlayForge-preview-334.apk > "$old334"
    rm "$RUNNER_TEMP/previous-334.zip"
fi
echo "ce1f8d908d0af38c3bee5e267ab07fe9f0ee31e6134963ea1d1f50c472a1750e  $old334" | sha256sum -c -
"$APKSIGNER" verify --print-certs "$old334" > "$RUNNER_TEMP/334-certs.txt"
sed -nE 's/^(Signer #[0-9]+|V[0-9]+ Signer):? certificate SHA-256 digest: ([0-9a-fA-F]{64})$/\2/p' "$RUNNER_TEMP/334-certs.txt" | sort -u > "$RUNNER_TEMP/334-digests.txt"
diff -u "$RUNNER_TEMP/334-digests.txt" "$RUNNER_TEMP/new-digests.txt"
"$AAPT" dump badging "$old334" | grep -E "^package: name='com.playforge.playforge' versionCode='334'"
python3 - "$old334" <<'PY335'
import hashlib, sys, zipfile
def protected(z):
    return {n for n in z.namelist() if n.startswith(("assets/diagnostic/","assets/library","assets/licenses/","lib/arm64-v8a/libplayforge_","lib/arm64-v8a/libvirgl")) and not n.endswith("/")}
def digest(z,n):
    with z.open(n) as f: return hashlib.file_digest(f,"sha256").hexdigest()
with zipfile.ZipFile(sys.argv[1]) as old, zipfile.ZipFile("PlayForge-preview.apk") as new:
    assert (protected(new)-{"assets/library338/trusted.bin"})==protected(old)
    for n in sorted(protected(old)):
        assert old.namelist().count(n)==new.namelist().count(n)==1,n
        assert old.getinfo(n).file_size==new.getinfo(n).file_size and digest(old,n)==digest(new,n),n
print("PF335_SIGNED_APK_PRESERVES_334_ALL_PROTECTED_INPUTS")
PY335
rm "$old334"
mkdir "$dest/android335-source"
cp "$RUNNER_TEMP/pf335-integrated/FixedSession315.kt" "$RUNNER_TEMP/pf335-integrated/FixedSessionEvidence315Test.kt" "$RUNNER_TEMP/patch335.py" "$RUNNER_TEMP/pf335-path-probe.txt" "$dest/android335-source/"
printf '%s\n' '335: library session workspace moved from cache to noBackupFilesDir; exact app-owned disk paths checked before launch, every second and after successful exit. Owner rejection remains intact. Prior root-disk same_inode=0 cause not yet established; host test demonstrates path replacement/unlink symptom only. No claim of device fix, GPU acceleration, game FPS or save persistence. Fixed diagnostics keep original cache policy; worker profiles and disk/source hashes unchanged. Normal cleanup after child stops; process death may leave private temporary files.' > "$dest/android335-source/SCOPE.txt"

gh api "repos/$repo/contents/.github/scripts/verify-preview-338-addon.sh?ref=$GITHUB_SHA" --jq .content | base64 -d > "$RUNNER_TEMP/verify-preview-338-addon.sh"
bash "$RUNNER_TEMP/verify-preview-338-addon.sh"

python3 - "$dest" <<'PY'
import sys,json,hashlib,pathlib,os
dest=pathlib.Path(sys.argv[1])
build_number=int(os.environ["PLAYFORGE_BUILD_NUMBER"])
apk=dest/f"PlayForge-preview-{build_number}.apk"
with apk.open("rb") as f:
    digest=hashlib.file_digest(f,"sha256").hexdigest()
data={"schema":1,"package":"com.playforge.playforge","versionCode":build_number,"bytes":apk.stat().st_size,"sha256":digest,"asset":apk.name}
(dest/"update.json").write_text(json.dumps(data,indent=2)+"\n")
PY
(
  cd "$dest"
  test -f "PlayForge-preview-${PLAYFORGE_BUILD_NUMBER}.apk"
  test -f wine11-174-gui-evidence/gui173-frame.png
  test -z "$(find . -type l -print -quit)"
  find . -type f ! -path './SHA256SUMS' -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum > SHA256SUMS
  test -s SHA256SUMS
  sha256sum --strict -c SHA256SUMS
  echo "PLAYFORGE_PREVIEW${PLAYFORGE_BUILD_NUMBER}_PACKAGE_HASHES_OK"
)
