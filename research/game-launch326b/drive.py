"""Drive actual QEMU serial input/output; no injected fixture state."""
import queue, re, subprocess, sys, threading, time
from pathlib import Path
from verify import Frame, colours

def main(log, cmd):
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,bufsize=0)
    q=queue.Queue()
    def reader():
        try:
            with Path(log).open("wb") as f:
                for raw in iter(p.stdout.readline,b""):
                    f.write(raw)
                    if raw.startswith((b"PF326_GUEST_LIVE_",b"PF324_GUEST_X11_OBSERVATION=",b"PF325_GUEST_FRAME_END=",b"PF315_GUEST_EXEC_BEGIN",b"PF326B_GUEST_XTEST_LOADER_ERROR=")):
                        q.put(raw.decode("ascii",errors="replace").strip())
        finally: q.put(None)
    thread=threading.Thread(target=reader,daemon=True)
    thread.start()
    deadline=time.monotonic()+3200
    readiness_deadline=None
    ready=False; stage=0; green_obs=False; red_obs=False; frame=None
    def send(s):
        p.stdin.write((s+"\n").encode("ascii"));p.stdin.flush()
        print("PF326_HOST_SENT="+s,flush=True)
    try:
        while True:
            left=deadline-time.monotonic()
            if readiness_deadline is not None and not ready:
                left=min(left,readiness_deadline-time.monotonic())
            assert left>0,"live proof timed out"
            try:line=q.get(timeout=left)
            except queue.Empty:raise AssertionError("guest ready/frame deadline exceeded") from None
            if line is None: break
            if line=="PF315_GUEST_EXEC_BEGIN": readiness_deadline=time.monotonic()+120
            if line.startswith(("PF326_GUEST_LIVE_FAILURE=","PF326B_GUEST_XTEST_LOADER_ERROR=")):
                raise AssertionError(line)
            if line=="PF326_GUEST_LIVE_READY=256x144 xtest=1": ready=True
            if line.startswith("PF324_GUEST_X11_OBSERVATION="):
                m=re.search(r" green=(\d+) red=(\d+) ",line)
                if m:
                    if int(m[1])>100: green_obs=True
                    if int(m[2])>100: red_obs=True
            if stage==0 and ready and green_obs and line.startswith("PF325_GUEST_FRAME_END="):
                send("PF326_CAP=1"); stage=1
            elif stage==4 and red_obs and line.startswith("PF325_GUEST_FRAME_END="):
                send("PF326_CAP=4"); stage=5
            if line.startswith("PF326_GUEST_LIVE_FRAME_BEGIN="):
                assert frame is None
                frame=Frame(line)
            elif line.startswith("PF326_GUEST_LIVE_FRAME_ROW="):
                assert frame is not None
                frame.row(line)
            elif line.startswith("PF326_GUEST_LIVE_FRAME_END="):
                assert frame is not None
                seq,data=frame.finish(line); frame=None
                g,r,center=colours(data)
                if stage==1:
                    assert seq==1 and g>1000 and r<100,(seq,g,r)
                    send("PF326_TAP=2:256:72");stage=2
                elif stage==5:
                    assert seq==4 and r>1000 and g<100,(seq,g,r)
                    stage=6
                else: raise AssertionError("unexpected frame")
            elif line=="PF326_GUEST_LIVE_REJECT=2":
                assert stage==2
                # Target pixels verified green in the pre-click capture.
                x,y=center
                send(f"PF326_TAP=3:{x}:{y}");stage=3
            elif line.startswith("PF326_GUEST_LIVE_TAP=3 "):
                assert stage==3
                stage=4
            elif line.startswith("PF326_GUEST_LIVE_UNAVAILABLE="):
                raise AssertionError(line)
        assert stage==6 and ready and frame is None,stage
        assert p.wait(timeout=30)==0
    finally:
        if p.poll() is None:
            p.kill();p.wait()
        thread.join(timeout=5)
        p.stdin.close()
    print("PF326_HOST_SERIAL_ROUNDTRIP_OK")
if __name__=="__main__": main(sys.argv[1],sys.argv[2:])
