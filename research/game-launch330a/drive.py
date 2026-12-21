"""Drive the exact guest serial parser past 512 attempts and to its bounded 4096-attempt exit."""
import queue, re, subprocess, sys, threading, time
from pathlib import Path
from verify import Frame, colours, READY, LIMIT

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
    thread=threading.Thread(target=reader,daemon=True);thread.start()
    deadline=time.monotonic()+3200
    readiness_deadline=None
    ready=False; stage=0; green_obs=False; red_obs=False; frame=None
    rejects=0; batch_end=1; duplicate_rejects=0; duplicate_sent=0
    def send(s):
        p.stdin.write((s+"\n").encode("ascii"));p.stdin.flush()
    def send_invalid_batch():
        nonlocal batch_end
        first=batch_end+1;batch_end=min(512,batch_end+16)
        for seq in range(first,batch_end+1):send(f"PF326_TAP={seq}:256:72")
    def send_duplicate_batch():
        nonlocal duplicate_sent
        count=min(16,LIMIT-516-duplicate_sent)
        for _ in range(count):send("PF326_CAP=4096")
        duplicate_sent+=count
    try:
        while True:
            left=deadline-time.monotonic()
            if readiness_deadline is not None and not ready:left=min(left,readiness_deadline-time.monotonic())
            assert left>0,"live proof timed out"
            try:line=q.get(timeout=left)
            except queue.Empty:raise AssertionError("guest ready/frame deadline exceeded") from None
            if line is None:break
            if line=="PF315_GUEST_EXEC_BEGIN":readiness_deadline=time.monotonic()+120
            if line.startswith(("PF326_GUEST_LIVE_FAILURE=","PF326B_GUEST_XTEST_LOADER_ERROR=")):raise AssertionError(line)
            if line==READY:ready=True
            if line.startswith("PF324_GUEST_X11_OBSERVATION="):
                m=re.search(r" green=(\d+) red=(\d+) ",line)
                if m:
                    if int(m[1])>100:green_obs=True
                    if int(m[2])>100:red_obs=True
            if stage==0 and ready and green_obs and line.startswith("PF325_GUEST_FRAME_END="):
                send("PF326_CAP=1");stage=1
            if stage==5 and red_obs and line.startswith("PF325_GUEST_FRAME_END="):
                send("PF326_CAP=4096");stage=6
            if line.startswith("PF326_GUEST_LIVE_FRAME_BEGIN="):
                assert frame is None
                frame=Frame(line)
            elif line.startswith("PF326_GUEST_LIVE_FRAME_ROW="):
                assert frame is not None
                frame.row(line)
            elif line.startswith("PF326_GUEST_LIVE_FRAME_END="):
                assert frame is not None
                seq,data=frame.finish(line);frame=None
                g,r,center=colours(data)
                if stage==1:
                    assert seq==1 and g>1000 and r<100,(seq,g,r)
                    stage=2;send_invalid_batch()
                elif stage==3:
                    assert seq==513 and g>1000 and r<100,(seq,g,r)
                    x,y=center;send(f"PF326_TAP=514:{x}:{y}");stage=4
                elif stage==6:
                    assert seq==4096 and r>1000 and g<100,(seq,g,r)
                    send("PF326_TAP=4097:128:72");stage=7
                else:raise AssertionError("unexpected frame")
            elif line.startswith("PF326_GUEST_LIVE_REJECT="):
                n=int(line.split("=")[-1])
                if stage==2:
                    assert n==rejects+2,(n,rejects)
                    rejects+=1
                    if n==512:
                        assert rejects==511
                        send("PF326_CAP=513");stage=3
                    elif n==batch_end:send_invalid_batch()
                elif stage==7:
                    assert n==4097
                    stage=8;send_duplicate_batch()
                elif stage==8:
                    assert n==4096
                    duplicate_rejects+=1
                    assert duplicate_rejects<=duplicate_sent
                    if duplicate_rejects==duplicate_sent and duplicate_sent<LIMIT-516:send_duplicate_batch()
                else:raise AssertionError(line)
            elif line.startswith("PF326_GUEST_LIVE_TAP=514 "):
                assert stage==4;stage=5
            elif line=="PF326_GUEST_LIVE_EXHAUSTED=4096":
                assert stage==8 and duplicate_rejects==LIMIT-516,duplicate_rejects
                stage=9
            elif line.startswith("PF326_GUEST_LIVE_UNAVAILABLE="):
                raise AssertionError(line)
        assert stage==9 and ready and frame is None,stage
        assert p.wait(timeout=30)==0
    finally:
        if p.poll() is None:p.kill();p.wait()
        thread.join(timeout=5)
        p.stdin.close()
    print("PF330A_HOST_SERIAL_4096_ATTEMPT_BOUND_AND_POST_512_CLICK_OK")
if __name__=="__main__":main(sys.argv[1],sys.argv[2:])
