#!/usr/bin/env python3
"""Apply a bounded Godot-only client renderer experiment to reviewed PF322 guest."""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
edit('  if run_wine /github/home/wine-wow64/bin/wine "$executable" "$@" >"$capture/pipe" 2>&1; then',r'''  # Keep Xvfb/EGL and all non-Godot launches on their previously reviewed policy.
  # env overrides only the selected Windows client; the existing run_wine timeout remains.
  monitor=
  if test "$#" -gt 0; then
    echo PF323_GUEST_GODOT_CLIENT_POLICY=llvmpipe,threads=2,resolution=640x360,audio=Dummy
    (
      n=0
      while test "$n" -lt 120 && test ! -e "$capture/observe.stop"; do
        uptime=$(awk '{print $1}' /proc/uptime)
        busy=$(awk '/^cpu / {print $2+$3+$4+$7+$8; exit}' /proc/stat)
        windows=unavailable
        digest=unavailable
        if command -v xwininfo >/dev/null 2>&1; then
          count=$(timeout -k 1 4 env DISPLAY=:99 LC_ALL=C xwininfo -root -tree 2>/dev/null |
            awk '/^[[:space:]]*[0-9]+ child(ren)?:/ {print $1; exit}') || count=
          case "$count" in ''|*[!0-9]*) ;; *) windows=$count;; esac
        fi
        if command -v xwd >/dev/null 2>&1; then
          if (ulimit -f 16384; timeout -k 1 4 env DISPLAY=:99 LC_ALL=C xwd -root -silent -out "$capture/screen.xwd" >/dev/null 2>&1) &&
             test -s "$capture/screen.xwd"; then
            digest=$(sha256sum "$capture/screen.xwd" | cut -d ' ' -f 1)
          fi
          rm -f "$capture/screen.xwd"
        fi
        printf 'PF323_GUEST_OBSERVATION=%s uptime=%s guest_busy_ticks=%s x11_root_children=%s x11_root_hash=%s\n' "$n" "$uptime" "$busy" "$windows" "$digest"
        n=$((n+1))
        for i in 1 2 3; do
          test ! -e "$capture/observe.stop" || break
          sleep 5
        done
      done
    ) &
    monitor=$!
    set -- /usr/bin/env GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2 /github/home/wine-wow64/bin/wine "$executable" "$@" --resolution 640x360 --audio-driver Dummy
  else
    set -- /github/home/wine-wow64/bin/wine "$executable"
  fi
  if run_wine "$@" >"$capture/pipe" 2>&1; then''')
edit(r'''  printf 'PF315_GUEST_PROCESS_EXIT=%s\n' "$code"''',r'''  if test -n "$monitor"; then
    touch "$capture/observe.stop"
    wait "$monitor" || :
    echo PF323_GUEST_OBSERVATION_COMPLETE
  fi
  printf 'PF315_GUEST_PROCESS_EXIT=%s\n' "$code"''')
p.write_text(s)
