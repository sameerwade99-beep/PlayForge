"""Actual Xvfb/XTEST and concurrent PTY proof; not Wine/Android."""
import errno, os, pathlib, pty, queue, re, subprocess, sys, threading, tty
from collections import Counter

root=pathlib.Path(sys.argv[1]).resolve()
out=pathlib.Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
live=root/"live"
fixture=root/"fixture"
probe=root/"pf324-x11-probe"
lock=root/"record.lock"; lock.touch(mode=0o600)
guest=(root/"init-guest").read_text()
match=re.search(r"(?m)^    pf336_emit\(\) \{\n.*?^    \}",guest,re.S|re.M)
assert match,"missing exact shell lock"
observer=match.group(0)+r'''
for i in $(seq "$3" "$4"); do
  value=$("$1" fixture none "$i") || exit 74
  pf336_emit printf 'PF324_GUEST_X11_OBSERVATION=%s %s\n' "$i" "$value" || exit 74
done
'''
# Each writer independently opens fd 7; keep the slave open until all finish.
master,slave=pty.openpty(); tty.setraw(slave)
lines=[]; q=queue.Queue(); errors=[]; children=[]
def read():
    data=b""
    try:
        while True:
            try: b=os.read(master,4096)
            except OSError as e:
                if e.errno==errno.EIO:break
                raise
            if not b:break
            data+=b
            while b"\n" in data:
                raw,data=data.split(b"\n",1)
                line=raw.decode("ascii")
                lines.append(line)
                if line.startswith("PF326_"):q.put(line)
        if data:raise AssertionError("unclosed record")
    except BaseException as e:errors.append(e)
    finally:q.put(None)
def expect(prefix):
    line=q.get(timeout=30)
    assert line is not None and line.startswith(prefix),(prefix,line)
    return line
def send(data):
    data=data.encode("ascii")
    while data:
        n=os.write(master,data);data=data[n:]
def observer_run(start,end):
    p=subprocess.Popen(["sh","-c",'exec 7<"$2"; '+observer,"sh",str(probe),str(lock),str(start),str(end)],stdout=slave,stderr=slave)
    children.append(p);return p
def fnv(b):
    h=14695981039346656037
    for x in b:h=((h^x)*1099511628211)&0xffffffffffffffff
    return f"{h:016x}"
def cap(seq,color):
    send(f"PF326_CAP={seq}\n")
    begin=expect(f"PF326_GUEST_LIVE_FRAME_BEGIN={seq} size=256x144 format=rgb565le fnv64=")
    h=begin.rsplit("=",1)[1]
    rows=[]
    for j in range(144):
        row=expect(f"PF326_GUEST_LIVE_FRAME_ROW={seq}:{j}:").rsplit(":",1)[1]
        assert len(row)==1024 and re.fullmatch("[0-9a-f]+",row)
        rows.append(bytes.fromhex(row))
    assert expect(f"PF326_GUEST_LIVE_FRAME_END={seq} fnv64=")==f"PF326_GUEST_LIVE_FRAME_END={seq} fnv64={h}"
    data=b"".join(rows)
    assert fnv(data)==h and data==color*256*144
p=None;thread=None
try:
    p=subprocess.Popen([str(fixture)],stdout=subprocess.PIPE,text=True)
    children.append(p)
    assert p.stdout.readline().strip()=="READY"
    h=subprocess.Popen(["sh","-c",'exec "$1" 7<"$2"',"sh",str(live),str(lock)],stdin=slave,stdout=slave,stderr=slave)
    children.append(h)
    thread=threading.Thread(target=read,daemon=True);thread.start()
    assert expect("PF326_GUEST_LIVE_READY=")=="PF326_GUEST_LIVE_READY=256x144 xtest=1 limit=4096"
    o=observer_run(0,9)
    cap(1,b"\xe0\x07")
    assert o.wait(timeout=30)==0
    send("PF326_TAP=2:128:72\n")
    assert expect("PF326_GUEST_LIVE_TAP=")=="PF326_GUEST_LIVE_TAP=2 x=128 y=72"
    assert p.stdout.readline().strip()=="TAP"
    o=observer_run(10,19)
    cap(3,b"\x00\xf8")
    assert o.wait(timeout=30)==0
    # 4093 invalid attempts must consume the remaining budget, not produce frames.
    send("invalid\n"*4093)
    for i in range(4093):
        assert expect("PF326_GUEST_LIVE_REJECT=")=="PF326_GUEST_LIVE_REJECT=syntax"
    assert expect("PF326_GUEST_LIVE_EXHAUSTED=")=="PF326_GUEST_LIVE_EXHAUSTED=4096"
    assert h.wait(timeout=30)==0
    os.close(slave);slave=-1
    thread.join(timeout=10);assert not thread.is_alive() and not errors,errors
    # Validate every observation and snapshot, rather than counting intact prefixes.
    histogram=Counter()
    obs={}
    snapshots={}
    for line in lines:
        if line.startswith("PF326_"):continue
        m=re.fullmatch(r"PF324_GUEST_X11_OBSERVATION=(\d+) x11=ok root=1280x720 children=(\d+) scanned=(\d+) mapped=(\d+) samples=576 fnv64=([0-9a-f]{16}) green=(\d+) red=(\d+) comm_matches=(\d+) comm_ticks=(\d+) tck=(\d+)",line)
        if m:
            i=int(m[1]);assert i not in obs and int(m[4])==1 and int(m[8])>=1
            color=(int(m[6]),int(m[7]));assert color==((576,0) if i<10 else (0,576))
            obs[i]=color;continue
        b=re.fullmatch(r"PF325_GUEST_FRAME_BEGIN=(\d+) size=128x72 format=rgb565le fnv64=([0-9a-f]{16})",line)
        if b:
            i=int(b[1]);assert i in obs and i not in snapshots
            snapshots[i]=[b[2],[],False];continue
        r=re.fullmatch(r"PF325_GUEST_FRAME_ROW=(\d+):(\d+):([0-9a-f]{512})",line)
        if r:
            i,j=int(r[1]),int(r[2]);s=snapshots[i];assert j==len(s[1]) and not s[2]
            s[1].append(bytes.fromhex(r[3]));continue
        e=re.fullmatch(r"PF325_GUEST_FRAME_END=(\d+) fnv64=([0-9a-f]{16})",line)
        if e:
            i=int(e[1]);s=snapshots[i];assert not s[2] and len(s[1])==72
            data=b"".join(s[1]);assert s[0]==e[2]==fnv(data)
            assert data==(b"\xe0\x07" if i<10 else b"\x00\xf8")*128*72
            s[2]=True;continue
        raise AssertionError("unexpected or interleaved record: "+line[:200])
    assert set(obs)==set(snapshots)==set(range(20))
    assert all(s[2] for s in snapshots.values())
    assert len(lines)==1+2*146+1+4093+1+20*75
    print("PF336B_XVFB_XTEST_GREEN_RED_OK")
    print("PF336B_X11_SNAPSHOTS_VERIFIED=20")
    print("PF336B_LIVE_FRAMES_VERIFIED=2")
    print("PF336B_COMMAND_BUDGET_VERIFIED=4096")
    print("PF336B_FOCUSED_NATIVE_SERIAL_ONLY_OK")
finally:
    if slave!=-1:os.close(slave)
    for child in children:
        if child.poll() is None:child.terminate()
    for child in children:
        try:child.wait(timeout=3)
        except subprocess.TimeoutExpired:child.kill();child.wait()
    if thread:thread.join(timeout=3)
    os.close(master)
    (out/"serial.log").write_text("\n".join(lines)+"\n")
