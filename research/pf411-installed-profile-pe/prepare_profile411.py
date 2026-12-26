"""Single hosted proof for an installed PE under the exact PF396 noexec profile.
The protected guest, kernel and source-backed transport remain unchanged."""
import gzip,hashlib,pathlib,subprocess,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf396-wine-profile"))
from prepare_profile396 import PROBE,parse,pack,sha,once
EXTRA=r'''
  # Fixed source file is copied only to disposable user-owned synthetic profile.
  profile_exe=/pf396-profile/client/prefix/drive_c/PlayForgeSynthetic/ProfileExec411.exe
  profile_proof=/pf396-profile/client/prefix/drive_c/PlayForgeSynthetic/proof.txt
  test ! -e "$(dirname "$profile_exe")"
  install -d -o 1000 -g 1000 -m 0700 "$(dirname "$profile_exe")"
  test "$(sha256sum "$(dirname "$executable")/data/ProfileExec411.exe" | awk '{print $1}')" = @SHA@
  install -o 1000 -g 1000 -m 0700 "$(dirname "$executable")/data/ProfileExec411.exe" "$profile_exe"
  test "$(sha256sum "$profile_exe" | awk '{print $1}')" = @SHA@
  test "$(stat -c '%u:%g:%a' "$profile_exe")" = 1000:1000:700
  echo PF411_PROFILE_INSTALLED_EXE_EXACT_SOURCE_SHA_OK
  # Preserve mount noexec exactly. A Wine PE may be denied here; observe, never remount.
  set +e
  (
    ulimit -f 1024
    timeout -k 10 60 setpriv --reuid=1000 --regid=1000 --clear-groups env -i \
      HOME=/pf396-profile/client USER=pfprobe LOGNAME=pfprobe PATH=/github/home/wine-wow64/bin:/usr/bin:/bin \
      LC_ALL=C WINEPREFIX=/pf396-profile/client/prefix WINEDEBUG=err+all WINEDLLOVERRIDES=mscoree,mshtml= \
      DISPLAY=:99 GALLIUM_DRIVER=virgl LIBGL_ALWAYS_SOFTWARE=0 \
      /github/home/wine-wow64/bin/wine 'C:\PlayForgeSynthetic\ProfileExec411.exe'
  ) > /tmp/pf411-exec.log 2>&1
  rc411=$?
  set -e
  echo "PF411_PROFILE_INSTALLED_PE_EXIT=$rc411"
  tail -n 20 /tmp/pf411-exec.log
  if test "$rc411" = 0; then
    test "$(grep -c '^PF411_PROFILE_INSTALLED_PE_EXEC_OK' /tmp/pf411-exec.log)" = 1
    test "$(cat "$profile_proof")" = PF411_SYNTHETIC_PROFILE_PE_WRITE_OK
    test "$(stat -c '%u:%g' "$profile_proof")" = 1000:1000
    echo PF411_PROFILE_INSTALLED_PE_ACTUAL_PASS
  else
    test "$rc411" != 124
    test "$rc411" != 137
    test ! -e "$profile_proof"
    echo PF411_PROFILE_INSTALLED_PE_ACTUAL_DENIED_OR_FAILED
  fi
  pf396_wine /github/home/wine-wow64/bin/wineserver -w
  test "$(sha256sum "$profile_exe" | awk '{print $1}')" = @SHA@
  awk '$1=="/dev/sdd" && $2=="/pf396-profile" && $3=="ext4" && $4 ~ /(^|,)rw(,|$)/ && $4 ~ /(^|,)nosuid(,|$)/ && $4 ~ /(^|,)nodev(,|$)/ && $4 ~ /(^|,)noexec(,|$)/ {n++} END {exit(n==1?0:1)}' /proc/mounts
  echo PF411_NOEXEC_PROFILE_MOUNT_AND_INSTALLED_EXE_UNCHANGED
'''
def main():
    src,boot,fixture,out=map(pathlib.Path,sys.argv[1:])
    base=src.read_bytes();b=boot.read_bytes();f=fixture.read_bytes()
    assert len(base)==36994324 and sha(base)=="d7ee2d6d4b60407c6e1b81d52ade6c4070ba4946941ccd024e0456c18509f586"
    assert sha(b)=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26" and base.startswith(b)
    assert f[:2]==b"MZ" and len(f)<=512*1024
    entries=parse(gzip.decompress(base[len(b):]))
    old=next(raw for n,h,raw in entries if n=="init-guest").decode()
    assert sum(n=="init-guest" for n,h,raw in entries)==1
    probe=once(PROBE.replace("@PHASE@","A"),"  sync -f /pf396-profile",EXTRA.replace("@SHA@",sha(f))+"  sync -f /pf396-profile")
    anchor='  echo PF355_DIRECT_ENTRY_READY\n  cd "$(dirname "$executable")"'
    script=once(old,anchor,'  echo PF355_DIRECT_ENTRY_READY\n'+probe+'  cd "$(dirname "$executable")"')
    subprocess.run(["sh","-n"],input=script,text=True,check=True)
    after=[(n,h,script.encode() if n=="init-guest" else raw) for n,h,raw in entries]
    suffix=gzip.compress(pack(after),compresslevel=6,mtime=0);dec=parse(gzip.decompress(suffix))
    assert [(n,h,x) for n,h,x in entries if n!="init-guest"]==[(n,h,x) for n,h,x in dec if n!="init-guest"]
    out.mkdir();(out/"synthetic-profile-A.bin").write_bytes(b+suffix)
    print("PF411_ONLY_INIT_GUEST_AND_FIXED_SYNTHETIC_FIXTURE",sha(f),sha(b+suffix))
if __name__=="__main__":main()
