#!/usr/bin/env python3
"""Create explicit PF416 generic guest augmentation from the exact PF355 capsule."""
import hashlib,pathlib,sys
d=pathlib.Path(sys.argv[1])
def exact(n,expected,size):
 b=(d/n).read_bytes()
 assert len(b)==size and hashlib.sha256(b).hexdigest()==expected,n
 return b.decode("utf-8")
def one(text,old,new):
 assert text.count(old)==1,old[:100]
 return text.replace(old,new)
outer=exact("init-original416","3c27fa8ffb5c65581611ecf1443e774f198bed816bff137bef0554bf844916bc",5106)
guest=exact("init-guest-original416","814814edbc8923b694ce591b0f3130fd0d81ff8591866155420f301e00dbe5e0",19003)
outer=one(outer,'/bin/busybox cp /init-guest /newroot/init\n',
'''for screen_asset in pf416-capture pf416-launch; do
  test -s "/$screen_asset"
  test ! -e "/newroot/$screen_asset"
  /bin/busybox cp "/$screen_asset" "/newroot/$screen_asset"
  /bin/busybox chmod 0555 "/newroot/$screen_asset"
  /bin/busybox cmp "/$screen_asset" "/newroot/$screen_asset"
done
echo PF416_SCREEN_HELPER_STAGED
/bin/busybox cp /init-guest /newroot/init
''')
start='    # Private, root-owned lock. Open each writer'
end='    PF325_WINE_LIMIT=2400\n'
assert guest.count(start)==guest.count(end)==1
a=guest.index(start);b=guest.index(end,a)+len(end)
screen='''    # This is the explicit PF416 capsule only. Original PF355/default is unchanged.
    # No selected Windows process has started. Reporter holds only root-opened FDs.
    PF325_WINE_LIMIT=2400
    echo PF353_GUEST_CLIENT_POLICY=virgl,display=:99
    screen_pid=
    screen_fail() {
      exec 8<&- 9<&-
      if test -n "$screen_pid"; then kill "$screen_pid" 2>/dev/null || :; wait "$screen_pid" || :; fi
      rm -f /run/pf416-screen-ready
      kill "$collector" 2>/dev/null || :; wait "$collector" || :
      rm -rf "$capture"
      cd /home/pfprobe/pf309
      sha256sum -c /pf309-expected.sha256
      umount /mnt/game355
      wait "$pf355_pid" || :
      test ! -e /proc/"$pf355_pid"
      echo PF355_DIRECT_SOURCE_UNMOUNTED
      echo PF416_GUEST_SCREEN_START_FAILED
      exit 74
    }
    command -v unshare >/dev/null && command -v readlink >/dev/null || screen_fail
    awk -F: '$3==1001 {found=1} END{exit(found?1:0)}' /etc/passwd /etc/group || screen_fail
    screen_port=
    screen_tries=0
    while test "$screen_tries" -lt 30; do
      screen_port=
      for screen_name in /sys/class/virtio-ports/*/name; do
        if test -f "$screen_name" && test "$(cat "$screen_name")" = playforge.screen416; then
          screen_dir=@{screen_name%/name}
          test -z "$screen_port" || screen_fail
          screen_port=/dev/@{screen_dir##*/}
        fi
      done
      if test -n "$screen_port" && test -c "$screen_port"; then break; fi
      screen_tries=$((screen_tries+1)); sleep 1
    done
    test -n "$screen_port" && test -c "$screen_port" && test ! -L "$screen_port" && test "$screen_port" != "$pf355_port" || screen_fail
    IFS= read -r screen_dev < "$screen_dir/dev" || screen_fail
    case "$screen_dev" in *:*) ;; *) screen_fail;; esac
    screen_major=@{screen_dev%:*};screen_minor=@{screen_dev#*:}
    case "$screen_major" in ''|*[!0-9]*) screen_fail;; esac
    case "$screen_minor" in ''|*[!0-9]*) screen_fail;; esac
    chown 0:0 "$screen_port" && chmod 0600 "$screen_port" || screen_fail
    test "$(stat -c '%u:%g:%a' "$screen_port")" = 0:0:600 || screen_fail
    setpriv --reuid=1000 --regid=1000 --clear-groups --no-new-privs /bin/sh -c 'test "$(id -u)" = 1000 && test "$(id -g)" = 1000' || screen_fail
    if setpriv --reuid=1000 --regid=1000 --clear-groups --no-new-privs /bin/sh -c 'exec 9<> "$1"' sh "$screen_port" </dev/null >/dev/null 2>&1; then screen_fail; fi
    echo PF416_SCREEN_WINE_UID_RAW_PORT_OPEN_DENIED
    test ! -e /run/pf416-hidden && test ! -L /run/pf416-hidden && test ! -e /run/pf416-screen-home && test ! -L /run/pf416-screen-home || screen_fail
    mkdir -m 000 /run/pf416-hidden && mkdir -m 0700 /run/pf416-screen-home && chown 1001:1001 /run/pf416-screen-home || screen_fail
    test ! -e /run/pf416-screen-ready && test ! -L /run/pf416-screen-ready || screen_fail
    mkfifo -m 0600 /run/pf416-screen-ready || screen_fail
    screen_parent_ns=$(readlink /proc/self/ns/mnt) || screen_fail
    test -n "$screen_parent_ns" || screen_fail
    echo PF416_GUEST_SCREEN_PORT_READY
    exec 8<> "$screen_port"
    exec 9<> /run/pf416-screen-ready
    timeout -k 3 "$PF325_WINE_LIMIT" unshare --mount --propagation private /pf416-launch "$screen_major" "$screen_minor" "$screen_parent_ns" </dev/null &
    screen_pid=$!
    exec 8<&-
    screen_ready=$(timeout -k 1 15 head -c 2 <&9) || screen_ready=
    exec 9<&-
    rm -f /run/pf416-screen-ready
    test "$screen_ready" = R && kill -0 "$screen_pid" && test ! -e /proc/self/fd/8 && test ! -e /proc/self/fd/9 || screen_fail
    echo PF416_GUEST_SCREEN_PARENT_FDS_CLOSED
'''.replace('@{',chr(36)+'{')
guest=guest[:a]+screen+guest[b:]
guest=one(guest,'    pf336_emit echo PF325_GUEST_DIAGNOSTIC_POLICY=timeout:2400,verbose:yes,winedebug:+timestamp,+loaddll 7<"$capture/pf336.serial.lock" || exit 74\n',
           '    echo PF325_GUEST_DIAGNOSTIC_POLICY=timeout:2400,verbose:yes,winedebug:+timestamp,+loaddll\n')
guest=one(guest,'  if test -n "$pf326_live"; then exec 3</dev/null; else exec 3<&0; fi\n','  exec 3</dev/null\n')
guest=one(guest,'  if run_wine "$@" <&3 >"$capture/pipe" 2>&1; then\n','  echo PF416_SELECTED_WINE_EXEC_READY\n  if run_wine "$@" <&3 >"$capture/pipe" 2>&1; then\n')
a=guest.index('  if test -n "$pf326_live"; then\n',guest.index('  exec 3<&-\n'))
b=guest.index('  unset PF325_WINE_LIMIT\n',a)
guest=guest[:a]+'''  printf 'PF315_GUEST_PROCESS_EXIT=%s\\n' "$code"
  echo PF416_SELECTED_WINE_RETURNED
  test -n "@{screen_pid:-}"
  screen_wait=0;screen_expired=0;screen_rc=0
  while kill -0 "$screen_pid" 2>/dev/null && test "$screen_wait" -lt 15; do
    screen_wait=$((screen_wait+1)); sleep 1
  done
  if kill -0 "$screen_pid" 2>/dev/null; then screen_expired=1;kill "$screen_pid" 2>/dev/null || :; fi
  wait "$screen_pid" || screen_rc=$?
  if test "$screen_expired" -eq 1 && test "$screen_rc" -eq 0; then screen_rc=124; fi
  if test "$screen_rc" -eq 0; then
    echo PF416_GUEST_SCREEN_STREAM_CLEAN
  else
    printf 'PF416_GUEST_SCREEN_STREAM_FAILURE=%s\\n' "$screen_rc"
  fi
'''.replace('@{',chr(36)+'{')+guest[b:]
guest=one(guest,'  printf \'PF315_GUEST_PROCESS_EXIT=%s\\n\' "$code"\n  run_wine /github/home/wine-wow64/bin/wineserver -w >/dev/null 2>&1\n',
               '  run_wine /github/home/wine-wow64/bin/wineserver -w >/dev/null 2>&1\n')
guest=one(guest,'  echo PF355_DIRECT_SOURCE_UNMOUNTED\n)',
               '  echo PF355_DIRECT_SOURCE_UNMOUNTED\n  test "$screen_rc" -eq 0\n)')
assert 'xwd -root' not in guest and '/pf326-live-probe <' not in guest
assert 'PF415_' not in guest and 'PF415_' not in outer
assert guest.count('PF315_GUEST_PROCESS_EXIT=%s')==1
assert guest.index('PF315_GUEST_PROCESS_EXIT=%s')<guest.index('screen_wait=0')
assert guest.count('run_wine /github/home/wine-wow64/bin/wineserver -w >/dev/null 2>&1')==1
assert outer.count('echo PF309_GAME_FILES_VERIFIED')==1
(d/'init').write_text(outer);(d/'init-guest').write_text(guest)
