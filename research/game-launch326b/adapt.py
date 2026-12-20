"""Stage private live helper alongside the immutable 325 diagnostic helper."""
from pathlib import Path
import sys
init,guest=map(Path,sys.argv[1:])
s=init.read_text()
old="echo PF324_GUEST_X11_PROBE_STAGED"
assert s.count(old)==1
s=s.replace(old,'''test -s /pf326-live-probe
/bin/busybox cp /pf326-live-probe /newroot/pf326-live-probe
/bin/busybox chmod 0755 /newroot/pf326-live-probe
test -s /pf326-libXtst.so.6
/bin/busybox cp /pf326-libXtst.so.6 /newroot/pf326-libXtst.so.6
/bin/busybox chmod 0644 /newroot/pf326-libXtst.so.6
echo PF326_GUEST_LIVE_PROBE_STAGED
'''+old)
init.write_text(s)
s=guest.read_text()
old="  monitor=\n"
assert s.count(old)==1
s=s.replace(old,old+"  pf326_live=\n")
old="    PF325_WINE_LIMIT=2400"
assert s.count(old)==1
s=s.replace(old,'''    # Root opens the existing private serial device; only the unprivileged
    # fixed parser receives it, never the Windows client or a shell.
    if ! stty -F /dev/ttyS0 -icanon -echo -isig -iexten -icrnl -inlcr -igncr -ixon -ixoff min 1 time 0; then
      echo PF326_GUEST_LIVE_FAILURE=tty-setup
      exit 72
    fi
    setpriv --reuid=1000 --regid=1000 --clear-groups env -i PATH=/usr/bin:/bin HOME=/home/pfprobe LC_ALL=C DISPLAY=:99 /pf326-live-probe < /dev/ttyS0 &
    pf326_live=$!
'''+old)
old='  if run_wine "$@" >"$capture/pipe" 2>&1; then'
assert s.count(old)==1
s=s.replace(old,'''  # The interactive reader is the only selected-client serial input consumer.
  if test -n "$pf326_live"; then exec 3</dev/null; else exec 3<&0; fi
  if run_wine "$@" <&3 >"$capture/pipe" 2>&1; then''')
old="  unset PF325_WINE_LIMIT"
assert s.count(old)==1
s=s.replace(old,'''  exec 3<&-
  if test -n "$pf326_live"; then
    kill "$pf326_live" 2>/dev/null || :
    wait "$pf326_live" 2>/dev/null || :
    echo PF326_GUEST_LIVE_STOPPED
  fi
'''+old)
guest.write_text(s)
