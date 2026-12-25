"""PF396 genuine Wine prefix persistence, synthetic host-only; exact protected root."""
import gzip,hashlib,pathlib,subprocess,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf342-guest"))
from build import parse,pack

def sha(b):return hashlib.sha256(b).hexdigest()
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)

PROBE=r'''
  # PF396 real isolated Wine-prefix persistence on one fixed synthetic client volume.
  test "$entry" = DirectRead355.exe
  phase=@PHASE@
  test "$phase" = A || test "$phase" = B
  test -b /dev/sdd
  test "$(cat /sys/class/block/sdd/size)" = 4194304
  test "$(blkid -s LABEL -o value /dev/sdd)" = PF396PROFILE
  test "$(blkid -s UUID -o value /dev/sdd)" = 39600000-0000-4000-8000-000000000396
  test ! -e /pf396-profile
  mkdir -m 0700 /pf396-profile
  mount -t ext4 -o rw,nosuid,nodev,noexec /dev/sdd /pf396-profile
  awk '$1=="/dev/sdd" && $2=="/pf396-profile" && $3=="ext4" && $4 ~ /(^|,)rw(,|$)/ && $4 ~ /(^|,)nosuid(,|$)/ && $4 ~ /(^|,)nodev(,|$)/ && $4 ~ /(^|,)noexec(,|$)/ {n++} END {exit(n==1?0:1)}' /proc/mounts
  test "$(df -P /pf396-profile | awk 'NR==2{print $1}')" = /dev/sdd
  test "$(id -u pfprobe):$(id -g pfprobe)" = 1000:1000
  echo "PF396_WINE_PROFILE_MOUNT_CAPPED phase=$phase sectors=4194304"
  pf396_wine() {
    timeout -k 10 180 setpriv --reuid=1000 --regid=1000 --clear-groups env -i \
      HOME=/pf396-profile/client USER=pfprobe LOGNAME=pfprobe PATH=/github/home/wine-wow64/bin:/usr/bin:/bin \
      LC_ALL=C WINEPREFIX=/pf396-profile/client/prefix WINEDEBUG=-all WINEDLLOVERRIDES=mscoree,mshtml= \
      DISPLAY=:99 GALLIUM_DRIVER=virgl LIBGL_ALWAYS_SOFTWARE=0 "$@"
  }
  if test "$phase" = A; then
    test ! -e /pf396-profile/client
    chmod 0711 /pf396-profile
    mkdir -m 0700 /pf396-profile/client /pf396-profile/private
    chown 1000:1000 /pf396-profile/client
    printf '%s\n' PF396_ROOT_ONLY_SYNTHETIC_SENTINEL > /pf396-profile/private/sentinel
    chmod 0600 /pf396-profile/private/sentinel
    echo PF396_WINE_PROFILE_FRESH_PREFIX_BEGIN
    pf396_wine /github/home/wine-wow64/bin/wine wineboot.exe --init
    pf396_wine /github/home/wine-wow64/bin/wineserver -w
    echo PF396_WINE_PROFILE_FRESH_PREFIX_CREATED
    test -s /pf396-profile/client/prefix/system.reg
    pf396_wine /github/home/wine-wow64/bin/wine reg.exe add 'HKCU\Software\PlayForgeSynthetic' /v Marker /t REG_SZ /d PF396_SYNTHETIC_PERSISTENT_REGISTRY_V1 /f
    pf396_wine /github/home/wine-wow64/bin/wineserver -w
    echo PF396_WINE_PROFILE_REGISTRY_WRITE_A
  else
    test "$(stat -c '%u:%g:%a' /pf396-profile/client)" = 1000:1000:700
    test -s /pf396-profile/client/prefix/system.reg
    test -s /pf396-profile/client/prefix/user.reg
    echo PF396_WINE_PROFILE_EXISTING_PREFIX_B_NO_WINEBOOT
  fi
  test "$(stat -c '%u:%g' /pf396-profile/client/prefix)" = 1000:1000
  test ! -L /pf396-profile/client/prefix
  pf396_wine /github/home/wine-wow64/bin/wine cmd.exe /c echo PF396_WINE_PROFILE_WINDOWS_CMD_OK
  pf396_wine /github/home/wine-wow64/bin/wine reg.exe query 'HKCU\Software\PlayForgeSynthetic' /v Marker | tr -d '\r' | grep -F PF396_SYNTHETIC_PERSISTENT_REGISTRY_V1
  pf396_wine /github/home/wine-wow64/bin/wineserver -w
  echo "PF396_WINE_PROFILE_REGISTRY_READ_PHASE=$phase"
  test "$(cat /pf396-profile/private/sentinel)" = PF396_ROOT_ONLY_SYNTHETIC_SENTINEL
  test "$(stat -c '%u:%g:%a' /pf396-profile/private/sentinel)" = 0:0:600
  rc396=0
  setpriv --reuid=1000 --regid=1000 --clear-groups /bin/cat /pf396-profile/private/sentinel >/tmp/pf396-denied.out 2>/tmp/pf396-denied.err || rc396=$?
  test "$rc396" = 1
  test ! -s /tmp/pf396-denied.out
  grep -F 'Permission denied' /tmp/pf396-denied.err
  echo "PF396_WINE_PROFILE_ROOT_SENTINEL_DENIED phase=$phase"
  sync -f /pf396-profile
  umount /pf396-profile
  rmdir /pf396-profile
  echo "PF396_WINE_PROFILE_CLEAN_UNMOUNT phase=$phase"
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
        print("PF396_ONLY_SYNTHETIC_INIT_GUEST_DELTA",phase,sha(base),sha(target.read_bytes()))
if __name__=="__main__":main()
