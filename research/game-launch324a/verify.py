#!/usr/bin/env python3
"""Require independent X11 root pixel change of the original Godot fixture."""
from pathlib import Path
import re,subprocess,sys
root=Path(sys.argv[1])
subprocess.run([sys.executable,"research/game-launch323a/verify.py",str(root)],check=True)
for name in ("root","nested","tampered"):
    text=(root/(name+".log")).read_text(errors="replace")
    assert "PF324_GUEST_X11_OBSERVATION=" not in text,name
lines=(root/"godot.log").read_text(errors="replace").replace("\r","").splitlines()
assert lines.count("PF324_GUEST_X11_PROBE_STAGED")==1
start=lines.index("PF315_GUEST_EXEC_BEGIN")
end=lines.index("PF323_GUEST_OBSERVATION_COMPLETE")
rx=re.compile(r"PF324_GUEST_X11_OBSERVATION=(\d+) x11=ok root=(\d+)x(\d+) children=(\d+) scanned=(\d+) mapped=(\d+) samples=576 fnv64=([a-f0-9]{16}) green=(\d+) red=(\d+) comm_matches=(\d+) comm_ticks=(\d+) tck=(\d+)")
all_samples=[s for s in lines if s.startswith("PF324_GUEST_X11_OBSERVATION=")]
good=[]
for i,s in enumerate(all_samples):
    assert s.startswith(f"PF324_GUEST_X11_OBSERVATION={i} "),s
    assert start<lines.index(s)<end
    m=rx.fullmatch(s)
    if not m: continue
    seq,w,h,kids,scanned,mapped=map(int,m.groups()[:6])
    green,red,matches,ticks,tck=map(int,m.groups()[7:])
    assert 0<w<=4096 and 0<h<=4096 and w*h<=4194304
    assert 0<=mapped<=scanned<=min(kids,256) and green+red<=576
    assert tck>0
    good.append((seq,mapped,m.group(7),green,red,matches,ticks))
assert len(good)>=2,good
green=[x for x in good if x[1]>0 and x[3]>0]
red=[x for x in good if x[1]>0 and x[4]>0]
assert any(a[0]<b[0] and a[2]!=b[2] for a in green for b in red),(green,red)
assert any(x[5]>0 and x[6]>0 for x in good), "No matching Godot process CPU counter"
print("PF324A_INDEPENDENT_X11_ROOT_GREEN_TO_RED_OK")
print("PF324A_X11_VALID_SAMPLES="+str(len(good)))
print("PF324A_COMM_MATCHED_CPU_COUNTER_OK")
