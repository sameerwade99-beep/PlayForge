#!/usr/bin/env python3
"""Apply fixed signed-package files only to the disposable guest root."""
from pathlib import Path
import sys
p=Path(sys.argv[1])
q=Path(sys.argv[2])
s=p.read_text()
def edit(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
edit("echo PF309_GAME_FILES_VERIFIED",r'''echo PF309_GAME_FILES_VERIFIED
test -s /pf320-supplement.tar.gz
test -s /pf320-egl-probe
/bin/busybox tar -xzf /pf320-supplement.tar.gz -C /newroot
/bin/busybox cp /pf320-egl-probe /newroot/pf320-egl-probe
/bin/busybox chmod 0755 /newroot/pf320-egl-probe
echo PF320_GUEST_SUPPLEMENT_STAGED''')
p.write_text(s)
s=q.read_text()
edit("echo PF319_GUEST_GRAPHICS_PREFLIGHT_BEGIN",r'''test -x /sbin/ldconfig
/sbin/ldconfig
test -s /usr/share/vulkan/icd.d/lvp_icd.x86_64.json
echo PF320_GUEST_LIBRARY_CACHE_REBUILT
echo PF319_GUEST_GRAPHICS_PREFLIGHT_BEGIN''')
edit("run_wine() {",r'''timeout -k 5 90 setpriv --reuid=1000 --regid=1000 --clear-groups env -i PATH=/usr/bin:/bin HOME=/home/pfprobe LC_ALL=C DISPLAY=:99 GALLIUM_DRIVER=softpipe LIBGL_ALWAYS_SOFTWARE=1 /pf320-egl-probe
run_wine() {''')
edit('GALLIUM_DRIVER=softpipe LIBGL_ALWAYS_SOFTWARE=1 "$@"',
     'GALLIUM_DRIVER=softpipe LIBGL_ALWAYS_SOFTWARE=1 VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.x86_64.json "$@"')
q.write_text(s)
