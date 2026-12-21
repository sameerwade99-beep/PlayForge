"""Verify live response bytes, ordering, and an application-owned click write."""
from pathlib import Path
import re,sys,subprocess
W,H=256,144
LIMIT=4096
READY='PF326_GUEST_LIVE_READY=256x144 xtest=1 limit=4096'
BEGIN=re.compile(r"PF326_GUEST_LIVE_FRAME_BEGIN=(\d+) size=256x144 format=rgb565le fnv64=([a-f0-9]{16})")
ROW=re.compile(r"PF326_GUEST_LIVE_FRAME_ROW=(\d+):(\d+):([a-f0-9]{1024})")
END=re.compile(r"PF326_GUEST_LIVE_FRAME_END=(\d+) fnv64=([a-f0-9]{16})")
def fnv(data):
    h=14695981039346656037
    for b in data:h=((h^b)*1099511628211)&0xffffffffffffffff
    return f"{h:016x}"
class Frame:
    def __init__(self,line):
        m=BEGIN.fullmatch(line);assert m,line
        self.seq=int(m[1]);self.digest=m[2];self.rows=[]
    def row(self,line):
        m=ROW.fullmatch(line)
        assert m and int(m[1])==self.seq and int(m[2])==len(self.rows)<H,line[:100]
        self.rows.append(bytes.fromhex(m[3]))
    def finish(self,line):
        m=END.fullmatch(line);assert m and int(m[1])==self.seq and m[2]==self.digest and len(self.rows)==H
        data=b"".join(self.rows)
        assert len(data)==W*H*2 and fnv(data)==self.digest
        return self.seq,data
def colours(data):
    green=[];red=0
    for n in range(W*H):
        v=int.from_bytes(data[2*n:2*n+2],"little")
        r=(v>>11)&31;g=(v>>5)&63;b=v&31
        if g>50 and r<8 and b<8:green.append((n%W,n//W))
        if r>25 and g<15 and b<8:red+=1
    center=(0,0)
    if green:
        x=sum(p[0] for p in green)//len(green);y=sum(p[1] for p in green)//len(green)
        center=min(green,key=lambda p:(p[0]-x)**2+(p[1]-y)**2)
    return len(green),red,center
def ppm(data):
    result=bytearray()
    for i in range(0,len(data),2):
        v=int.from_bytes(data[i:i+2],"little")
        result.extend((((v>>11)&31)*255//31,((v>>5)&63)*255//63,(v&31)*255//31))
    return b"P6\n256 144\n255\n"+result
def parse(lines):
    states=[];frames=[];active=None
    for line in lines:
        if not line.startswith("PF326_GUEST_LIVE_"):continue
        if line.startswith("PF326_GUEST_LIVE_FRAME_BEGIN="):
            assert active is None
            active=Frame(line)
        elif line.startswith("PF326_GUEST_LIVE_FRAME_ROW="):
            assert active is not None
            active.row(line)
        elif line.startswith("PF326_GUEST_LIVE_FRAME_END="):
            assert active is not None
            seq,data=active.finish(line);active=None
            frames.append((seq,data));states.append(f"frame{seq}")
        elif line==READY:states.append("ready")
        elif line.startswith("PF326_GUEST_LIVE_REJECT="):
            n=int(line.split("=")[-1]);states.append(f"reject{n}")
        elif re.fullmatch(r"PF326_GUEST_LIVE_TAP=514 x=\d+ y=\d+",line):
            x,y=map(int,re.findall(r"\d+",line)[-2:]);assert 0<=x<W and 0<=y<H
            assert len(frames)==2 and (x,y)==colours(frames[1][1])[2]
            states.append("tap514")
        elif line=="PF326_GUEST_LIVE_EXHAUSTED=4096":states.append("exhausted")
        elif line=="PF326_GUEST_LIVE_STOPPED":states.append("stop")
        elif line=="PF326_GUEST_LIVE_PROBE_STAGED":pass
        else:raise AssertionError(line)
    assert active is None
    expected=["ready","frame1"]+[f"reject{i}" for i in range(2,513)]+["frame513","tap514","frame4096","reject4097"]+["reject4096"]*(LIMIT-516)+["exhausted","stop"]
    assert states==expected,(len(states),len(expected),states[:6],states[-6:])
    assert [seq for seq,_ in frames]==[1,513,4096]
    assert colours(frames[0][1])[0]>1000 and colours(frames[1][1])[0]>1000 and colours(frames[2][1])[1]>1000
    return frames

def selftest():
    def mock(seq,data):
        h=fnv(data)
        return [f"PF326_GUEST_LIVE_FRAME_BEGIN={seq} size=256x144 format=rgb565le fnv64={h}"]+[f"PF326_GUEST_LIVE_FRAME_ROW={seq}:{i}:"+data[i*W*2:(i+1)*W*2].hex() for i in range(H)]+[f"PF326_GUEST_LIVE_FRAME_END={seq} fnv64={h}"]
    g=bytes.fromhex("e007")*(W*H);r=bytes.fromhex("00f8")*(W*H)
    x,y=colours(g)[2]
    lines=[READY]+mock(1,g)+[f"PF326_GUEST_LIVE_REJECT={i}" for i in range(2,513)]+mock(513,g)+[f"PF326_GUEST_LIVE_TAP=514 x={x} y={y}"]+mock(4096,r)+["PF326_GUEST_LIVE_REJECT=4097"]+["PF326_GUEST_LIVE_REJECT=4096"]*(LIMIT-516)+["PF326_GUEST_LIVE_EXHAUSTED=4096","PF326_GUEST_LIVE_STOPPED"]
    assert parse(lines)==[(1,g),(513,g),(4096,r)]
    for bad in (lines[:5]+lines[6:],lines[:2]+lines[1:],lines[:-1],lines[:-3]+lines[-2:],lines[:3]+[lines[3][:-1]+"8"]+lines[4:]):
        try:parse(bad)
        except AssertionError:continue
        raise AssertionError("bad stream accepted")
    print("PF330A_LIVE_PARSER_NEGATIVE_CONTROLS_OK")
def main(root):
    selftest()
    subprocess.run([sys.executable,"research/game-launch325a/verify.py",str(root)],check=True)
    for label in ("root","nested","tampered"):
        lines=(root/(label+".log")).read_text(errors="replace").splitlines()
        assert not any(l.startswith("PF326_GUEST_LIVE_") and l!="PF326_GUEST_LIVE_PROBE_STAGED" for l in lines),label
    lines=(root/"godot.log").read_text(errors="replace").splitlines()
    frames=parse(lines)
    assert lines.index("PF315_GUEST_EXEC_BEGIN")<lines.index(READY)<lines.index("PF326_GUEST_LIVE_STOPPED")<lines.index("PF315_GUEST_PROCESS_EXIT=0")
    assert (root/"godot-click-readback.txt").read_text().strip()=="PF326_GODOT_LEFT_CLICK_RECEIVED"
    for seq,data in frames:(root/f"live-{seq}.ppm").write_bytes(ppm(data))
    print("PF330A_ACTUAL_GODOT_POST_512_CLICK_AND_4096_BOUND_OK")
if __name__=="__main__":
    if sys.argv[1]=="--selftest":selftest()
    else:main(Path(sys.argv[1]))
