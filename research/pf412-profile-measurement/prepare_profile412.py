"""PF412 repeat only failed installed PE measurement with isolated bounded drain.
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
  # PF412: No inherited file-size cap. Separate FIFO readers bound only log retention.
  # The exact noexec mount, source fixture, Wine and user remain unchanged.
  test "$(ulimit -f)" = unlimited
  echo PF412_ORIGINAL_FILE_SIZE_LIMIT_UNLIMITED
  ulimit -c 0
  logdir=$(mktemp -d /tmp/pf412-log.XXXXXX)
  chmod 0700 "$logdir"
  mkfifo -m 0600 "$logdir/server.fifo" "$logdir/client.fifo"
  pf412_drain() {
    timeout -k 5 260 sh -c 'set -e; head -c 65536 > "$1"; wc -c > "$2"' sh "$2" "$3" < "$1"
  }
  pf412_wine() {
    timeout -k 10 160 setpriv --reuid=1000 --regid=1000 --clear-groups env -i \
      HOME=/pf396-profile/client USER=pfprobe LOGNAME=pfprobe PATH=/github/home/wine-wow64/bin:/usr/bin:/bin \
      LC_ALL=C WINEPREFIX=/pf396-profile/client/prefix WINEDEBUG=err+all WINEDLLOVERRIDES=mscoree,mshtml= \
      DISPLAY=:99 GALLIUM_DRIVER=virgl LIBGL_ALWAYS_SOFTWARE=0 "$@"
  }
  # The original Linux Wine server uses a UID-owned socket derived from prefix dev/inode.
  dev411=$(stat -c %d /pf396-profile/client/prefix)
  ino411=$(stat -c %i /pf396-profile/client/prefix)
  sockbase="/tmp/.wine-1000/server-$(printf '%x-%x' "$dev411" "$ino411")"
  sock411="$sockbase/socket"
  test ! -e "$sock411"
  pf412_drain "$logdir/server.fifo" "$logdir/server.log" "$logdir/server.excess" &
  server_drain=$!
  pf412_wine /github/home/wine-wow64/bin/wineserver -f -p30 > "$logdir/server.fifo" 2>&1 &
  server411=$!
  ready411=0
  for i in $(seq 1 30); do
    if test -S "$sock411" && kill -0 "$server411" 2>/dev/null; then ready411=1;break;fi
    if ! kill -0 "$server411" 2>/dev/null; then break;fi
    sleep 1
  done
  if test "$ready411" != 1; then
    echo PF412_FOREGROUND_SERVER_SOCKET_NOT_READY
    set +e
    wait "$server411";srv411=$?
    wait "$server_drain";sd411=$?
    set -e
    echo "PF412_FOREGROUND_SERVER_EXIT=$srv411 drain=$sd411"
    test ! -f "$logdir/server.log" || tail -n 20 "$logdir/server.log"
    exit 1
  fi
  test "$(stat -c '%u:%g:%a' /tmp/.wine-1000)" = 1000:1000:700
  test "$(stat -c '%u:%g:%a' "$sockbase")" = 1000:1000:700
  test "$(stat -c %u "$sock411")" = 1000
  socket_ino=$(stat -c %i "$sock411")
  echo PF412_FOREGROUND_WINESERVER_SOCKET_READY
  pf412_drain "$logdir/client.fifo" "$logdir/client.log" "$logdir/client.excess" &
  client_drain=$!
  set +e
  pf412_wine /github/home/wine-wow64/bin/wine 'C:\PlayForgeSynthetic\ProfileExec411.exe' > "$logdir/client.fifo" 2>&1
  rc411=$?
  same411=0
  if kill -0 "$server411" 2>/dev/null && test -S "$sock411" && test "$(stat -c %i "$sock411")" = "$socket_ino"; then same411=1;fi
  wait "$server411";srv411=$?
  pf396_wine /github/home/wine-wow64/bin/wineserver -w;drain411=$?
  wait "$server_drain";sd411=$?
  wait "$client_drain";cd411=$?
  set -e
  echo "PF411_PROFILE_INSTALLED_PE_EXIT=$rc411"
  echo "PF412_FOREGROUND_SERVER_EXIT=$srv411 socket_same_after_client=$same411 wineserver_wait=$drain411"
  echo "PF412_CAPTURE_DRAINS server=$sd411 client=$cd411"
  test "$sd411:$cd411" = 0:0
  for side in server client; do
    test "$(wc -c < "$logdir/$side.log")" -le 65536
    ignored411=$(tr -d '[:space:]' < "$logdir/$side.excess")
    case "$ignored411" in ''|*[!0-9]*) exit 1;;esac
    echo "PF412_CAPTURE side=$side retained=$(wc -c < "$logdir/$side.log") excess=$ignored411"
    echo "PF412_$(printf '%s' "$side" | tr '[:lower:]' '[:upper:]')_STDERR_BEGIN"
    tail -n 20 "$logdir/$side.log"
    echo "PF412_$(printf '%s' "$side" | tr '[:lower:]' '[:upper:]')_STDERR_END"
  done
  test "$drain411" = 0
  test ! -e "$sock411"
  echo PF412_WINESERVER_WAIT_AND_SOCKET_ABSENT
  if test "$rc411" = 0; then
    test "$srv411:$same411" = 0:1
    test "$(grep -c '^PF411_PROFILE_INSTALLED_PE_EXEC_OK' "$logdir/client.log")" = 1
    test "$(cat "$profile_proof")" = PF411_SYNTHETIC_PROFILE_PE_WRITE_OK
    test "$(stat -c '%u:%g' "$profile_proof")" = 1000:1000
    echo PF411_PROFILE_INSTALLED_PE_ACTUAL_PASS
    echo PF412_FOREGROUND_WINESERVER_NORMAL_EXIT_PROVEN
  else
    test "$rc411" != 124
    test "$rc411" != 137
    test "$srv411" != 124
    test "$srv411" != 137
    test ! -e "$profile_proof"
    echo PF411_PROFILE_INSTALLED_PE_ACTUAL_DENIED_OR_FAILED
    if test "$srv411" = 0; then echo PF412_FOREGROUND_WINESERVER_NORMAL_EXIT_PROVEN;fi
  fi
  rm -f "$logdir/server.fifo" "$logdir/client.fifo" "$logdir/server.log" "$logdir/client.log" "$logdir/server.excess" "$logdir/client.excess"
  rmdir "$logdir"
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
    print("PF412_ONLY_INIT_GUEST_MEASUREMENT_DELTA_AND_FIXED_SYNTHETIC_FIXTURE",sha(f),sha(b+suffix))
if __name__=="__main__":main()
