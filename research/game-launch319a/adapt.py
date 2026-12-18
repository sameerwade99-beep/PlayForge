#!/usr/bin/env python3
"""Force a diagnostic software rasterizer in the disposable guest only."""
from pathlib import Path
import sys
p = Path(sys.argv[1])
s = p.read_text()
def edit(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)
old = 'setpriv --reuid=1000 --regid=1000 --clear-groups Xvfb :99 '
edit(old, r'''# Fixed, trusted preflight: report library availability separately from rendering.
echo PF319_GUEST_GRAPHICS_PREFLIGHT_BEGIN
if test -r /etc/os-release; then grep -E '^(ID|VERSION_ID|VERSION_CODENAME)=' /etc/os-release || :; fi
if test -x /usr/bin/dpkg-query; then
  for package in libegl1 libegl-mesa0 libgl1 libglx0 libglx-mesa0 libgl1-mesa-dri libllvm18 libllvm19; do
    dpkg-query -W -f='PF319_GUEST_PACKAGE=${Package} ${Version}\n' "$package" 2>/dev/null || :
  done
fi
cache=$(/sbin/ldconfig -p 2>/dev/null || :)
for soname in libEGL.so.1 libGL.so.1 libGLX.so.0; do
  if printf '%s\n' "$cache" | grep -F "$soname " >/dev/null; then
    echo "PF319_GUEST_SONAME=$soname present"
  else
    echo "PF319_GUEST_SONAME=$soname missing-from-cache"
  fi
done
grep -m1 '^flags' /proc/cpuinfo || :
echo PF319_GUEST_SOFTPIPE_REQUESTED
setpriv --reuid=1000 --regid=1000 --clear-groups env GALLIUM_DRIVER=softpipe LIBGL_ALWAYS_SOFTWARE=1 Xvfb :99 '''.replace(r'\$', '$'))
edit('WINEDEBUG=-all,err+all WINEDLLOVERRIDES=mscoree,mshtml= DISPLAY=:99 "$@"',
     'WINEDEBUG=-all,err+all WINEDLLOVERRIDES=mscoree,mshtml= DISPLAY=:99 GALLIUM_DRIVER=softpipe LIBGL_ALWAYS_SOFTWARE=1 "$@"')
# The same fixed guest policy must apply to the X server and Wine client.
assert s.count("GALLIUM_DRIVER=softpipe LIBGL_ALWAYS_SOFTWARE=1") == 2
p.write_text(s)
