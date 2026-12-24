#!/usr/bin/env bash
set -euo pipefail
fixture="$RUNNER_TEMP/wine-fixture"
work="$RUNNER_TEMP/pf353-game"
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
python3 research/game-launch337b/prepare_proof.py "$fixture" "$work/old-proof.sh"
gzip -dc "$fixture/wine-root.ext4.gz" | dd of="$work/root.ext4" bs=4M conv=sparse status=none
test "$(stat -c %s "$work/root.ext4")" = 8589934592
echo "c61c431ac58d4a821e16e5a50e148a1c3c814fad501ddf24ebe5b19bfa6e7e64  $work/root.ext4" | sha256sum -c -
debugfs -R "dump /init $work/init-original" "$work/root.ext4"
cmp "$work/init-original" "$RUNNER_TEMP/pf353-game337/trusted-scripts/init-original"
python3 research/pf353-game/prepare_guest.py "$RUNNER_TEMP/pf353-game337" "$RUNNER_TEMP/pf353-wine352" "$work"
p=research/game-launch313a
qemu="$RUNNER_TEMP/pf353-host/qemu-system-x86_64"
test -x "$qemu"
export LD_LIBRARY_PATH="$RUNNER_TEMP/pf353-host"
"$qemu" --version | tee "$work/evidence/qemu-version.txt"
grep -F "11.1.4" "$work/evidence/qemu-version.txt"
(cd "$work"; sha256sum root.ext4) > "$work/evidence/base.sha256"
run_test() {
  local dir="$1" data="$2" log="$3" cpu="$4" ram="$5" scratch_path="$6"
  local cmd=(xvfb-run -a -s '-screen 0 1280x720x24 +extension GLX' env
    LD_LIBRARY_PATH="$RUNNER_TEMP/pf353-host" LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe SDL_VIDEODRIVER=x11
    PLAYFORGE_FIXED_SYNC_IO=1 PLAYFORGE_LARGE_DISK_PATH="$work/root.ext4" PLAYFORGE_DATA_DISK_PATH="$dir/$data"
    PLAYFORGE_DATA_DISK_BYTES="$(stat -c %s "$dir/$data")" PLAYFORGE_SCRATCH_DISK_PATH="$scratch_path"
    PLAYFORGE_PF348_TRACE=1 "$qemu" -no-user-config -L "$fixture/firmware" -bios "$fixture/firmware/bios-256k.bin"
    -machine pc -accel tcg,thread=multi -cpu Nehalem,-vmx -smp "$cpu" -m "$ram"
    -nodefaults -device virtio-vga-gl -display sdl,gl=es -monitor none -serial stdio -nic none -no-reboot -global apic.vapic=off
    -kernel "$fixture/bzImage" -initrd "$dir/boot.cpio.gz"
    -drive "file=$work/root.ext4,format=raw,if=ide,index=0,snapshot=on"
    -drive "file=$dir/$data,format=raw,if=ide,index=1,discard=ignore,detect-zeroes=off"
    -drive "file=$scratch_path,format=raw,if=ide,index=2,discard=ignore,detect-zeroes=off"
    -append "console=ttyS0 rdinit=/init panic=1")
  printf '%q ' "${cmd[@]}" > "$work/evidence/$log.command.txt"
  printf '\n' >> "$work/evidence/$log.command.txt"
  if [ "$log" = godot.log ]; then
    python3 research/game-launch330a/drive.py "$work/evidence/$log" "${cmd[@]}" || { tail -100 "$work/evidence/$log"; return 1; }
  else
    timeout -k 10 900 "${cmd[@]}" > "$work/evidence/$log" 2>&1 || { tail -100 "$work/evidence/$log"; return 1; }
  fi
  tail -60 "$work/evidence/$log"
}
cpu=4; ram=3072; res=1280x720; scratch=3221225472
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
cp research/game-launch330a/probe.gd "$place/"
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
cat "$fixture/root-bootstrap.cpio.gz" "$work/trusted.cpio.gz" "$dir/config.cpio.gz" > "$dir/boot.cpio.gz"
gzip -t "$dir/boot.cpio.gz"
(cd "$dir"; sha256sum game.raw expected.sha256 boot.cpio.gz config.cpio.gz) > "$work/evidence/godot.sha256"
truncate -s "$scratch" "$dir/scratch.raw"
run_test "$dir" game.raw godot.log "$cpu" "$ram" "$dir/scratch.raw"
debugfs -R "cat /pf322-result.txt" "$dir/scratch.raw" 2>/dev/null | tee "$work/evidence/godot-readback.txt"
grep -Fx PF322_GODOT_4_6_1_GL_SHADER_PIXELS_OK=16/16 "$work/evidence/godot-readback.txt"
test ! -e "$place/pf322-result.txt"
debugfs -R "cat /pf326-click.txt" "$dir/scratch.raw" 2>/dev/null | tee "$work/evidence/godot-click-readback.txt"
grep -Fx PF326_GODOT_LEFT_CLICK_RECEIVED "$work/evidence/godot-click-readback.txt"
test ! -e "$place/pf326-click.txt"
(cd "$dir"; sha256sum -c "$work/evidence/godot.sha256")
mkdir "$work/evidence/godot"
cp -a "$dir/config/." "$work/evidence/godot/"
cp "$dir/config.cpio.gz" "$work/evidence/godot/"

# Negative: isolate and corrupt the game archive; guest must not execute or touch scratch.
cp --reflink=auto "$dir/game.raw" "$dir/tampered.raw"
python3 - "$dir/tampered.raw" <<'PY'
import sys
with open(sys.argv[1],"r+b") as f:
    first=f.read(1); f.seek(0); f.write(bytes([first[0]^1]))
PY
truncate -s "$scratch" "$dir/negative-scratch.raw"
blank=$(sha256sum "$dir/negative-scratch.raw" | cut -d ' ' -f1)
run_test "$dir" tampered.raw tampered.log "$cpu" "$ram" "$dir/negative-scratch.raw"
! grep -q 'PF315_GUEST_EXEC_BEGIN' "$work/evidence/tampered.log"
test "$(sha256sum "$dir/negative-scratch.raw" | cut -d ' ' -f1)" = "$blank"
echo PF353_TAMPERED_IMPORT_REJECTED_WITHOUT_EXECUTION | tee "$work/evidence/negative.txt"
(cd "$dir"; sha256sum -c "$work/evidence/godot.sha256")


(cd "$work"; sha256sum -c "$work/evidence/base.sha256")
grep -Fx PF353_GAME_ACCELERATED_READY "$work/evidence/godot.log"
grep -Ei 'OpenGL renderer string: virgl' "$work/evidence/godot.log"
grep -E '^PF315_GUEST_EXEC_BEGIN' "$work/evidence/godot.log"
grep -E 'OpenGL API.*(virgl|VirtIO)' "$work/evidence/godot.log" || grep -Ei 'GL_RENDERER.*virgl' "$work/evidence/godot.log"
echo PF353_HOST_WINDOWS_GODOT_VIRGL_SHADER_CLICK_4096_OK | tee "$work/evidence/result.txt"
