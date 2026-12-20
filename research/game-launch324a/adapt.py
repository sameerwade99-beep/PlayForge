#!/usr/bin/env python3
"""Stage an explicit read-only X11 helper on the disposable root; retain 323 policy."""
from pathlib import Path
import sys
init,guest=map(Path, sys.argv[1:])
s=init.read_text()
old="echo PF320_GUEST_SUPPLEMENT_STAGED"
assert s.count(old)==1
s=s.replace(old,r'''test -s /pf324-x11-probe
/bin/busybox cp /pf324-x11-probe /newroot/pf324-x11-probe
/bin/busybox chmod 0755 /newroot/pf324-x11-probe
echo PF324_GUEST_X11_PROBE_STAGED
echo PF320_GUEST_SUPPLEMENT_STAGED''')
init.write_text(s)
s=guest.read_text()
anchor=r'''        n=$((n+1))
        for i in 1 2 3; do'''
assert s.count(anchor)==1
s=s.replace(anchor,r'''        # Read the private Xvfb root as the same unprivileged user as Wine.
        # Only bounded numeric metadata and sampled fingerprint leave the guest.
        if observation=$(timeout -k 1 8 setpriv --reuid=1000 --regid=1000 --clear-groups env -i PATH=/usr/bin:/bin HOME=/home/pfprobe LC_ALL=C DISPLAY=:99 /pf324-x11-probe "$executable" 2>/dev/null); then
          printf 'PF324_GUEST_X11_OBSERVATION=%s %s\n' "$n" "$observation"
        else
          printf 'PF324_GUEST_X11_OBSERVATION=%s x11=probe-failed\n' "$n"
        fi
        n=$((n+1))
        for i in 1 2 3; do''')
guest.write_text(s)
