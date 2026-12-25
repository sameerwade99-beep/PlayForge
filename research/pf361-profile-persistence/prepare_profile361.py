"""PF361 exact research guest profile persistence, no production payload."""
import gzip,hashlib,pathlib,subprocess,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf342-guest"))
from build import parse,pack

def sha(b):return hashlib.sha256(b).hexdigest()
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)

PROBE=r'''
  # PF361 synthetic private profile; only fixed /dev/sdd is writable.
  test "$entry" = DirectRead355.exe
  pf361_phase=@PHASE@
  test "$pf361_phase" = A || test "$pf361_phase" = B
  test -b /dev/sdd
  test "$(cat /sys/class/block/sdd/size)" = 32768
  test "$(blkid -s LABEL -o value /dev/sdd)" = PF361PROFILE
  test "$(blkid -s UUID -o value /dev/sdd)" = 36100000-0000-4000-8000-000000000361
  test ! -e /pf361-profile
  mkdir -m 0700 /pf361-profile
  mount -t ext4 -o rw,nosuid,nodev,noexec /dev/sdd /pf361-profile
  awk '$1=="/dev/sdd" && $2=="/pf361-profile" && $3=="ext4" && $4 ~ /(^|,)rw(,|$)/ && $4 ~ /(^|,)nosuid(,|$)/ && $4 ~ /(^|,)nodev(,|$)/ && $4 ~ /(^|,)noexec(,|$)/ {n++} END {exit(n==1?0:1)}' /proc/mounts
  test "$(df -P /pf361-profile | awk 'NR==2{print $1}')" = /dev/sdd
  test "$(id -u pfprobe)" = 1000
  test "$(id -g pfprobe)" = 1000
  echo "PF361_PROFILE_MOUNT_CAPPED phase=$pf361_phase sectors=32768"
  pf361_user() {
    setpriv --reuid=1000 --regid=1000 --clear-groups env -i HOME=/pf361-profile/client PATH=/usr/bin:/bin LC_ALL=C /bin/sh -eu -c "$1"
  }
  if test "$pf361_phase" = A; then
    test ! -e /pf361-profile/client
    test ! -e /pf361-profile/private
    chmod 0711 /pf361-profile
    mkdir -m 0700 /pf361-profile/client /pf361-profile/private
    chown 1000:1000 /pf361-profile/client
    test "$(stat -c '%u:%g:%a' /pf361-profile/client)" = 1000:1000:700
    test "$(stat -c '%u:%g:%a' /pf361-profile/private)" = 0:0:700
    printf '%s\n' PF361_ROOT_ONLY_SYNTHETIC_SENTINEL > /pf361-profile/private/sentinel
    chmod 0600 /pf361-profile/private/sentinel
    pf361_user '
      test "$(id -u):$(id -g)" = 1000:1000
      umask 077
      test ! -e /pf361-profile/client/marker.txt
      tmp=$(mktemp /pf361-profile/client/.marker.pending.XXXXXX)
      printf "%s\n" PF361_SYNTHETIC_CLIENT_STATE_V1 > "$tmp"
      sync "$tmp"
      mv -T "$tmp" /pf361-profile/client/marker.txt
      test "$(stat -c "%u:%g:%a" /pf361-profile/client/marker.txt)" = 1000:1000:600
      sync -f /pf361-profile/client
      printf "%s\n" PF361_ABANDONED_TEMP_NOT_COMMITTED > /pf361-profile/client/.marker.abandoned
      sync -f /pf361-profile/client
    '
    echo PF361_UID1000_ATOMIC_MARKER_WRITTEN_A
    # Physical profile cap tested via real filesystem write, not simulated.
    pf361_caprc=0
    pf361_user 'dd if=/dev/zero of=/pf361-profile/client/too-large.bin bs=1048576 count=32 conv=fsync status=none' > /tmp/pf361-cap.log 2>&1 || pf361_caprc=$?
    test "$pf361_caprc" -ne 0
    grep -F 'No space left on device' /tmp/pf361-cap.log
    test -f /pf361-profile/client/too-large.bin
    pf361_partial=$(stat -c %s /pf361-profile/client/too-large.bin)
    test "$pf361_partial" -gt 0 && test "$pf361_partial" -lt 16777216
    pf361_user 'rm /pf361-profile/client/too-large.bin; sync -f /pf361-profile/client'
    test ! -e /pf361-profile/client/too-large.bin
    echo "PF361_PROFILE_CAP_ENOSPC_CLEANED rc=$pf361_caprc partial=$pf361_partial backing=16777216"
  else
    test "$(stat -c '%u:%g:%a' /pf361-profile)" = 0:0:711
    test "$(stat -c '%u:%g:%a' /pf361-profile/client)" = 1000:1000:700
    pf361_user '
      test "$(id -u):$(id -g)" = 1000:1000
      test "$(cat /pf361-profile/client/marker.txt)" = PF361_SYNTHETIC_CLIENT_STATE_V1
      test "$(stat -c "%u:%g:%a" /pf361-profile/client/marker.txt)" = 1000:1000:600
      test "$(cat /pf361-profile/client/.marker.abandoned)" = PF361_ABANDONED_TEMP_NOT_COMMITTED
      test ! -e /pf361-profile/client/too-large.bin
    '
    echo PF361_UID1000_MARKER_VERIFIED_AFTER_REBOOT_B
    echo PF361_ABANDONED_TEMP_NOT_PROMOTED_B
  fi
  # Root-only sentinel exists and is readable by root, but denied to UID1000.
  test "$(cat /pf361-profile/private/sentinel)" = PF361_ROOT_ONLY_SYNTHETIC_SENTINEL
  test "$(stat -c '%u:%g:%a' /pf361-profile/private/sentinel)" = 0:0:600
  pf361_rc=0
  pf361_user 'cat /pf361-profile/private/sentinel' > /tmp/pf361-denied.out 2>/tmp/pf361-denied.err || pf361_rc=$?
  test "$pf361_rc" -eq 1
  test ! -s /tmp/pf361-denied.out
  grep -F 'Permission denied' /tmp/pf361-denied.err
  echo "PF361_UID1000_ROOT_ONLY_SENTINEL_DENIED phase=$pf361_phase"
  test "$(cat /pf361-profile/client/marker.txt)" = PF361_SYNTHETIC_CLIENT_STATE_V1
  sync -f /pf361-profile
  umount /pf361-profile
  rmdir /pf361-profile
  test ! -e /pf361-profile
  echo "PF361_PROFILE_CLEAN_UNMOUNT phase=$pf361_phase"
'''
def main():
    src,prefix,out=map(pathlib.Path,sys.argv[1:])
    base=src.read_bytes();boot=prefix.read_bytes()
    assert len(base)==36994324 and sha(base)=="d7ee2d6d4b60407c6e1b81d52ade6c4070ba4946941ccd024e0456c18509f586"
    assert sha(boot)=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
    assert base.startswith(boot)
    entries=parse(gzip.decompress(base[len(boot):]))
    assert sum(n=="init-guest" for n,h,b in entries)==1
    old=next(b for n,h,b in entries if n=="init-guest").decode()
    anchor='  echo PF355_DIRECT_ENTRY_READY\n  cd "$(dirname "$executable")"'
    out.mkdir()
    for phase in "AB":
        script=once(old,anchor,'  echo PF355_DIRECT_ENTRY_READY\n'+PROBE.replace("@PHASE@",phase)+'  cd "$(dirname "$executable")"')
        subprocess.run(["sh","-n"],input=script,text=True,check=True)
        new_entries=[(n,h,script.encode() if n=="init-guest" else b) for n,h,b in entries]
        suffix=gzip.compress(pack(new_entries),compresslevel=6,mtime=0)
        decoded=parse(gzip.decompress(suffix))
        assert [(n,h,b) for n,h,b in decoded if n!="init-guest"]==[(n,h,b) for n,h,b in entries if n!="init-guest"]
        assert next(b for n,h,b in decoded if n=="init-guest")==script.encode()
        target=out/f"synthetic-profile-{phase}.bin";target.write_bytes(boot+suffix)
        print("PF361_ONLY_SYNTHETIC_INIT_GUEST_DELTA",phase,sha(base),sha(target.read_bytes()))
if __name__=="__main__":main()
