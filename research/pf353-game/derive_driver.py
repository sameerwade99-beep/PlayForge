"""Add bounded phase logging/deadlines to the exact historical PF330A driver.
No change to the original frame parser, expected pixel colors, click or 4096 checks."""
from pathlib import Path
import sys, hashlib
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
source=Path(sys.argv[1]); out=Path(sys.argv[2])
s=source.read_text()
s=once(s,"import queue, re, subprocess, sys, threading, time","import queue, re, subprocess, sys, threading, time, os, signal")
s=once(s,"stderr=subprocess.STDOUT,bufsize=0)","stderr=subprocess.STDOUT,bufsize=0,start_new_session=True)")
s=once(s,"                    f.write(raw)","""                    f.write(raw)
                    if raw.startswith((b"PF250C_",b"PF353_X11_COMPARE=",b"PF353_GAME_ACCELERATED_READY",b"PF315_GUEST_EXEC_BEGIN",b"PF326_GUEST_LIVE_READY=",b"PF324_GUEST_X11_OBSERVATION=",b"PF315_GUEST_PROCESS_EXIT=")):
                        print("PF353_LIVE_EVENT",raw.decode("ascii",errors="replace").strip()[:400],flush=True)""")
s=once(s,"    readiness_deadline=None","    readiness_deadline=None\n    phase_deadline=None; last_stage=-1")
s=once(s,"            left=deadline-time.monotonic()","""            if stage!=last_stage:
                print("PF353_LIVE_DRIVER_STAGE",stage,flush=True)
                phase_deadline=time.monotonic()+(360 if stage==9 else 200)
                last_stage=stage
            left=deadline-time.monotonic()
            # No phase timeout until the real entry marker/live-ready event.
            if ready and phase_deadline is not None:
                left=min(left,phase_deadline-time.monotonic())""")
s=once(s,"            if line==READY:ready=True","            if line==READY:ready=True;phase_deadline=time.monotonic()+200")
s=once(s,"        if p.poll() is None:p.kill();p.wait()","""        if p.poll() is None:
            os.killpg(p.pid,signal.SIGTERM)
            try:p.wait(timeout=10)
            except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()""")
compile(s,str(out),"exec")
out.write_text(s)
print("PF353_DRIVER_ONLY_BOUNDED_DIAGNOSTIC_DELTA",hashlib.sha256(source.read_bytes()).hexdigest(),hashlib.sha256(out.read_bytes()).hexdigest())
