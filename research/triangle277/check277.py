import base64
import subprocess
from pathlib import Path
import sys

raw = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else bytes(range(256))*2048
assert len(raw) == 524288
wire = subprocess.check_output(['sh','-c','base64 -w 76 && echo PF272_RGBA_END && times'],input=raw)
body, stats = wire.split(b'PF272_RGBA_END\n')
assert body == base64.encodebytes(raw)
assert len(stats.splitlines()) == 2
assert base64.b64decode(body) == raw
for pitch in (256, 260, 512):
    for offset in range(0,len(raw),16384):
        frame = raw[offset:offset+16384]
        padded = b''.join(frame[i:i+256].ljust(pitch,b'X') for i in range(0,16384,256))
        assert b''.join(padded[y*pitch:y*pitch+256] for y in range(64)) == frame
print('277 reference: packed/padded layout and encoder payload verified')
