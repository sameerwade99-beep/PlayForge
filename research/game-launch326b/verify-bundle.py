#!/usr/bin/env python3
"""Check the exact PF320 trusted archive and retain the legacy three-script contract."""
import gzip, hashlib, re, stat, struct, sys
from pathlib import Path

root=Path(sys.argv[1])
scripts={"init","init-original","init-guest"}
supplement={"pf320-supplement.tar.gz","pf320-egl-probe","pf324-x11-probe","pf326-live-probe","pf326-libXtst.so.6"}
locations={name:root/"trusted-scripts"/name for name in scripts}
locations.update({name:root/"trusted-supplement"/name for name in supplement})
for directory,names in ((root/"trusted-scripts",scripts),(root/"trusted-supplement",supplement)):
    assert directory.is_dir() and {p.name for p in directory.iterdir()}==names,directory
    assert all(p.is_file() and not p.is_symlink() for p in directory.iterdir()),directory
archive=root/"trusted.cpio.gz"
limit=140*1024*1024
with gzip.open(archive,"rb") as f:
    blob=f.read(limit+1)
assert 0<len(blob)<=limit
pos=0
seen=set()
def aligned(n):
    return (n+3)&~3
while True:
    h=blob[pos:pos+110]
    assert len(h)==110 and h[:6]==b"070701",("newc header",pos)
    fields=[int(h[6+i*8:14+i*8],16) for i in range(13)]
    mode,size,namesize,check=fields[1],fields[6],fields[11],fields[12]
    assert 1<=namesize<=256 and check==0
    pos+=110
    raw=blob[pos:pos+namesize]
    assert len(raw)==namesize and raw[-1:]==b"\0" and b"\0" not in raw[:-1]
    name=raw[:-1].decode("ascii")
    pos=aligned(pos+namesize)
    assert pos+size<=len(blob)
    if name=="TRAILER!!!":
        assert size==0 and not any(blob[pos:]),"invalid trailer"
        break
    assert name in locations and name not in seen,(name,seen)
    assert stat.S_ISREG(mode),name
    data=blob[pos:pos+size]
    assert data==locations[name].read_bytes(),name
    seen.add(name)
    pos=aligned(pos+size)
assert seen==set(locations),seen
data=(root/"trusted-supplement/pf320-egl-probe").read_bytes()
assert data[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",data,18)[0]==62
expected=(root/"supplement.sha256").read_text().split()[0]
assert re.fullmatch(r"[0-9a-f]{64}",expected)
assert hashlib.sha256((root/"trusted-supplement/pf320-supplement.tar.gz").read_bytes()).hexdigest()==expected
probe=(root/"trusted-supplement/pf324-x11-probe").read_bytes()
assert 4096 < len(probe) < 2*1024*1024
assert probe[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",probe,18)[0]==62
assert hashlib.sha256(probe).hexdigest()==(root/"pf324-probe.sha256").read_text().split()[0]
live=(root/"trusted-supplement/pf326-live-probe").read_bytes()
assert 4096<len(live)<2*1024*1024
assert live[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",live,18)[0]==62
assert hashlib.sha256(live).hexdigest()==(root/"pf326-probe.sha256").read_text().split()[0]
assert hashlib.sha256(probe).hexdigest()=="32dbeb37f37cf5f776be8352b3527f34cfe7180f2f2da7c670d2b994134f3a62"
xtst=(root/"trusted-supplement/pf326-libXtst.so.6").read_bytes()
assert 4096<len(xtst)<2*1024*1024 and xtst[:6]==b"\x7fELF\x02\x01"
assert struct.unpack_from("<H",xtst,18)[0]==62
assert hashlib.sha256(xtst).hexdigest()==(root/"pf326b-xtst.sha256").read_text().split()[0]
package,version,arch,sha=(root/"pf326b-xtst-package.tsv").read_text().strip().split("\t")
assert package=="libxtst6" and arch=="amd64" and version and re.fullmatch(r"[0-9a-f]{64}",sha)
assert "SHA256: "+sha in (root/"pf326b-xtst-metadata.txt").read_text().splitlines()
assert (root/"pf326b-xtst-copyright.txt").stat().st_size>0
print("PF326B_TRUSTED_BOOT_AND_PROBES_EXACT_OK",hashlib.sha256(archive.read_bytes()).hexdigest())

