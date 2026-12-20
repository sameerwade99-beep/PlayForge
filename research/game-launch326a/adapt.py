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
    setpriv --reuid=1000 --regid=1000 --clear-groups env -i PATH=/usr/bin:/bin HOME=/home/pfprobe LC_ALL=C DISPLAY=:99 /pf326-live-probe < /dev/ttyS0 &
    pf326_live=$!
'''+old)
old="  unset PF325_WINE_LIMIT"
assert s.count(old)==1
s=s.replace(old,'''  if test -n "$pf326_live"; then
    kill "$pf326_live" 2>/dev/null || :
    wait "$pf326_live" 2>/dev/null || :
    echo PF326_GUEST_LIVE_STOPPED
  fi
'''+old)
guest.write_text(s)
