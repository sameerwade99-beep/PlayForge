#!/usr/bin/env bash
set -euo pipefail
fixture="$RUNNER_TEMP/wine-fixture"
work="$RUNNER_TEMP/pf307b"
mkdir -p "$work/snapshot/files" "$work/evidence"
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
p=research/wine-transfer307b
x86_64-w64-mingw32-gcc -O2 -Wall -Wextra -Werror -shared "$p/fixture-dll.c" -o "$work/snapshot/files/pf307.dll" \
  -Wl,--out-implib,"$work/libpf307.a"
x86_64-w64-mingw32-gcc -O2 -Wall -Wextra -Werror "$p/fixture-exe.c" "$work/libpf307.a" -o "$work/snapshot/files/Game Probe.exe" -luser32
printf %s PF307B_ASSET > "$work/snapshot/files/asset.dat"
file "$work/snapshot/files/Game Probe.exe" "$work/snapshot/files/pf307.dll" | tee "$work/evidence/pe-types.txt"
test "$(grep -c 'PE32+' "$work/evidence/pe-types.txt")" = 2
PYTHONPATH=research/game-transfer307 python3 "$p/pack.py" "$work"
python3 "$p/overlay.py" "$fixture" "$work"
sh -n "$work/overlay/init"
sh -n "$work/overlay/init-guest"
(cd "$work/overlay"; find . -print0 | sort -z | cpio --null -o -H newc --owner=0:0 --quiet) | gzip -1 -n > "$work/overlay.cpio.gz"
cat "$fixture/root-bootstrap.cpio.gz" "$work/overlay.cpio.gz" > "$work/boot.cpio.gz"
gzip -t "$work/boot.cpio.gz"
(cd "$work"; sha256sum root.ext4 game.raw tampered.raw boot.cpio.gz expected.sha256) > "$work/evidence/input.sha256"
qemu="$RUNNER_TEMP/pf307b-qemu-build/qemu-system-x86_64"
test -x "$qemu"
"$qemu" --version | tee "$work/evidence/qemu-version.txt"
grep -E '^QEMU emulator version 11\.1\.4([[:space:]]|$)' "$work/evidence/qemu-version.txt"
sha256sum "$qemu" > "$work/evidence/qemu-binary.sha256"
for disk in game tampered; do
  timeout -k 10 600 "$qemu" -no-user-config -L "$fixture/firmware" -bios "$fixture/firmware/bios-256k.bin" \
    -machine pc -accel tcg,thread=single -cpu max -smp 8 -m 3072 \
    -nodefaults -display none -monitor none -serial stdio -nic none -no-reboot -global apic.vapic=off \
    -kernel "$fixture/bzImage" -initrd "$work/boot.cpio.gz" \
    -drive "file=$work/root.ext4,format=raw,if=ide,index=0,snapshot=on" \
    -drive "file=$work/$disk.raw,format=raw,if=ide,index=1,snapshot=on" \
    -append "console=ttyS0 rdinit=/init panic=1" > "$work/evidence/$disk.log" 2>&1 || { tail -n 100 "$work/evidence/$disk.log"; exit 1; }
  tail -n 100 "$work/evidence/$disk.log"
done
(cd "$work"; sha256sum -c "$work/evidence/input.sha256")
(cd "$fixture"; sha256sum -c BUNDLE_SHA256SUMS)
cp "$work/overlay/init" "$work/overlay/init-guest" "$work/expected.sha256" "$work/evidence/"
python3 "$p/verify.py" "$work/evidence"
