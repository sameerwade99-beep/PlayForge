#!/usr/bin/env bash
set -euo pipefail
root="$RUNNER_TEMP/pf307"
mkdir -p "$root/kernel" "$root/boot" "$root/evidence"
bash scripts/build-fixed-linux-disk-probe.sh "$root/kernel"
cat > "$root/fixture.c" <<'C'
/* Synthetic Windows PE, never executed in this transport proof. */
int main(void) { return 73; }
C
x86_64-w64-mingw32-gcc -Os "$root/fixture.c" -o "$root/fixture.exe"
file "$root/fixture.exe" | tee "$root/evidence/fixture-type.txt"
grep -q 'PE32+' "$root/evidence/fixture-type.txt"
python3 research/game-transfer307/test_transfer307.py fixture "$root/input" "$root/fixture.exe"
(cd "$root/input"; sha256sum game.raw tampered.raw expected.sha256) > "$root/evidence/input.sha256"
# Reuse exact pinned Ubuntu kernel and ATA/SCSI modules; replace only fixed probe's PID1 tail.
(cd "$root/boot"; gzip -dc "$root/kernel/qemu-linux-disk-initramfs.cpio.gz" | sudo cpio --quiet -id)
sudo chown -R "$(id -u):$(id -g)" "$root/boot"
python3 - "$root/boot/init" <<'PY'
from pathlib import Path
import sys
p = Path(sys.argv[1])
s = p.read_text()
marker = 'for i in $(/bin/busybox seq 1 30); do'
assert s.count(marker) == 1
s = s[:s.index(marker)]
s = s.replace('PLAYFORGE_LINUX_DISK_FAILED', 'PF307_GUEST_FAILED').replace('PLAYFORGE_LINUX_DISK_PID1_OK', 'PF307_GUEST_BOOT_OK')
p.write_text(s)
PY
cat >> "$root/boot/init" <<'GUEST'
for i in $(/bin/busybox seq 1 30); do
  [ -b /dev/sda ] && break
  /bin/busybox sleep 1
done
test -b /dev/sda
/bin/busybox blockdev --setro /dev/sda
test "$(/bin/busybox blockdev --getro /dev/sda)" = 1
echo PF307_GUEST_BLOCK_READ_ONLY_OK
/bin/busybox mkdir /payload
/bin/busybox tar -xf /dev/sda -C /payload
cd /payload
test "$(/bin/busybox find . -type f | /bin/busybox wc -l)" -eq 3
echo PF307_GUEST_FILE_COUNT_OK
if /bin/busybox sha256sum -c /expected.sha256; then
  echo PF307_GUEST_PAYLOAD_HASHES_OK
else
  echo PF307_GUEST_TAMPER_REJECTED
fi
echo PF307_GUEST_NO_EXECUTION
trap - EXIT
/bin/busybox poweroff -f
GUEST
cp "$root/input/expected.sha256" "$root/boot/expected.sha256"
chmod 755 "$root/boot/init"
(cd "$root/boot"; find . -print0 | sort -z | sudo cpio --null -o -H newc --owner=0:0 --quiet) | gzip -1 -n > "$root/guest.cpio.gz"
mkdir -p "$root/firmware"
curl -fL --retry 3 https://download.qemu.org/qemu-10.2.0.tar.xz -o "$root/qemu.tar.xz"
echo "9e30ad1b8b9f7b4463001582d1ab297f39cfccea5d08540c0ca6d6672785883a  $root/qemu.tar.xz" | sha256sum -c -
tar -xJf "$root/qemu.tar.xz" --strip-components=2 -C "$root/firmware" qemu-10.2.0/pc-bios/bios-256k.bin qemu-10.2.0/pc-bios/linuxboot.bin qemu-10.2.0/pc-bios/linuxboot_dma.bin
(cd "$root/firmware"; printf '%s\n' \
  'ae6f6aa973aaccc143f57aa960fb035fd9de4daee4ad0cd713322f8c259e7650  bios-256k.bin' \
  '1ecfb26c19da9dc00cdec0d0d738db69aeea4f1231c0c0ffc483ff69b3cda6ce  linuxboot.bin' \
  '9c49e255340c78fc12e54ed043462bca02fb7fca29b7cfab62ff88a5344b6950  linuxboot_dma.bin' | sha256sum -c -)
for disk in game tampered; do
  timeout -k 5 180 qemu-system-x86_64 -no-user-config -L "$root/firmware" -bios "$root/firmware/bios-256k.bin" \
    -machine pc,accel=tcg -cpu qemu64 -smp 1 -m 512 -nodefaults -display none -monitor none -serial stdio -nic none -no-reboot \
    -global apic.vapic=off -kernel "$root/fixed-linux-disk-host-bzImage" -initrd "$root/guest.cpio.gz" \
    -append "console=ttyS0 rdinit=/init panic=1" -drive "file=$root/input/$disk.raw,format=raw,if=ide,snapshot=on" \
    > "$root/evidence/$disk.log" 2>&1 || { cat "$root/evidence/$disk.log"; exit 1; }
  cat "$root/evidence/$disk.log"
done
(cd "$root/input"; sha256sum -c "$root/evidence/input.sha256")
python3 - "$root/evidence" <<'PY'
from pathlib import Path
import sys
root = Path(sys.argv[1])
for disk, result in [('game','PF307_GUEST_PAYLOAD_HASHES_OK'), ('tampered','PF307_GUEST_TAMPER_REJECTED')]:
    log = (root/(disk+'.log')).read_text(errors='replace')
    assert [line for line in log.splitlines() if line.startswith('PF307_')] == [
        'PF307_GUEST_BOOT_OK', 'PF307_GUEST_BLOCK_READ_ONLY_OK', 'PF307_GUEST_FILE_COUNT_OK',
        result, 'PF307_GUEST_NO_EXECUTION'], disk
    assert 'reboot: Power down' in log and 'Kernel panic' not in log
print('PF307_GUEST_TRANSPORT_CI_OK')
PY
cp "$root/boot/init" "$root/evidence/guest-init.sh"
cp "$root/input/expected.sha256" "$root/evidence/"
