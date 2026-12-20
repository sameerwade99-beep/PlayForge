#!/usr/bin/env python3
"""Extend only 324's bounded observation, retaining previous graphics and generic session timeouts."""
from pathlib import Path
import sys,re
init,guest=map(Path,sys.argv[1:])
s=guest.read_text()
old=r'''        if observation=$(timeout -k 1 8 setpriv --reuid=1000 --regid=1000 --clear-groups env -i PATH=/usr/bin:/bin HOME=/home/pfprobe LC_ALL=C DISPLAY=:99 /pf324-x11-probe "$executable" 2>/dev/null); then
          printf 'PF324_GUEST_X11_OBSERVATION=%s %s\n' "$n" "$observation"
        else'''
assert s.count(old)==1
new=r'''        # Bounded local readback: four snapshots total, only on changed mapped roots.
        capture_seq=-1
        if [ "${pf325_frames:-0}" -lt 4 ]; then capture_seq="$n"; fi
        if observation=$(timeout -k 1 8 setpriv --reuid=1000 --regid=1000 --clear-groups env -i PATH=/usr/bin:/bin HOME=/home/pfprobe LC_ALL=C DISPLAY=:99 /pf324-x11-probe "$executable" "${pf325_last_hash:-none}" "$capture_seq" 2>/dev/null); then
          printf 'PF324_GUEST_X11_OBSERVATION=%s %s\n' "$n" "$observation"
          case "$observation" in
            *"PF325_GUEST_FRAME_END=$n fnv64="*)
              candidate_hash="${observation#*fnv64=}"
              pf325_last_hash="${candidate_hash%% *}"
              pf325_frames=$(( ${pf325_frames:-0}+1 ))
              ;;
          esac
        else'''
s=s.replace(old,new)
def edit(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
# Change only the invocation-specific limit, retaining the reviewed generic 900s.
m=re.search(r'(?ms)^run_wine\(\) \{.*?^\}',s)
assert m, "run_wine wrapper not found"
wrapper=m.group()
assert re.search(r'\btimeout\b',wrapper)
new_wrapper,count=re.subn(r'(?<![\w.])900s?(?![\w.])',r'"${PF325_WINE_LIMIT:-900}"',wrapper)
assert count==1,wrapper
edit(wrapper,new_wrapper)
# Delay selecting the collector until the fixed Godot profile is known.
edit(r'''  (head -c 8192 > "$capture/output"; cat >/dev/null) < "$capture/pipe" &
  collector=$!
''',"")
edit("  monitor=\n",r'''  if test "$#" -gt 0; then
    # Preserve bounded head and tail of non-trace client messages and a separate
    # bounded tail of all Wine/Godot output. No unbounded files or raw log sharing.
    LC_ALL=C awk -v app="$capture/output" -v trace="$capture/trace" '
      { line=substr($0,1,1023) "\n"
        recent=recent line
        if(length(recent)>16384) recent=substr(recent,length(recent)-16383)
        if(index(line,":trace:loaddll:")==0) {
          if(!full && length(first)+length(line)<=4096) first=first line
          else {full=1; last=last line
            if(length(last)>4096) last=substr(last,length(last)-4095)}
        }
      }
      END {printf "%s%s",first,last > app; printf "%s",recent > trace}
    ' < "$capture/pipe" &
  else
    (head -c 8192 > "$capture/output"; cat >/dev/null) < "$capture/pipe" &
  fi
  collector=$!
  monitor=
''')
edit('        for i in 1 2 3; do', '        for i in 1 2 3 4 5 6; do')
edit('    set -- /usr/bin/env GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2 /github/home/wine-wow64/bin/wine "$executable" "$@" --resolution 640x360 --audio-driver Dummy',
     r'''    PF325_WINE_LIMIT=2400
    echo PF325_GUEST_DIAGNOSTIC_POLICY=timeout:2400,verbose:yes,winedebug:+timestamp,+loaddll
    set -- /usr/bin/env GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2 WINEDEBUG=+timestamp,+loaddll /github/home/wine-wow64/bin/wine "$executable" "$@" --resolution 640x360 --audio-driver Dummy --verbose''')
edit('  if test -n "$monitor"; then', '  unset PF325_WINE_LIMIT\n  if test -n "$monitor"; then')
edit('  rm -rf "$capture"',r'''  if test -f "$capture/trace"; then
    printf 'PF325_GUEST_TRACE_BYTES=%s\n' "$(wc -c < "$capture/trace" | tr -d ' ')"
    (LC_ALL=C tr -cd '\11\12\40-\176' < "$capture/trace"; printf '\n') | sed 's/^/PF325_APP_TRACE: /'
  fi
  rm -rf "$capture"''')
guest.write_text(s)
