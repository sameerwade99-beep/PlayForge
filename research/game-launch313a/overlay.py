#!/usr/bin/env python3
"""Generate trusted boot scripts and non-executable config for a bounded test only."""
import hashlib
import re
import sys
from pathlib import Path
from transfer307 import valid

fixture, work = map(Path, sys.argv[1:3])
entry,cpu,ram,resolution,scratch=sys.argv[3:]
assert (cpu,scratch) in (('4','536870912'),('8','3221225472'))
assert (cpu,ram,resolution) in (("4","2048","960x540"),("8","3072","1280x720"))
valid(entry)
assert entry.lower().endswith(".exe")
files=(work/"expected.sha256").read_text().splitlines()
assert 1 <= len(files) <= 10000 and sum(line[66:]==entry for line in files)==1
assert len({valid(line[66:]).casefold() for line in files}) == len(files)
assert all(re.fullmatch(r'[0-9a-f]{64}  .+',line) for line in files)
overlay=work/"overlay"
overlay.mkdir()
def replace_once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)
original=(work/"init-original").read_text()
guest=replace_once(original,'640x480x24',resolution+'x24')
# Trusted script contains no path interpolation. The selected path is read as data.
guest=replace_once(guest,'echo PLAYFORGE_VM_WINE_FIXED_TESTS_OK',r'''
test "$(getconf _NPROCESSORS_ONLN)" = "$(cat /pf309-cpu)"
ram=$(cat /pf309-ram)
awk -v ram="$ram" '/^MemTotal:/ { if ($2 < ram*1024-450000 || $2 > ram*1024) exit 1; found=1 } END { if (!found) exit 1 }' /proc/meminfo
echo PF309_GUEST_PROFILE_OK
(
  cd /home/pfprobe/pf309
  sha256sum -c /pf309-expected.sha256
  entry=$(cat /pf309-entry)
  executable="/home/pfprobe/pf309/$entry"
  test -f "$executable"
  cd "$(dirname "$executable")"
  test ! -e result.txt
  run_wine /github/home/wine-wow64/bin/wine "$executable"
  test "$(cat result.txt)" = PF307B_WINE_EXTERNAL_OK
  run_wine /github/home/wine-wow64/bin/wineserver -w
  cd /home/pfprobe/pf309
  sha256sum -c /pf309-expected.sha256
)
echo PF309_SELECTED_EXE_AND_SIBLINGS_OK
echo PLAYFORGE_VM_WINE_FIXED_TESTS_OK'''.strip())
(overlay/'init-guest').write_text(guest)
(overlay/'init-original').write_text(original)
(overlay/'expected.sha256').write_bytes((work/'expected.sha256').read_bytes())
(overlay/'entry').write_text(entry+'\n')
(overlay/'cpu').write_text(cpu+'\n')
(overlay/'ram').write_text(ram+'\n')
disk=work/'game.raw'
with disk.open('rb') as f:
    disk_hash=hashlib.file_digest(f,'sha256').hexdigest()
(overlay/'disk.sha256').write_text(disk_hash+'  /dev/sdb\n')
(overlay/'disk.bytes').write_text(str(disk.stat().st_size)+'\n')
(overlay/'scratch.bytes').write_text(scratch+'\n')
raw=(fixture/'root-bootstrap-init').read_text()
anchor='echo PLAYFORGE_VM_ROOT_DISK_MOUNT_OK\nexec /bin/busybox switch_root /newroot /init'
replacement=r'''
/bin/busybox cmp /init-original /newroot/init
for i in $(/bin/busybox seq 1 30); do
  [ -b /dev/sdb ] && [ -b /dev/sdc ] && break
  /bin/busybox sleep 1
done
test -b /dev/sdb
test -b /dev/sdc
/bin/busybox blockdev --setro /dev/sdb
test "$(/bin/busybox blockdev --getro /dev/sdb)" = 1
echo PF309_DATA_DISK_READ_ONLY_OK
test "$(/bin/busybox blockdev --getsize64 /dev/sdb)" = "$(/bin/busybox cat /disk.bytes)"
if ! /bin/busybox sha256sum -c /disk.sha256; then
  echo PF309_TAMPER_REJECTED_BEFORE_EXTRACT
  /bin/busybox sync
  /bin/busybox umount /newroot
  /bin/busybox poweroff -f
  exit 1
fi
echo PF309_RAW_DISK_HASH_OK
test ! -e /newroot/home/pfprobe/pf309
/bin/busybox mkdir -m 700 /newroot/home/pfprobe/pf309
test "$(/bin/busybox blockdev --getsize64 /dev/sdc)" = "$(/bin/busybox cat /scratch.bytes)"
test "$(/bin/busybox blockdev --getro /dev/sdc)" = 0
test "$(/bin/busybox stat -c '%t:%T' /dev/sdc)" != "$(/bin/busybox stat -c '%t:%T' /dev/sdb)"
test "$(/bin/busybox stat -c '%t:%T' /dev/sdc)" != "$(/bin/busybox stat -c '%t:%T' /dev/sda)"
# Never format a supplied filesystem: only an empty, separately allocated scratch device.
# Check the first and last sector blocks and refuse a non-empty or unexpected device.
blocks=$(( $(/bin/busybox cat /scratch.bytes) / 4096 ))
/bin/busybox dd if=/dev/zero of=/scratch-zero bs=4096 count=1
/bin/busybox dd if=/dev/sdc of=/scratch-first bs=4096 count=1
/bin/busybox dd if=/dev/sdc of=/scratch-last bs=4096 skip=$((blocks-1)) count=1
/bin/busybox cmp /scratch-zero /scratch-first
/bin/busybox cmp /scratch-zero /scratch-last
test -x /newroot/usr/sbin/mke2fs
/bin/busybox mount -o bind /dev /newroot/dev
/bin/busybox chroot /newroot /usr/sbin/mke2fs -q -F -t ext4 /dev/sdc
/bin/busybox umount /newroot/dev
echo PF309B_SCRATCH_FORMATTED_IN_GUEST
/bin/busybox mount -t ext4 -o nodev,nosuid /dev/sdc /newroot/home/pfprobe/pf309
echo PF309_DISPOSABLE_GAME_STORAGE_OK
/bin/busybox tar -xf /dev/sdb -C /newroot/home/pfprobe/pf309
(
  cd /newroot/home/pfprobe/pf309
  test "$(/bin/busybox find . -type f | /bin/busybox wc -l)" -eq "$(/bin/busybox wc -l < /expected.sha256)"
  /bin/busybox sha256sum -c /expected.sha256
)
echo PF309_GAME_FILES_VERIFIED
/bin/busybox chown -R 1000:1000 /newroot/home/pfprobe/pf309
/bin/busybox cp /expected.sha256 /newroot/pf309-expected.sha256
/bin/busybox cp /entry /newroot/pf309-entry
/bin/busybox cp /cpu /newroot/pf309-cpu
/bin/busybox cp /ram /newroot/pf309-ram
/bin/busybox chmod 0644 /newroot/pf309-expected.sha256 /newroot/pf309-entry /newroot/pf309-cpu /newroot/pf309-ram
/bin/busybox cp /init-guest /newroot/init
/bin/busybox chmod 0755 /newroot/init
/bin/busybox cmp /init-guest /newroot/init
echo PLAYFORGE_VM_ROOT_DISK_MOUNT_OK
exec /bin/busybox switch_root /newroot /init'''.strip()
(overlay/'init').write_text(replace_once(raw,anchor,replacement))
(overlay/'init').chmod(0o755)
# Separate immutable trusted scripts from the session configuration archive.
config=work/'config'
config.mkdir()
for name in ('expected.sha256','entry','cpu','ram','disk.sha256','disk.bytes','scratch.bytes'):
    (overlay/name).rename(config/name)
assert {p.name for p in overlay.iterdir()} == {'init','init-original','init-guest'}

