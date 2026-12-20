#!/usr/bin/env python3
"""Decode and verify bounded private Xvfb RGB565 frames; no app log spoofing."""
from pathlib import Path
import re, subprocess, sys
W,H=128,72
BEGIN=re.compile(r"PF325_GUEST_FRAME_BEGIN=(\d+) size=128x72 format=rgb565le fnv64=([a-f0-9]{16})")
ROW=re.compile(r"PF325_GUEST_FRAME_ROW=(\d+):(\d+):([a-f0-9]{512})")
END=re.compile(r"PF325_GUEST_FRAME_END=(\d+) fnv64=([a-f0-9]{16})")
OBS=re.compile(r"PF324_GUEST_X11_OBSERVATION=(\d+) x11=ok root=\d+x\d+ children=\d+ scanned=\d+ mapped=(\d+) samples=576 fnv64=([a-f0-9]{16}) .*")
POLICY="PF325_GUEST_DIAGNOSTIC_POLICY=timeout:2400,verbose:yes,winedebug:+timestamp,+loaddll"
def fnv(data):
    h=14695981039346656037
    for b in data: h=((h^b)*1099511628211)&0xffffffffffffffff
    return f"{h:016x}"
def parse(lines):
    start=lines.index("PF315_GUEST_EXEC_BEGIN")
    stop=lines.index("PF323_GUEST_OBSERVATION_COMPLETE")
    assert start<stop
    frames=[]
    active=None
    last_obs=None
    for i,line in enumerate(lines):
        obs=OBS.fullmatch(line)
        if obs:
            assert active is None
            last_obs=obs
        elif line.startswith("PF325_GUEST_FRAME_"):
            assert start<i<stop
            b=BEGIN.fullmatch(line)
            r=ROW.fullmatch(line)
            e=END.fullmatch(line)
            if b:
                assert active is None and last_obs is not None
                seq=int(b[1])
                assert seq==int(last_obs[1]) and int(last_obs[2])>0
                assert not frames or seq>frames[-1][0]
                assert not frames or last_obs[3]!=frames[-1][2]
                assert len(frames)<4
                active=(seq,b[2],last_obs[3],[])
            elif r:
                assert active is not None
                seq,digest,root_hash,rows=active
                assert int(r[1])==seq and int(r[2])==len(rows)<H
                rows.append(bytes.fromhex(r[3]))
            elif e:
                assert active is not None
                seq,digest,root_hash,rows=active
                assert seq==int(e[1]) and digest==e[2] and len(rows)==H
                data=b"".join(rows)
                assert len(data)==W*H*2 and fnv(data)==digest
                frames.append((seq,data,root_hash))
                active=None
            else: raise AssertionError("invalid frame marker")
    assert active is None
    return frames
def ppm(data):
    out=bytearray()
    green=red=0
    for i in range(0,len(data),2):
        v=int.from_bytes(data[i:i+2],"little")
        r=((v>>11)&31)*255//31; g=((v>>5)&63)*255//63; b=(v&31)*255//31
        green+=g>200 and r<60 and b<60
        red+=r>200 and g<60 and b<60
        out.extend((r,g,b))
    return b"P6\n128 72\n255\n"+out,green,red
def selftest():
    obs="PF324_GUEST_X11_OBSERVATION=7 x11=ok root=1280x720 children=1 scanned=1 mapped=1 samples=576 fnv64=0123456789abcdef green=144 red=0"
    data=bytes.fromhex("e007")*(W*H)
    h=fnv(data)
    frame=[f"PF325_GUEST_FRAME_BEGIN=7 size=128x72 format=rgb565le fnv64={h}"]+[f"PF325_GUEST_FRAME_ROW=7:{i}:"+data[i*W*2:(i+1)*W*2].hex() for i in range(H)]+[f"PF325_GUEST_FRAME_END=7 fnv64={h}"]
    prefix=["PF315_GUEST_EXEC_BEGIN",obs]
    suffix=["PF323_GUEST_OBSERVATION_COMPLETE"]
    assert parse(prefix+frame+suffix)==[(7,data,"0123456789abcdef")]
    assert ppm(data)[1:]==(W*H,0)
    bads=[frame[:-1],frame[:3]+frame[4:],frame[:3]+[frame[2]]+frame[3:],frame[:2]+[frame[2][:-1]+"8"]+frame[3:],frame+frame,
          frame[:1]+frame[2:],["PF318_APP_LOG: "+v for v in frame]+[frame[-1]]]
    for bad in bads:
        try: parse(prefix+bad+suffix)
        except AssertionError: continue
        raise AssertionError("malformed frame accepted")
    assert not parse(prefix+["PF318_APP_LOG: "+v for v in frame]+suffix)
    print("PF325A_FRAME_PARSER_NEGATIVE_CONTROLS_OK")
def main(root):
    selftest()
    subprocess.run([sys.executable,"research/game-launch324a/verify.py",str(root)],check=True)
    for name in ("root","nested","tampered"):
        log=(root/(name+".log")).read_text(errors="replace")
        assert "PF325_GUEST_FRAME_" not in log and "PF325_GUEST_DIAGNOSTIC_POLICY=" not in log and "PF325_APP_TRACE:" not in log,name
    lines=(root/"godot.log").read_text(errors="replace").replace("\r","").splitlines()
    assert lines.count(POLICY)==1
    size=[l for l in lines if l.startswith("PF325_GUEST_TRACE_BYTES=")]
    assert len(size)==1 and 0<int(size[0].split("=")[1])<=16384
    traces=[l for l in lines if l.startswith("PF325_APP_TRACE: ")]
    assert traces and sum(len(l.encode())+1 for l in traces)<25000
    assert any(":trace:loaddll:" in l for l in traces), "Wine module trace not observed"
    frames=parse(lines)
    assert 2<=len(frames)<=4, len(frames)
    colours=[]
    for seq,data,root_hash in frames:
        out,green,red=ppm(data)
        (root/f"frame-{seq:03d}.ppm").write_bytes(out)
        colours.append((seq,green,red))
        print(f"PF325A_FRAME_DECODED seq={seq} bytes={len(data)} green={green} red={red} root={root_hash}")
    assert any(a[0]<b[0] and a[1]>100 and b[2]>100 for a in colours for b in colours),colours
    print("PF325A_X11_RGB565_GREEN_TO_RED_READBACK_OK")
    print("PF325A_EXTENDED_DIAGNOSTIC_POLICY_AND_BOUNDED_WINE_TRACE_OK")
if __name__=="__main__":
    if len(sys.argv)==2 and sys.argv[1]=="--selftest": selftest()
    else: main(Path(sys.argv[1]))
