"""Assemble a fixed offline guest delta. Never mount or start a guest during assembly."""
from pathlib import Path
import hashlib, gzip, json, subprocess, sys, zipfile

HERE = Path(__file__).resolve().parent
PINS = {
    "pf255.zip": "474b290cc83a979de8b99b9f6a88499463ce8fdc4df968f907e1ab23a4fb4993",
    "pf4restricted.zip": "eeefe81eb4c245f146ac9035d2cb9b33ef124976a9f322d00e2c0eacf5ea47d0",
    "pf4fxc.zip": "f4e465cb949b7cafeba9d5ba2cc99ef99d8f65db0b843d613478880f5db5587c",
}
REFERENCE = "1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634"
PREFIX = "pf-overlay/pf-7zip/"

def sha(b):
    return hashlib.sha256(b).hexdigest()

def checked(b, pin):
    if sha(b) != pin:
        raise ValueError("input digest mismatch")
    return b

def align(n):
    return (n + 3) & ~3

def parse(buf):
    offset = 0
    entries = []
    while offset < len(buf):
        header = buf[offset:offset+110]
        if header[:6] != b'070701':
            raise ValueError("unexpected archive header")
        h = [int(header[i:i+8], 16) for i in range(6, 110, 8)]
        end = offset + 110 + h[11]
        assert h[11] > 1 and buf[end-1] == 0
        name = buf[offset+110:end-1].decode()
        start = align(end)
        data = buf[start:start+h[6]]
        assert len(data) == h[6] and h[12] == 0
        entries.append((name, h, data))
        offset = align(start + h[6])
        if name == 'TRAILER!!!':
            while offset < len(buf) and buf[offset] == 0:
                offset += 1
    assert entries[-1][0] == "TRAILER!!!"
    return entries

def pack(entries):
    out = bytearray()
    for name, fields, payload in entries:
        h = fields.copy()
        h[6], h[11] = len(payload), len(name.encode())+1
        out.extend(b'070701'+''.join('%08X' % x for x in h).encode()+name.encode()+b'\0')
        out.extend(bytes(-len(out) % 4))
        out.extend(payload)
        out.extend(bytes(-len(out) % 4))
        if name == 'TRAILER!!!':
            out.extend(bytes(-len(out) % 512))
    return bytes(out)

def generate(src, dest):
    if not __debug__:
        raise RuntimeError('assertions must be enabled')
    for name, digest in PINS.items():
        checked((src/name).read_bytes(), digest)
    with zipfile.ZipFile(src/'pf255.zip') as old, zipfile.ZipFile(src/'pf4restricted.zip') as ci, zipfile.ZipFile(src/'pf4fxc.zip') as sdk:
        raw = checked(old.read("gui187-bootstrap.cpio.gz"), "39cfc0005589ead3c04a438525152b06067ee0dcf178053a4e74d30ec2c21c1e")
        ref = checked(old.read("250c-d3d11-rgba.bin"), REFERENCE)
        assert ref == ci.read("9300.rgba")
        case, = [c for c in json.loads(ci.read("report.json"))["cases"] if c["requested"] == "9300"]
        assert case['result'] == 'DRAW_MATCH' and case['draw_compilers'] == ['FXC']
        files = {"pf342.exe": checked(ci.read('probe.exe'), ci.read('probe.sha256').decode().strip()),
                 "triangle.hlsl": checked((HERE.parent/'pf341-d3d-levels/triangle.hlsl').read_bytes(), '7e4a7fa72960f009e34892b262d8e3513d82cd79f98291a9b460488436a1f3a5')}
        for kind in ('vs','ps'):
            files['fxc-'+kind+'.dxbc'] = checked(sdk.read(kind+'_4_0_level_9_3.dxbc'),case['fxc_inputs'][kind]['sha256'])
        gui = old.read("init-gui")
    original = parse(gzip.decompress(raw))
    assert [n for n,h,b in original].count('TRAILER!!!') == 2
    assert [b for n,h,b in original if n=='pf-overlay/init-gui'] == [gui]
    boot = [b for n,h,b in original if n=='init'][1]
    marker = b'pf248.dat pf249.exe; do'
    assert boot.count(marker) == 1
    boot = boot.replace(marker,b'pf248.dat pf249.exe '+b' '.join(n.encode() for n in files)+b'; do')
    begin = gui.index(b'install -o 1000', gui.index(b'echo PF250C_GLX_VIRGL_OK'))
    end = gui.index(b'run_wine /github/home/wine-wow64/bin/wineserver -w',begin)
    guest = gui[:begin] + (HERE/'draw.sh').read_bytes() + gui[end:]
    assert b'PF255B_FEATURE_10_1_CONFIRMED' not in guest and b'--draw-10-1' not in guest
    for script in (boot, guest):
        subprocess.run(['/bin/sh','-n'], input=script,check=True)
    entries = []
    ino = max(h[0] for n,h,b in original)
    for n,h,b in original:
        if n == 'init' and b.startswith(b'#!/bin/busybox') and b'pf-overlay' in b:
            b = boot
        if n == 'pf-overlay/init-gui':
            b = guest
        entries.append((n,h,b))
        if n == PREFIX+'pf249.exe':
            assert h[4] == 1
            for filename, data in files.items():
                ino += 1
                entries.append((PREFIX+filename,[ino]+h[1:],data))
    result = gzip.compress(pack(entries), compresslevel=6, mtime=0)
    decoded = parse(gzip.decompress(result))
    assert len(decoded) == len(original)+4
    assert [b for n,h,b in decoded if n=='init'] == [[b for n,h,b in original if n=='init'][0],boot]
    assert [b for n,h,b in decoded if n=='pf-overlay/init-gui'] == [guest]
    assert {n[len(PREFIX):]:b for n,h,b in decoded if n in {PREFIX+x for x in files}} == files
    untouched = lambda items: [(n,h,b) for n,h,b in items if n not in ('init','pf-overlay/init-gui') and n not in {PREFIX+x for x in files}]
    assert untouched(original) == untouched(decoded)
    dest.mkdir(parents=True,exist_ok=True)
    manifest = dict(inputs=PINS, files={n:sha(b) for n,b in files.items()}, guest_sha256=sha(result),
                    guest_bytes=len(result),reference_sha256=sha(ref),android_verified=False,feature_level="9300")
    for n,b in [('initramfs.bin',result),('init-gui',guest),('init-overlay',boot),('reference.rgba',ref)]:
        (dest/n).write_bytes(b)
    (dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(manifest))
if __name__=='__main__':
    generate(Path(sys.argv[1]),Path(sys.argv[2]))
