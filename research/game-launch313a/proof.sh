#!/usr/bin/env bash
set -euo pipefail
fixture="$RUNNER_TEMP/wine-fixture"
work="$RUNNER_TEMP/pf313a"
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

p=research/game-launch313a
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
cpu=8; ram=3072; res=1280x720; scratch=3221225472
for label in root nested; do
  dir="$work/$label"
  if [ "$label" = root ]; then
    folder=''; leaf='Probe Root.exe'; bytes=67108864
  else
    folder='Nested $ Data'; leaf="Probe 'Two'.exe"; bytes=134217728
  fi
  place="$dir/snapshot/files"; entry="$leaf"
  if [ -n "$folder" ]; then place="$place/$folder"; entry="$folder/$leaf"; fi
  mkdir -p "$place" "$dir/evidence"
  cp "$work/init-original" "$dir/"
  x86_64-w64-mingw32-gcc -O2 -Wall -Wextra -Werror -shared research/wine-transfer307b/fixture-dll.c -o "$place/pf307.dll" -Wl,--out-implib,"$dir/libpf307.a"
  x86_64-w64-mingw32-gcc -O2 -Wall -Wextra -Werror research/wine-transfer307b/fixture-exe.c "$dir/libpf307.a" -o "$place/$leaf" -luser32
  printf %s PF307B_ASSET > "$place/asset.dat"
  truncate -s "$bytes" "$place/large.bin"
  if [ "$label" = nested ]; then mkdir -p "$place/extra"; printf '%s\n' "second session only" > "$place/extra note.tmp"; printf '%s\n' "nested sibling" > "$place/extra/item.dat"; fi
  PYTHONPATH=research/game-transfer307 python3 "$p/pack.py" "$dir" "$entry" "$cpu" "$ram" "$res"
  PYTHONPATH=research/game-transfer307 python3 "$p/overlay.py" "$fixture" "$dir" "$entry" "$cpu" "$ram" "$res" "$scratch"
  sh -n "$dir/overlay/init"
  sh -n "$dir/overlay/init-guest"
  # Exact scripts are pinned and common across sessions. Session-specific files are data only.
  (cd "$dir/overlay"; find . -print0 | sort -z | cpio --null -o -H newc --owner=0:0 --reproducible --quiet) | gzip -1 -n > "$dir/trusted.cpio.gz"
  # Source mtimes vary across sessions, so compare the actual trusted script contents.
  if [ "$label" = root ]; then
    cp "$dir/trusted.cpio.gz" "$work/trusted.cpio.gz"
  else
    for name in init init-original init-guest; do cmp "$work/root/overlay/$name" "$dir/overlay/$name"; done
  fi
  (cd "$dir/config"; find . -print0 | sort -z | cpio --null -o -H newc --owner=0:0 --quiet) | gzip -1 -n > "$dir/config.cpio.gz"
  cat "$fixture/root-bootstrap.cpio.gz" "$work/trusted.cpio.gz" "$dir/config.cpio.gz" > "$dir/boot.cpio.gz"
  gzip -t "$dir/boot.cpio.gz"
  (cd "$dir"; sha256sum game.raw expected.sha256 boot.cpio.gz config.cpio.gz) > "$work/evidence/$label.sha256"
  truncate -s "$scratch" "$dir/scratch.raw"
  test "$(stat -c %b "$dir/scratch.raw")" = 0
  run_test "$dir" game.raw "$label.log" "$cpu" "$ram" "$dir/scratch.raw"
  result="/result.txt"; if [ -n "$folder" ]; then result="/$folder/result.txt"; fi
  debugfs -R "cat \"$result\"" "$dir/scratch.raw" 2>/dev/null | grep -Fx PF307B_WINE_EXTERNAL_OK
  (cd "$dir"; sha256sum -c "$work/evidence/$label.sha256")
  mkdir -p "$work/evidence/$label"
  cp -a "$dir/config/." "$work/evidence/$label/"
  cp "$dir/config.cpio.gz" "$work/evidence/$label/"
  rm "$dir/scratch.raw"
done
cmp "$work/root/overlay/init" "$work/nested/overlay/init"
! cmp -s "$work/root/config.cpio.gz" "$work/nested/config.cpio.gz"
echo PF313A_SHARED_TRUSTED_BOOT_DISTINCT_SESSION_CONFIG_OK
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
(cd "$work"; sha256sum -c "$work/evidence/base.sha256")
(cd "$fixture"; sha256sum -c BUNDLE_SHA256SUMS)
cp -a "$work/root/overlay" "$work/evidence/trusted-scripts"
cp "$work/trusted.cpio.gz" "$work/evidence/"
python3 "$p/verify.py" "$work/evidence" | tee "$work/evidence/result.txt"
