#!/usr/bin/env bash
set -euo pipefail
fixture="$RUNNER_TEMP/wine-fixture"
work="$RUNNER_TEMP/pf312a"
mkdir -p "$work/evidence"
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

p=research/game-launch312a
qemu="$RUNNER_TEMP/pf307b-qemu-build/qemu-system-x86_64"
test -x "$qemu"
"$qemu" --version | tee "$work/evidence/qemu-version.txt"
grep -E '^QEMU emulator version 11\.1\.4([[:space:]]|$)' "$work/evidence/qemu-version.txt"
(cd "$work"; sha256sum root.ext4) > "$work/evidence/base.sha256"
run_test() {
  local dir="$1" data="$2" log="$3" cpu="$4" ram="$5" scratch_path="$6"
  timeout -k 10 1800 "$qemu" -no-user-config -L "$fixture/firmware" -bios "$fixture/firmware/bios-256k.bin" \
    -machine pc -accel tcg,thread=single -cpu max -smp "$cpu" -m "$ram" \
    -nodefaults -display none -monitor none -serial stdio -nic none -no-reboot -global apic.vapic=off \
    -kernel "$fixture/bzImage" -initrd "$dir/boot.cpio.gz" \
    -drive "file=$work/root.ext4,format=raw,if=ide,index=0,snapshot=on" \
    -drive "file=$dir/$data,format=raw,if=ide,index=1,discard=ignore,detect-zeroes=off" \
    -drive "file=$scratch_path,format=raw,if=ide,index=2,discard=ignore,detect-zeroes=off" \
    -append "console=ttyS0 rdinit=/init panic=1" > "$work/evidence/$log" 2>&1 || { tail -100 "$work/evidence/$log"; return 1; }
  tail -60 "$work/evidence/$log"
}
for cpu in 8; do
  dir="$work/profile$cpu"
  if [ "$cpu" = 4 ]; then
    ram=2048; res=960x540; width=960; height=540; scratch=536870912
    folder="Nested Space"; leaf="Probe One.exe"
  else
    ram=3072; res=1280x720; width=1280; height=720; scratch=3221225472
    folder='Nested $ Data'; leaf="Probe 'Two'.exe"
  fi
  entry="$folder/$leaf"
  mkdir -p "$dir/snapshot/files/$folder"
  cp "$work/init-original" "$dir/"
  truncate -s "$scratch" "$dir/scratch.raw"
  test "$(stat -c %s "$dir/scratch.raw")" = "$scratch"
  test "$(stat -c %b "$dir/scratch.raw")" = 0
  sed -e "s/!= 1280/!= $width/" -e "s/!= 720/!= $height/" research/wine-transfer307b/fixture-exe.c > "$dir/fixture.c"
  x86_64-w64-mingw32-gcc -O2 -Wall -Wextra -Werror -shared research/wine-transfer307b/fixture-dll.c -o "$dir/snapshot/files/$folder/pf307.dll" -Wl,--out-implib,"$dir/libpf307.a"
  x86_64-w64-mingw32-gcc -O2 -Wall -Wextra -Werror "$dir/fixture.c" "$dir/libpf307.a" -o "$dir/snapshot/files/$entry" -luser32
  printf %s PF307B_ASSET > "$dir/snapshot/files/$folder/asset.dat"
  # Large synthetic data, no game assets. Sparse source with non-zero sentinel at end.
  python3 - "$dir/snapshot/files/$folder/large.bin" <<'PY'
import sys
with open(sys.argv[1],"xb") as f:
    f.seek(2155872256-16)
    f.write(b"PF312A_LARGE_END")
PY
  test "$(stat -c %s "$dir/snapshot/files/$folder/large.bin")" = 2155872256
  PYTHONPATH=research/game-transfer307 python3 "$p/pack.py" "$dir" "$entry" "$cpu" "$ram" "$res"
  PYTHONPATH=research/game-transfer307 python3 "$p/overlay.py" "$fixture" "$dir" "$entry" "$cpu" "$ram" "$res" "$scratch"
  sh -n "$dir/overlay/init"
  sh -n "$dir/overlay/init-guest"
  (cd "$dir/overlay"; find . -print0 | sort -z | cpio --null -o -H newc --owner=0:0 --quiet) | gzip -1 -n > "$dir/overlay.cpio.gz"
  cat "$fixture/root-bootstrap.cpio.gz" "$dir/overlay.cpio.gz" > "$dir/boot.cpio.gz"
  gzip -t "$dir/boot.cpio.gz"
  (cd "$dir"; sha256sum game.raw expected.sha256 boot.cpio.gz) > "$work/evidence/profile$cpu.sha256"
  blank_hash=$(sha256sum "$dir/scratch.raw" | cut -d ' ' -f 1)
  run_test "$dir" game.raw "profile$cpu.log" "$cpu" "$ram" "$dir/scratch.raw"
  test "$(stat -c %s "$dir/scratch.raw")" = "$scratch"
  python3 - "$dir/scratch.raw" "$folder" "$dir/snapshot/files/$folder/large.bin" <<'PY'
import hashlib, pathlib, subprocess, sys
disk, folder, expected = sys.argv[1:]
with open(disk, "rb") as f:
    f.seek(1080)
    assert f.read(2) == bytes.fromhex("53ef"), "ext4 magic missing"
p = subprocess.run(["debugfs", "-R", 'cat "/' + folder + '/result.txt"', disk], check=True, capture_output=True)
assert p.stdout.strip() == b"PF307B_WINE_EXTERNAL_OK", (p.stdout, p.stderr)
with open(expected,"rb") as f:
    digest=hashlib.file_digest(f,"sha256").hexdigest()
with subprocess.Popen(["debugfs","-R",'cat "/'+folder+'/large.bin"',disk],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL) as proc:
    got=hashlib.file_digest(proc.stdout,"sha256").hexdigest()
    assert proc.wait()==0 and got==digest,(got,digest)
print("PF312A_LARGE_SCRATCH_READBACK_OK",digest)
PY
  echo "PF312A_LARGE_SCRATCH_READBACK_OK profile$cpu" | tee -a "$work/evidence/direct-scratch.txt"
  if [ "$cpu" = 8 ]; then
    test ! -e "$dir/negative-scratch.raw"
    truncate -s "$scratch" "$dir/negative-scratch.raw"
    test "$(sha256sum "$dir/negative-scratch.raw" | cut -d ' ' -f 1)" = "$blank_hash"
    # Flip one byte in the disposable data disk only, verify the same guest rejects it, then restore.
    (cd "$dir"; sha256sum -c "$work/evidence/profile$cpu.sha256")
    python3 - "$dir/game.raw" <<'PY'
import sys
with open(sys.argv[1],"r+b") as f:
    b=f.read(1); f.seek(0); f.write(bytes([b[0]^1]))
PY
    run_test "$dir" game.raw tampered.log "$cpu" "$ram" "$dir/negative-scratch.raw"
    python3 - "$dir/game.raw" <<'PY'
import sys
with open(sys.argv[1],"r+b") as f:
    b=f.read(1); f.seek(0); f.write(bytes([b[0]^1]))
PY
    test "$(stat -c %s "$dir/negative-scratch.raw")" = "$scratch"
    test "$(sha256sum "$dir/negative-scratch.raw" | cut -d ' ' -f 1)" = "$blank_hash"
    echo PF312A_REJECTED_DATA_SCRATCH_UNCHANGED | tee -a "$work/evidence/direct-scratch.txt"
  fi
  (cd "$dir"; sha256sum -c "$work/evidence/profile$cpu.sha256")
  mkdir -p "$work/evidence/profile$cpu"
  cp "$dir/overlay/"{init,init-guest,entry,cpu,ram,disk.sha256,disk.bytes,scratch.bytes,expected.sha256} "$work/evidence/profile$cpu/"
done
(cd "$work"; sha256sum -c "$work/evidence/base.sha256")
(cd "$fixture"; sha256sum -c BUNDLE_SHA256SUMS)
python3 "$p/verify.py" "$work/evidence"

echo PF312A_LARGE_DATA_DIRECT_HOST_OK | tee -a "$work/evidence/direct-scratch.txt"
