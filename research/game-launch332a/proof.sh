#!/usr/bin/env bash
set -euo pipefail
fixture="$RUNNER_TEMP/wine-fixture"
work="$RUNNER_TEMP/pf332a"
mkdir -p "$work/evidence" "$work/classes"
# Compile the exact pure Kotlin production disk writer, without Android mocks.
jvm="$RUNNER_TEMP/pf314-jvm"
mkdir -p "$jvm/src/main/kotlin"
cat > "$jvm/settings.gradle.kts" <<'EOF'
rootProject.name = "pf314-writer"
EOF
cat > "$jvm/build.gradle.kts" <<'EOF'
plugins {
    kotlin("jvm") version "2.4.20"
    application
}
repositories { mavenCentral() }
application { mainClass.set("com.playforge.playforge.Proof314Kt") }
EOF
python3 - "$jvm" <<'PY'
from pathlib import Path
import sys
src=Path("android/app/src/main/kotlin/com/playforge/playforge/GameLibrary301.kt").read_text()
start=src.index("internal object GameStage306 {")
assert src.count("internal object GameDisk307 {")==1
Path(sys.argv[1],"src/main/kotlin/Writer.kt").write_text("package com.playforge.playforge\nimport java.io.File\nimport java.io.InputStream\nimport java.security.MessageDigest\nimport java.util.Locale\n"+src[start:])
PY
cat > "$jvm/src/main/kotlin/Proof314.kt" <<'EOF'
package com.playforge.playforge
import java.io.File
fun main(args: Array<String>) {
    require(args.size == 4)
    val root=File(args[0]).canonicalFile
    val rows=File(args[1]).readLines().map { line ->
        require(line.length > 66 && line.substring(64,66) == "  ")
        val path=GameStage306.relative(line.substring(66))
        val file=File(root,path)
        require(file.isFile && file.canonicalFile == file.absoluteFile)
        GameDisk307.Entry(path,file.length(),line.substring(0,64))
    }
    val size=GameDisk307.diskBytes(rows)
    require(size > (64L shl 20) && size <= (2560L shl 20)) { "Outside reviewed engine data size" }
    val disk=File(args[2]).absoluteFile
    val sums=File(args[3]).absoluteFile
    val proof=GameDisk307.write(root,rows,disk,sums) {
        check(root.usableSpace >= 1073741824L)
    }
    check(proof.bytes == size)
    println("PF314A_PRODUCTION_WRITER_OK "+proof.bytes+" "+proof.sha256)
}
EOF
gradle --version
gradle -p "$jvm" installDist --no-daemon
writer="$jvm/build/install/pf314-writer/bin/pf314-writer"
test -x "$writer"

javac -encoding UTF-8 -d "$work/classes" research/game-launch313b/SessionConfig313.java research/game-launch313b/SessionConfig313Test.java
java -cp "$work/classes" com.playforge.playforge.SessionConfig313Test | tee "$work/evidence/java-test.txt"
(cd "$fixture"; sha256sum -c BUNDLE_SHA256SUMS)
test "$(stat -c %s "$fixture/wine-root.ext4.gz")" = 1453540373
echo "2e080b53d4af88a96215221e9a987735730ae9dbc558cb6df6432252bc36fa85  $fixture/wine-root.ext4.gz" | sha256sum -c -
echo "eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26  $fixture/root-bootstrap.cpio.gz" | sha256sum -c -
(cd "$fixture"; printf '%s\n' \
  '83c9ad01c3198d234cdf451e416bb10f969c369b04855be1b5bcf9133b0c13cd  bzImage' \
  'ae6f6aa973aaccc143f57aa960fb035fd9de4daee4ad0cd713322f8c259e7650  firmware/bios-256k.bin' \
  '1ecfb26c19da9dc00cdec0d0d738db69aeea4f1231c0c0ffc483ff69b3cda6ce  firmware/linuxboot.bin' \
  '9c49e255340c78fc12e54ed043462bca02fb7fca29b7cfab62ff88a5344b6950  firmware/linuxboot_dma.bin' | sha256sum -c -)
gzip -dc "$fixture/wine-root.ext4.gz" | dd of="$work/root.ext4" bs=4M conv=sparse status=none
test "$(stat -c %s "$work/root.ext4")" = 8589934592
echo "467c81100a15d1ecbb103d47f9b2b9e945a76108f9b9a653d160ad039098ab6b  $work/root.ext4" | sha256sum -c -
debugfs -R "dump /init $work/init-original" "$work/root.ext4"
test -s "$work/init-original"
review="$RUNNER_TEMP/pf325a-reviewed"
echo "fa55da3e763f3bb5249f8d2229335002f5c181b8085cf8e1636a4c557115336d  $review/trusted.cpio.gz" | sha256sum -c -
python3 research/game-launch325a/verify-bundle.py "$review"
candidate="$work/reviewed-trusted"
mkdir "$candidate"
for name in init init-original init-guest; do cp -a "$review/trusted-scripts/$name" "$candidate/$name"; done
for name in pf320-supplement.tar.gz pf320-egl-probe pf324-x11-probe; do cp -a "$review/trusted-supplement/$name" "$candidate/$name"; done
cp "$review/trusted.cpio.gz" "$work/trusted.cpio.gz"
cp "$review/pf324-probe.sha256" "$work/evidence/"
mkdir -p "$work/headers"
cp -a /usr/include/vulkan /usr/include/vk_video "$work/headers/"
glslangValidator -V --target-env vulkan1.0 research/game-launch321a/compute.comp -o "$work/compute.spv"
python3 - "$work" <<'PY'
from pathlib import Path
import sys,struct
p=Path(sys.argv[1]); b=(p/"compute.spv").read_bytes()
assert len(b)%4==0 and len(b)>20
words=struct.unpack("<"+"I"*(len(b)//4),b)
assert words[0]==0x07230203
(p/"headers/shader_spv.h").write_text("#include <stdint.h>\nstatic const uint32_t pf321_spv[] = {"+",".join(hex(x)+"u" for x in words)+"};\n")
PY
sha256sum "$work/compute.spv" | tee "$work/evidence/shader.sha256"
printf '%s\n' 'Nehalem,-vmx' > "$work/evidence/cpu-model.txt"

p=research/game-launch313a
qemu="$RUNNER_TEMP/pf307b-qemu-build/qemu-system-x86_64"
test -x "$qemu"
"$qemu" --version | tee "$work/evidence/qemu-version.txt"
grep -E '^QEMU emulator version 11\.1\.4([[:space:]]|$)' "$work/evidence/qemu-version.txt"
(cd "$work"; sha256sum root.ext4) > "$work/evidence/base.sha256"
run_test() {
  local dir="$1" data="$2" log="$3" cpu="$4" ram="$5" scratch_path="$6"
  local cmd=("$qemu" -no-user-config -L "$fixture/firmware" -bios "$fixture/firmware/bios-256k.bin" \
    -machine pc -accel "tcg,thread=${PF331_TCG:-single}" -cpu "${PF327_CPU:-Nehalem,-vmx}" -smp "$cpu" -m "$ram" \
    -nodefaults -display none -monitor none -serial stdio -nic none -no-reboot -global apic.vapic=off \
    -kernel "$fixture/bzImage" -initrd "$dir/boot.cpio.gz" \
    -drive "file=$work/root.ext4,format=raw,if=ide,index=0,snapshot=on" \
    -drive "file=$dir/$data,format=raw,if=ide,index=1,discard=ignore,detect-zeroes=off" \
    -drive "file=$scratch_path,format=raw,if=ide,index=2,discard=ignore,detect-zeroes=off" \
    -append "console=ttyS0 rdinit=/init panic=1")
  if [[ "$log" == perf-*.log ]]; then
    python3 research/game-launch331a/clock.py "$work/evidence/$log" "$work/evidence/${log%.log}.clock.json" timeout -k 10 3300 "${cmd[@]}" || { tail -40 "$work/evidence/$log"; return 1; }
  else
    timeout -k 10 3300 "${cmd[@]}" > "$work/evidence/$log" 2>&1 || { tail -100 "$work/evidence/$log"; return 1; }
  fi
  tail -60 "$work/evidence/$log"
}
cpu=8; ram=3072; res=1280x720; scratch=3221225472
for label in root nested; do
  dir="$work/$label"
  if [ "$label" = root ]; then
    folder=''; leaf='Probe Root.exe'; bytes=67108864; expected_exit=0
  else
    folder='Nested $ Data'; leaf="Probe 'Two'.exe"; bytes=134217728; expected_exit=23
  fi
  place="$dir/snapshot/files"; entry="$leaf"
  if [ -n "$folder" ]; then place="$place/$folder"; entry="$folder/$leaf"; fi
  mkdir -p "$place" "$dir/evidence"
  cp "$work/init-original" "$dir/"
  x86_64-w64-mingw32-gcc -O2 -Wall -Wextra -Werror -shared research/wine-transfer307b/fixture-dll.c -o "$place/pf307.dll" -Wl,--out-implib,"$dir/libpf307.a"
  x86_64-w64-mingw32-gcc -O2 -Wall -Wextra -Werror -DPF315_EXIT="$expected_exit" -I"$work/headers" research/game-launch321a/fixture.c "$dir/libpf307.a" -o "$place/$leaf" -luser32 -lgdi32 -lopengl32
  printf %s PF307B_ASSET > "$place/asset.dat"
  truncate -s "$bytes" "$place/large.bin"
  if [ "$label" = nested ]; then mkdir -p "$place/extra"; printf '%s\n' "second session only" > "$place/extra note.tmp"; printf '%s\n' "nested sibling" > "$place/extra/item.dat"; fi
  PYTHONPATH=research/game-transfer307 python3 "$p/pack.py" "$dir" "$entry" "$cpu" "$ram" "$res"
  mv "$dir/game.raw" "$dir/reference.raw"
  mv "$dir/expected.sha256" "$dir/reference.sha256"
  "$writer" "$dir/snapshot/files" "$dir/reference.sha256" "$dir/game.raw" "$dir/expected.sha256" | tee "$work/evidence/$label-writer.txt"
  cmp "$dir/reference.sha256" "$dir/expected.sha256"
  python3 - "$dir" <<'PY'
from pathlib import Path
import hashlib,sys,tarfile
d=Path(sys.argv[1])
expected={line[66:]:line[:64] for line in (d/"expected.sha256").read_text().splitlines()}
for name in ("reference.raw","game.raw"):
    with tarfile.open(d/name,"r:") as t:
        members=t.getmembers()
        assert len(members)==len(expected)
        assert all(m.isfile() for m in members)
        assert {m.name:hashlib.file_digest(t.extractfile(m),"sha256").hexdigest() for m in members}==expected
print("PF314A_INDEPENDENT_ARCHIVE_CONTENTS_OK")
PY
  rm "$dir/reference.raw"
  if [ "$label" = root ]; then
    python3 - "$dir" <<'PY'
from pathlib import Path
import sys
d=Path(sys.argv[1])
s=(d/"reference.sha256").read_text()
(d/"invalid.sha256").write_text(("0" if s[0]!="0" else "1")+s[1:])
PY
    if "$writer" "$dir/snapshot/files" "$dir/invalid.sha256" "$dir/rejected.raw" "$dir/rejected.sha256" > "$work/evidence/rejected-writer.txt" 2>&1; then
      echo "Altered staged checksum accepted"; exit 1
    fi
    grep -F 'Staged file digest changed' "$work/evidence/rejected-writer.txt"
    test ! -e "$dir/rejected.raw" && test ! -e "$dir/rejected.sha256"
    echo PF314A_ALTERED_STAGED_CHECKSUM_REJECTED | tee -a "$work/evidence/rejected-writer.txt"
  fi
  PYTHONPATH=research/game-transfer307 python3 "$p/overlay.py" "$fixture" "$dir" "$entry" "$cpu" "$ram" "$res" "$scratch"
  sh -n "$dir/overlay/init"
  sh -n "$dir/overlay/init-guest"
  for name in init init-original init-guest; do cmp "$RUNNER_TEMP/pf313a-reviewed/trusted-scripts/$name" "$dir/overlay/$name"; done
  python3 research/game-launch315a/adapt.py "$dir/overlay/init-guest"
  python3 research/game-launch318a/adapt.py "$dir/overlay/init-guest"
  python3 research/game-launch319a/adapt.py "$dir/overlay/init-guest"
  for name in init init-original init-guest; do cmp "$RUNNER_TEMP/pf319a-reviewed/trusted-scripts/$name" "$dir/overlay/$name"; done
  # Use the exact same signed Debian files and the newly reviewed launch script.
  for name in init init-original init-guest pf320-supplement.tar.gz pf320-egl-probe pf324-x11-probe; do cp "$candidate/$name" "$dir/overlay/$name"; done
  sh -n "$dir/overlay/init"
  sh -n "$dir/overlay/init-guest"
  java -cp "$work/classes" com.playforge.playforge.SessionConfig313 "$dir/config" "$dir/config.cpio.gz"
  mkdir "$dir/readback"
  (cd "$dir/readback"; gzip -dc "$dir/config.cpio.gz" | cpio --extract --quiet --no-absolute-filenames)
  diff -r "$dir/config" "$dir/readback"
  cat "$fixture/root-bootstrap.cpio.gz" "$work/trusted.cpio.gz" "$dir/config.cpio.gz" > "$dir/boot.cpio.gz"
  gzip -t "$dir/boot.cpio.gz"
  (cd "$dir"; sha256sum game.raw expected.sha256 boot.cpio.gz config.cpio.gz) > "$work/evidence/$label.sha256"
  truncate -s "$scratch" "$dir/scratch.raw"
  test "$(stat -c %b "$dir/scratch.raw")" = 0
  run_test "$dir" game.raw "$label.log" "$cpu" "$ram" "$dir/scratch.raw"
  python3 research/game-launch319a/verify.py "$work/evidence/$label.log" | tee "$work/evidence/$label-graphics.txt"
  python3 research/game-launch320a/verify.py "$work/evidence/$label.log" | tee "$work/evidence/$label-vulkan.txt"
  python3 research/game-launch321a/verify.py "$work/evidence/$label.log" | tee "$work/evidence/$label-shader.txt"
  result="/pf315-output.txt"; asset="/asset.dat"
  if [ -n "$folder" ]; then result="/$folder/pf315-output.txt"; asset="/$folder/asset.dat"; fi
  debugfs -R "cat \"$result\"" "$dir/scratch.raw" 2>/dev/null | grep -Fx PF315_SYNTHETIC_WRITE_OK
  debugfs -R "cat \"$asset\"" "$dir/scratch.raw" 2>/dev/null | grep -Fx PF315_MUTATED
  test "$(cat "$place/asset.dat")" = PF307B_ASSET
  test ! -e "$place/pf315-output.txt"
  echo "PF315_HOST_DISPOSABLE_WRITE_OK $label" | tee "$work/evidence/$label-readback.txt"
  (cd "$dir"; sha256sum -c "$work/evidence/$label.sha256")
  mkdir -p "$work/evidence/$label"
  cp -a "$dir/config/." "$work/evidence/$label/"
  cp "$dir/config.cpio.gz" "$work/evidence/$label/"
  rm "$dir/scratch.raw"
done
cmp "$work/root/overlay/init" "$work/nested/overlay/init"
! cmp -s "$work/root/config.cpio.gz" "$work/nested/config.cpio.gz"
echo PF313B_SHARED_TRUSTED_BOOT_JAVA_SESSION_CONFIG_OK
dir="$work/nested"
truncate -s "$scratch" "$dir/negative-scratch.raw"
blank_hash=$(sha256sum "$dir/negative-scratch.raw" | cut -d ' ' -f 1)
python3 - "$dir/game.raw" <<'PY'
import sys
with open(sys.argv[1],"r+b") as f:
    b=f.read(1); f.seek(0); f.write(bytes([b[0]^1]))
PY
run_test "$dir" game.raw tampered.log "$cpu" "$ram" "$dir/negative-scratch.raw"
test "$(sha256sum "$dir/negative-scratch.raw" | cut -d ' ' -f 1)" = "$blank_hash"
python3 - "$dir/game.raw" <<'PY'
import sys
with open(sys.argv[1],"r+b") as f:
    b=f.read(1); f.seek(0); f.write(bytes([b[0]^1]))
PY
(cd "$dir"; sha256sum -c "$work/evidence/nested.sha256")

# Actual public Godot engine (not the user's game and not distributed in the APK).
dir="$work/godot"
place="$dir/snapshot/files"
mkdir -p "$place"
zip="$RUNNER_TEMP/godot461-win64.zip"
test "$(stat -c %s "$zip")" = 79805408
echo "088da0457e2d1f7f8a45e6d4605a42b756ea33b9ccd75059bdbc01bb31c2b40d  $zip" | sha256sum -c -
python3 - "$zip" "$place/Godot.exe" <<'PY'
from pathlib import Path
import zipfile,sys
with zipfile.ZipFile(sys.argv[1]) as z:
    items=[i for i in z.infolist() if Path(i.filename).name=="Godot_v4.6.1-stable_win64.exe" and not i.is_dir()]
    assert len(items)==1, [i.filename for i in z.infolist()]
    assert 64*1024*1024 < items[0].file_size < 256*1024*1024
    data=z.read(items[0])
    assert data[:2]==b"MZ"
    for marker in (b"Godot Engine",b"--rendering-method",b"--rendering-driver"):
        assert marker in data,marker
    Path(sys.argv[2]).write_bytes(data)
PY
sha256sum "$place/Godot.exe" | tee "$work/evidence/godot-exe.sha256"
cp research/game-launch322a/{project.godot,probe.tscn} "$place/"
cp research/game-launch327a/probe.gd "$place/"
cp "$work/init-original" "$dir/"
entry=Godot.exe
PYTHONPATH=research/game-transfer307 python3 "$p/pack.py" "$dir" "$entry" "$cpu" "$ram" "$res"
mv "$dir/game.raw" "$dir/reference.raw"
mv "$dir/expected.sha256" "$dir/reference.sha256"
"$writer" "$place" "$dir/reference.sha256" "$dir/game.raw" "$dir/expected.sha256" | tee "$work/evidence/godot-writer.txt"
cmp "$dir/reference.sha256" "$dir/expected.sha256"
rm "$dir/reference.raw"
PYTHONPATH=research/game-transfer307 python3 "$p/overlay.py" "$fixture" "$dir" "$entry" "$cpu" "$ram" "$res" "$scratch"
java -cp "$work/classes" com.playforge.playforge.SessionConfig313 "$dir/config" "$dir/config.cpio.gz"
# Exactly the same input archive, Godot project and guest configuration for all cases.
(cd "$dir"; sha256sum game.raw expected.sha256 config.cpio.gz) > "$work/evidence/godot.sha256"
"$qemu" -cpu help > "$work/evidence/cpu-help.txt"
grep -F Nehalem "$work/evidence/cpu-help.txt"
grep -F Haswell-noTSX "$work/evidence/cpu-help.txt"
# Generate each variant once, changing only LP_NUM_THREADS and its report.
for threads in 2 4 8; do
  variant="$work/variant-t$threads"
  mkdir "$variant"
  cp -a "$candidate/." "$variant/"
  python3 research/game-launch332a/adapt.py "$variant/init-guest" "$threads"
  sh -n "$variant/init-guest"
  for name in init init-original pf320-supplement.tar.gz pf320-egl-probe pf324-x11-probe; do cmp "$candidate/$name" "$variant/$name"; done
  cp "$variant/init-guest" "$work/evidence/variant-t$threads-init-guest"
  (cd "$variant"; printf '%s\n' init init-original init-guest pf320-supplement.tar.gz pf320-egl-probe pf324-x11-probe | cpio -o -H newc --owner=0:0 --reproducible --quiet) | gzip -1 -n > "$variant/trusted.cpio.gz"
done
# Mirror the order to detect drift without changing vCPU, RAM, workload or renderer.
for case in nehalem-t2-a nehalem-t4-a nehalem-t8-a haswell-t2-a haswell-t2-b nehalem-t8-b nehalem-t4-b nehalem-t2-b; do
  case "$case" in nehalem-*) model=Nehalem,-vmx;; haswell-*) model=Haswell-noTSX,-vmx;; *) exit 1;; esac
  case "$case" in *-t2-*) threads=2;; *-t4-*) threads=4;; *-t8-*) threads=8;; *) exit 1;; esac
  tcg=multi
  variant="$work/variant-t$threads"
  cat "$fixture/root-bootstrap.cpio.gz" "$variant/trusted.cpio.gz" "$dir/config.cpio.gz" > "$dir/boot.cpio.gz"
  gzip -t "$dir/boot.cpio.gz"
  label="perf-$case"
  sha256sum "$variant/trusted.cpio.gz" "$dir/boot.cpio.gz" > "$work/evidence/$label-boot.sha256"
  printf 'model=%s threads=%s vcpu=%s ram_mib=%s accel=tcg,thread=%s resolution=640x360\n' "$model" "$threads" "$cpu" "$ram" "$tcg" > "$work/evidence/$label-policy.txt"
  truncate -s "$scratch" "$dir/scratch.raw"
  test "$(stat -c %b "$dir/scratch.raw")" = 0
  if PF327_CPU="$model" PF331_TCG="$tcg" run_test "$dir" game.raw "$label.log" "$cpu" "$ram" "$dir/scratch.raw"; then
    echo 0 > "$work/evidence/$label-qemu-exit.txt"
  else
    echo 1 > "$work/evidence/$label-qemu-exit.txt"
  fi
  debugfs -R "cat /pf327-benchmark.txt" "$dir/scratch.raw" 2>/dev/null > "$work/evidence/$label-benchmark.txt" || :
  debugfs -R "cat /pf322-result.txt" "$dir/scratch.raw" 2>/dev/null > "$work/evidence/$label-shader.txt" || :
  test ! -e "$place/pf327-benchmark.txt" && test ! -e "$place/pf322-result.txt"
  (cd "$dir"; sha256sum -c "$work/evidence/godot.sha256")
  rm "$dir/scratch.raw"
done
mkdir "$work/evidence/godot"
cp -a "$dir/config/." "$work/evidence/godot/"
cp "$dir/config.cpio.gz" "$work/evidence/godot/"

(cd "$work"; sha256sum -c "$work/evidence/base.sha256")
(cd "$fixture"; sha256sum -c BUNDLE_SHA256SUMS)
mkdir "$work/evidence/trusted-scripts" "$work/evidence/trusted-supplement"
for name in init init-original init-guest; do cp -a "$work/root/overlay/$name" "$work/evidence/trusted-scripts/"; done
for name in pf320-supplement.tar.gz pf320-egl-probe pf324-x11-probe; do cp -a "$work/root/overlay/$name" "$work/evidence/trusted-supplement/"; done
cp "$work/trusted.cpio.gz" "$work/evidence/"
cp "$review/packages.tsv" "$review/plan.tsv" "$review/supplement.sha256" "$work/evidence/"
cp -a "$review/package-copyright" "$work/evidence/"
python3 research/game-launch325a/verify-bundle.py "$work/evidence" | tee "$work/evidence/trusted-bundle.txt"
python3 research/game-launch315a/verify.py "$work/evidence" | tee "$work/evidence/result.txt"

python3 research/game-launch318a/verify.py "$work/evidence" | tee -a "$work/evidence/result.txt"

for label in root nested; do grep -Fx PF320A_HOST_EGL_VULKAN_SOFTWARE_OK "$work/evidence/$label-vulkan.txt"; done
echo PF320A_HOST_EGL_VULKAN_BOTH_SESSIONS_OK | tee -a "$work/evidence/result.txt"
for label in root nested; do grep -Fx PF321A_HOST_NEHALEM_VULKAN_SHADER_VERIFIED "$work/evidence/$label-shader.txt"; done
echo PF321A_HOST_NEHALEM_SHADER_BOTH_SESSIONS_OK | tee -a "$work/evidence/result.txt"

python3 research/game-launch332a/verify.py "$work/evidence" | tee -a "$work/evidence/result.txt"

