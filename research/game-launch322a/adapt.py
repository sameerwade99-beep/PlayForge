#!/usr/bin/env python3
"""Only a fixed Godot 4 diagnostics profile, no arbitrary game arguments."""
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
def edit(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
edit('  if run_wine /github/home/wine-wow64/bin/wine "$executable" >"$capture/pipe" 2>&1; then',r'''  # The selected EXE remains data. The flags are fixed and only requested when
  # the executable contains all three Godot engine/CLI identifiers.
  set --
  if LC_ALL=C grep -aFq -- 'Godot Engine' "$executable" &&
     LC_ALL=C grep -aFq -- '--rendering-method' "$executable" &&
     LC_ALL=C grep -aFq -- '--rendering-driver' "$executable"; then
    set -- --rendering-method gl_compatibility --rendering-driver opengl3
    echo PF322_GUEST_LAUNCH_PROFILE=godot-gl-compatibility
  else
    echo PF322_GUEST_LAUNCH_PROFILE=generic
  fi
  if run_wine /github/home/wine-wow64/bin/wine "$executable" "$@" >"$capture/pipe" 2>&1; then''')
edit('  echo PF315_GUEST_WINESERVER_DRAINED',r'''  echo PF315_GUEST_WINESERVER_DRAINED
  if test "$code" -eq 139; then
    echo PF322_GUEST_SIGSEGV_DIAGNOSTIC_BEGIN
    (dmesg 2>/dev/null | grep -Ei 'segfault|general protection|trap invalid opcode|unhandled fault' | tail -n 10 | cut -c 1-240 | sed 's/^/PF322_GUEST_KERNEL_FAULT: /') || :
    echo PF322_GUEST_SIGSEGV_DIAGNOSTIC_END
  fi''')
p.write_text(s)
