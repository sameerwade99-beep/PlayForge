from pathlib import Path
import sys

fixture, work = map(Path, sys.argv[1:])
overlay = work/'overlay'
overlay.mkdir()
original = (work/'init-original').read_text()
def replace_once(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)
guest = replace_once(original, '640x480x24', '1280x720x24')
guest = replace_once(guest, 'echo PLAYFORGE_VM_WINE_FIXED_TESTS_OK', r'''
test "$(getconf _NPROCESSORS_ONLN)" = 8
awk '/^MemTotal:/ { if ($2 < 2700000 || $2 > 3145728) exit 1; found=1 } END { if (!found) exit 1 }' /proc/meminfo
echo PF307B_GUEST_PROFILE_OK
(
  cd /home/pfprobe/pf307b
  test ! -e result.txt
  run_wine /github/home/wine-wow64/bin/wine "/home/pfprobe/pf307b/Game Probe.exe"
  test "$(cat result.txt)" = PF307B_WINE_EXTERNAL_OK
  run_wine /github/home/wine-wow64/bin/wineserver -w
  sha256sum -c /pf307b-expected.sha256
)
echo PF307B_WINE_RESULT_FILE_OK
echo PLAYFORGE_VM_WINE_FIXED_TESTS_OK'''.strip())
(overlay/'init-guest').write_text(guest)
(overlay/'init-original').write_text(original)
(overlay/'expected.sha256').write_bytes((work/'expected.sha256').read_bytes())
raw = (fixture/'root-bootstrap-init').read_text()
# The source bootstrap remains unchanged; overlay replaces only this audited tail.
anchor = 'echo PLAYFORGE_VM_ROOT_DISK_MOUNT_OK\nexec /bin/busybox switch_root /newroot /init'
replacement = r'''
/bin/busybox cmp /init-original /newroot/init
for i in $(/bin/busybox seq 1 30); do
  [ -b /dev/sdb ] && break
  /bin/busybox sleep 1
done
test -b /dev/sdb
/bin/busybox blockdev --setro /dev/sdb
test "$(/bin/busybox blockdev --getro /dev/sdb)" = 1
echo PF307B_DATA_DISK_READ_ONLY_OK
test ! -e /newroot/home/pfprobe/pf307b
/bin/busybox mkdir -m 700 /newroot/home/pfprobe/pf307b
/bin/busybox tar -xf /dev/sdb -C /newroot/home/pfprobe/pf307b
(
  cd /newroot/home/pfprobe/pf307b
  test "$(/bin/busybox find . -type f | /bin/busybox wc -l)" -eq 3
)
if ! (cd /newroot/home/pfprobe/pf307b; /bin/busybox sha256sum -c /expected.sha256); then
  echo PF307B_TAMPER_REJECTED_BEFORE_WINE
  /bin/busybox sync
  /bin/busybox umount /newroot
  /bin/busybox poweroff -f
  exit 1
fi
echo PF307B_GUEST_PAYLOAD_HASHES_OK
/bin/busybox chown -R 1000:1000 /newroot/home/pfprobe/pf307b
/bin/busybox cp /expected.sha256 /newroot/pf307b-expected.sha256
/bin/busybox chmod 0644 /newroot/pf307b-expected.sha256
/bin/busybox cp /init-guest /newroot/init
/bin/busybox chmod 0755 /newroot/init
/bin/busybox cmp /init-guest /newroot/init
echo PLAYFORGE_VM_ROOT_DISK_MOUNT_OK
exec /bin/busybox switch_root /newroot /init'''.strip()
(overlay/'init').write_text(replace_once(raw, anchor, replacement))
(overlay/'init').chmod(0o755)
