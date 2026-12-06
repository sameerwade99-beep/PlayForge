#!/usr/bin/env bash
set -euo pipefail
# Fixed signed Ubuntu kernel, and only matching ATA/SCSI dependencies.
out=$(realpath "$1")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
version=6.8.0-155-generic
mkdir -p "$work/pkgs" "$work/root" "$work/init/bin" "$work/init/dev" "$work/init/modules"
cd "$work/pkgs"
apt-get download "linux-image-$version" "linux-modules-$version" busybox-static
review="$out/../fixed-linux-disk-source-review"
mkdir -p "$review"
for package in ./*.deb; do
  test "$(dpkg-deb -f "$package" Architecture)" = amd64
  name=$(dpkg-deb -f "$package" Package)
  dpkg-deb -f "$package" > "$review/$name.control"
  sha256sum "$package" >> "$review/package-sha256.txt"
  dpkg-deb -x "$package" "$work/root"
done
for package in ./*.deb; do
  name=$(dpkg-deb -f "$package" Package)
  doc="$work/root/usr/share/doc/$name/copyright"
  if [ -f "$doc" ]; then cp -L "$doc" "$review/$name.copyright"; fi
done
printf '%s\n' 'Internal build provenance only. Corresponding-source and redistribution review required before publishing any APK containing this initramfs.' > "$review/STATUS.txt"
kernel="$work/root/boot/vmlinuz-$version"
echo "83c9ad01c3198d234cdf451e416bb10f969c369b04855be1b5bcf9133b0c13cd  $kernel" | sha256sum -c -
config="$work/root/boot/config-$version"
boot="$work/init"
busybox=$(find "$work/root" -type f -name busybox -print -quit)
test -n "$busybox"
install -m 755 "$busybox" "$boot/bin/busybox"
sudo mknod -m 600 "$boot/dev/console" c 5 1
cat > "$boot/init" <<'SH'
#!/bin/busybox sh
set -eu
trap 'echo PLAYFORGE_LINUX_DISK_FAILED; /bin/busybox poweroff -f' EXIT
echo PLAYFORGE_LINUX_DISK_PID1_OK
/bin/busybox mount -t devtmpfs devtmpfs /dev
SH
if [ ! -e "$work/root/lib" ]; then ln -s usr/lib "$work/root/lib"; fi
depmod -b "$work/root" "$version"
for pair in 'ATA_PIIX ata_piix' 'BLK_DEV_SD sd_mod'; do
  read -r option module <<< "$pair"
  if grep -qx "CONFIG_$option=y" "$config"; then continue; fi
  grep -qx "CONFIG_$option=m" "$config"
  modprobe -d "$work/root" -S "$version" --show-depends "$module" > deps.txt
  while read -r action file rest; do
    if [ "$action" = builtin ]; then continue; fi
    test "$action" = insmod
    test -f "$file"
    name=$(basename "$file" | sed -E 's/\.(zst|xz|gz)$//')
    dest="$boot/modules/$name"
    if [ -e "$dest" ]; then continue; fi
    case "$file" in
      *.zst) zstd -q -dc "$file" > "$dest" ;;
      *.xz) xz -dc "$file" > "$dest" ;;
      *.gz) gzip -dc "$file" > "$dest" ;;
      *) cp "$file" "$dest" ;;
    esac
    printf '/bin/busybox insmod /modules/%s\n' "$name" >> "$boot/init"
  done < deps.txt
done
python3 - "$boot" <<'PY'
import pathlib,sys
p=pathlib.Path(sys.argv[1])
(p/"expected.bin").write_bytes(b"\x34\x12"*256)
(p/"replacement.bin").write_bytes(b"\xa5\x5a"*256)
PY
cat >> "$boot/init" <<'SH'
for i in $(/bin/busybox seq 1 30); do
  [ -b /dev/sda ] && break
  /bin/busybox sleep 1
done
test -b /dev/sda
test "$(/bin/busybox blockdev --getsize64 /dev/sda)" = 1048576
echo PLAYFORGE_LINUX_DISK_DEVICE_OK
/bin/busybox dd if=/dev/sda of=/before.bin bs=512 skip=1 count=1
/bin/busybox cmp /before.bin /expected.bin
echo PLAYFORGE_LINUX_DISK_READ_OK
/bin/busybox dd if=/replacement.bin of=/dev/sda bs=512 seek=1 count=1 conv=fsync
/bin/busybox dd if=/dev/sda of=/after.bin bs=512 skip=1 count=1
/bin/busybox cmp /after.bin /replacement.bin
echo PLAYFORGE_LINUX_DISK_WRITE_READBACK_OK
/bin/busybox sync
echo PLAYFORGE_LINUX_DISK_FIXED_TEST_OK
/bin/busybox poweroff -f
SH
chmod 755 "$boot/init"
(cd "$boot"; find . -print0 | sort -z | sudo cpio --null -o -H newc --owner=0:0 --quiet) | gzip -1 -n > "$out/qemu-linux-disk-initramfs.cpio.gz"
test "$(stat -c %s "$out/qemu-linux-disk-initramfs.cpio.gz")" -le 8388608
sha256sum "$out/qemu-linux-disk-initramfs.cpio.gz" | cut -d' ' -f1 > "$out/qemu-linux-disk-initramfs.sha256"
cp "$kernel" "$out/../fixed-linux-disk-host-bzImage"
