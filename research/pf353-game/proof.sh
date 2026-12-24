#!/usr/bin/env bash
set -euo pipefail
fixture="$RUNNER_TEMP/wine-fixture"
work="$RUNNER_TEMP/pf353-game"
mkdir -p "$work/evidence" "$work/classes"
historical="$GITHUB_WORKSPACE/pf337-history"
test "$(git -C "$historical" rev-parse HEAD)" = f198501c9d449f71811dcba4925d34f8536a65d9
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
python3 - "$jvm" "$historical" <<'PY'
from pathlib import Path
import sys
src=Path("android/app/src/main/kotlin/com/playforge/playforge/GameLibrary301.kt").read_text()
start=src.index("internal object GameStage306 {")
old=Path(sys.argv[2],"android/app/src/main/kotlin/com/playforge/playforge/GameLibrary301.kt").read_text()
assert src[start:]==old[old.index("internal object GameStage306 {"):], "production writer differs from reviewed historical writer"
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

cmp research/game-launch313b/SessionConfig313.java "$historical/research/game-launch313b/SessionConfig313.java"
javac -encoding UTF-8 -d "$work/classes" "$historical/research/game-launch313b/SessionConfig313.java" "$historical/research/game-launch313b/SessionConfig313Test.java"
java -cp "$work/classes" com.playforge.playforge.SessionConfig313Test | tee "$work/evidence/java-test.txt"
(cd "$historical"; python3 research/game-launch337b/prepare_proof.py "$fixture" "$work/old-proof.sh")
gzip -dc "$fixture/wine-root.ext4.gz" | dd of="$work/root.ext4" bs=4M conv=sparse status=none
test "$(stat -c %s "$work/root.ext4")" = 8589934592
echo "c61c431ac58d4a821e16e5a50e148a1c3c814fad501ddf24ebe5b19bfa6e7e64  $work/root.ext4" | sha256sum -c -
debugfs -R "dump /init $work/init-original" "$work/root.ext4"
cmp "$work/init-original" "$RUNNER_TEMP/pf353-game337/trusted-scripts/init-original"
python3 research/pf353-game/prepare_guest.py "$RUNNER_TEMP/pf353-game337" "$RUNNER_TEMP/pf353-wine352" "$work"
python3 research/pf353-game/prepare_single_display.py "$work" "$RUNNER_TEMP/pf353-preflight/x11-reference"
cmp "$work/trusted.cpio.gz" "$RUNNER_TEMP/pf353-preflight/overlay/trusted.cpio.gz"
(cd "$RUNNER_TEMP/pf353-firmware"; sha256sum -c SHA256SUMS)
cp "$RUNNER_TEMP/pf353-firmware/SHA256SUMS" "$work/evidence/firmware.sha256"
p="$historical/research/game-launch313a"
qemu="$RUNNER_TEMP/pf353-host/qemu-system-x86_64"
python3 research/pf353-game/derive_driver.py "$historical/research/game-launch330a/drive.py" "$work/drive-diagnostic.py"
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
    PLAYFORGE_PF348_TRACE=1 "$qemu" -no-user-config -L "$RUNNER_TEMP/pf353-firmware" -bios "$fixture/firmware/bios-256k.bin"
    -machine pc -accel tcg,thread=multi -cpu Nehalem,-vmx -smp "$cpu" -m "$ram"
    -nodefaults -device virtio-vga-gl -display sdl,gl=es -monitor none -serial stdio -nic none -no-reboot -global apic.vapic=off
    -kernel "$fixture/bzImage" -initrd "$dir/boot.cpio.gz"
    -drive "file=$work/root.ext4,format=raw,if=ide,index=0,snapshot=on"
    -drive "file=$dir/$data,format=raw,if=ide,index=1,discard=ignore,detect-zeroes=off"
    -drive "file=$scratch_path,format=raw,if=ide,index=2,discard=ignore,detect-zeroes=off"
    -append "console=ttyS0 rdinit=/init panic=1")
  printf '%q ' "${cmd[@]}" > "$work/evidence/$log.command.txt"
  printf '\n' >> "$work/evidence/$log.command.txt"
  local status=0
  if [ "$log" = d3d.log ]; then
    PYTHONPATH="$historical/research/game-launch330a" python3 "$work/drive-diagnostic.py" "$work/evidence/$log" "${cmd[@]}" || status=$?
  else
    timeout -k 10 900 "${cmd[@]}" > "$work/evidence/$log" 2>&1 || status=$?
  fi
  # The original raw serial is retained separately. Only remove transport CR for
  # exact marker comparison, preserving every other byte.
  if test -f "$work/evidence/$log"; then
    cp "$work/evidence/$log" "$work/evidence/$log.raw"
    tr -d '\r' < "$work/evidence/$log.raw" > "$work/evidence/$log"
    tail -60 "$work/evidence/$log"
  fi
  return "$status"
}
cpu=8; ram=3072; res=1280x720; scratch=3221225472
# Actual Win64 Direct3D11 interactive import, with separately staged content.
dir="$work/d3d"
place="$dir/snapshot/files"
mkdir -p "$place"
cp "$RUNNER_TEMP/pf353-preflight/Direct3D.exe" "$place/Direct3D.exe"
(cd "$RUNNER_TEMP/pf353-preflight"; sha256sum -c Direct3D.sha256)
cmp "$RUNNER_TEMP/pf353-preflight/Direct3D.exe" "$place/Direct3D.exe"
truncate -s 67108864 "$place/fixture.dat"
sha256sum "$place/Direct3D.exe" | tee "$work/evidence/d3d-exe.sha256"
cp "$work/init-original" "$dir/"
entry=Direct3D.exe
PYTHONPATH="$historical/research/game-transfer307" python3 "$p/pack.py" "$dir" "$entry" "$cpu" "$ram" "$res"
mv "$dir/game.raw" "$dir/reference.raw"
mv "$dir/expected.sha256" "$dir/reference.sha256"
"$writer" "$place" "$dir/reference.sha256" "$dir/game.raw" "$dir/expected.sha256" | tee "$work/evidence/d3d-writer.txt"
cmp "$dir/reference.sha256" "$dir/expected.sha256"
rm "$dir/reference.raw"
PYTHONPATH="$historical/research/game-transfer307" python3 "$p/overlay.py" "$fixture" "$dir" "$entry" "$cpu" "$ram" "$res" "$scratch"
java -cp "$work/classes" com.playforge.playforge.SessionConfig313 "$dir/config" "$dir/config.cpio.gz"
cat "$fixture/root-bootstrap.cpio.gz" "$work/trusted.cpio.gz" "$dir/config.cpio.gz" > "$dir/boot.cpio.gz"
gzip -t "$dir/boot.cpio.gz"
(cd "$dir"; sha256sum game.raw expected.sha256 boot.cpio.gz config.cpio.gz) > "$work/evidence/d3d.sha256"
truncate -s "$scratch" "$dir/scratch.raw"
live_rc=0
run_test "$dir" game.raw d3d.log "$cpu" "$ram" "$dir/scratch.raw" || live_rc=$?
# Recover the independent application phase evidence even on failed visual capture.
# Do not turn these untrusted fixture markers into success unless all live guards pass.
for name in pf353-wgl.txt pf353-green.txt pf353-red.txt pf353-click.txt; do
  debugfs -R "cat /$name" "$dir/scratch.raw" > "$work/evidence/$name" 2>/dev/null || :
  if test -s "$work/evidence/$name"; then cat "$work/evidence/$name"; else echo "PF353_FIXTURE_FILE_MISSING=$name"; fi
  test ! -e "$place/$name"
done
printf '%s\n' "$live_rc" > "$work/evidence/live-exit.txt"
(cd "$dir"; sha256sum -c "$work/evidence/d3d.sha256")
mkdir "$work/evidence/d3d"
cp -a "$dir/config/." "$work/evidence/d3d/"
cp "$dir/config.cpio.gz" "$work/evidence/d3d/"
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
grep -Fx PF309_TAMPER_REJECTED_BEFORE_EXTRACT "$work/evidence/tampered.log"
! grep -q 'PF315_GUEST_EXEC_BEGIN' "$work/evidence/tampered.log"
test "$(sha256sum "$dir/negative-scratch.raw" | cut -d ' ' -f1)" = "$blank"
echo PF353_TAMPERED_IMPORT_REJECTED_WITHOUT_EXECUTION | tee "$work/evidence/negative.txt"
(cd "$dir"; sha256sum -c "$work/evidence/d3d.sha256")


(cd "$work"; sha256sum -c "$work/evidence/base.sha256")
grep -Fx PF353_NATIVE_X11_REFERENCE_PASS "$work/evidence/d3d.log"
test "$live_rc" = 0
grep -Fx PF353_D3D11_GREEN_READBACK_16_16 "$work/evidence/pf353-green.txt"
grep -Fx PF353_D3D11_RED_READBACK_16_16 "$work/evidence/pf353-red.txt"
grep -Fx PF353_WIN32_LEFT_CLICK_RECEIVED "$work/evidence/pf353-click.txt"
grep -Fx PF315_GUEST_PROCESS_EXIT=0 "$work/evidence/d3d.log"
for marker in PF309_DATA_DISK_READ_ONLY_OK PF309_RAW_DISK_HASH_OK PF309_DISPOSABLE_GAME_STORAGE_OK PF309_GAME_FILES_VERIFIED PF309_GUEST_PROFILE_OK PF353_SOFTWARE_XVFB_STOPPED_AFTER_ORIGINAL_PREFLIGHT PF353_NATIVE_X11_REFERENCE_PASS PF353_GAME_ACCELERATED_READY PF315_GUEST_WINESERVER_DRAINED PF315_GUEST_SESSION_COMPLETE; do grep -Fx "$marker" "$work/evidence/d3d.log"; done
grep -Ei 'OpenGL renderer string: virgl' "$work/evidence/d3d.log"
grep -E '^PF315_GUEST_EXEC_BEGIN' "$work/evidence/d3d.log"
grep -Ei 'wined3d_adapter_init_gl_caps GL_RENDERER:.*virgl' "$work/evidence/d3d.log"
echo PF353_HOST_WINDOWS_D3D11_VIRGL_PRESENT_CLICK_4096_OK | tee "$work/evidence/result.txt"
