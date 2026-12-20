#!/usr/bin/env python3
"""PF323A requires actual Godot llvmpipe output plus validated shader readback."""
from pathlib import Path
import re, subprocess, sys
root=Path(sys.argv[1])
subprocess.run([sys.executable, "research/game-launch322a/verify.py", str(root)],check=True)
prefix="PF323_GUEST_GODOT_CLIENT_POLICY="
policy=prefix+"llvmpipe,threads=2,resolution=640x360,audio=Dummy"
for label in ("root","nested","tampered"):
    log=(root/(label+".log")).read_text(errors="replace")
    assert prefix not in log and "PF323_GUEST_OBSERVATION=" not in log,label
lines=(root/"godot.log").read_text(errors="replace").replace("\r","").splitlines()
assert lines.count(policy)==1
assert lines.count("PF323_GUEST_OBSERVATION_COMPLETE")==1
start=lines.index("PF315_GUEST_EXEC_BEGIN")
stop=lines.index("PF315_GUEST_PROCESS_EXIT=0")
assert start<lines.index(policy)<lines.index("PF323_GUEST_OBSERVATION_COMPLETE")<stop
samples=[(i,re.fullmatch(r"PF323_GUEST_OBSERVATION=(\d+) uptime=(\d+(?:\.\d+)?) guest_busy_ticks=(\d+) x11_root_children=(\d+|unavailable) x11_root_hash=([0-9a-f]{64}|unavailable)",x)) for i,x in enumerate(lines) if x.startswith("PF323_GUEST_OBSERVATION=")]
assert samples and all(m and lines.index(policy)<i<stop for i,m in samples),samples
assert [int(m.group(1)) for _,m in samples]==list(range(len(samples)))
app=[x.removeprefix("PF318_APP_LOG: ") for x in lines if x.startswith("PF318_APP_LOG: ")]
renderers=[x for x in app if "OpenGL API" in x and "Compatibility" in x]
assert len(renderers)==1 and "llvmpipe" in renderers[0].lower(),renderers
assert not any("LLVM ERROR" in x or "Segmentation fault" in x for x in app)
print("PF323A_GODOT_CLIENT_LLVMPIPE_SHADER_READBACK_OK")
print("PF323A_GUEST_OBSERVATIONS="+str(len(samples)))
print("PF323A_X11_WINDOW_HASH_DIAGNOSTIC_ONLY")
