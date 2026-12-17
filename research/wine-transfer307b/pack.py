import hashlib
import json
from pathlib import Path
import sys
import tarfile
from transfer307 import write_disk

root = Path(sys.argv[1])
stage = root / 'snapshot'
files = stage / 'files'
items = []
for p in sorted(files.iterdir()):
    assert p.is_file() and not p.is_symlink()
    items.append({'path': p.name, 'bytes': p.stat().st_size, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()})
assert {x['path'] for x in items} == {'Game Probe.exe', 'pf307.dll', 'asset.dat'}
manifest = {'schema': 1, 'entry': 'Game Probe.exe', 'architecture': 'x86_64', 'executed': False,
            'executionAuthorized': False, 'cpu': 8, 'ramMiB': 3072, 'resolution': '1280x720',
            'files': items, 'bytes': sum(x['bytes'] for x in items)}
(stage/'manifest.json').write_text(json.dumps(manifest))
disk = root/'game.raw'
print(write_disk(stage, disk, root/'expected.sha256'))
bad = root/'tampered.raw'
bad.write_bytes(disk.read_bytes())
with tarfile.open(disk) as archive:
    offset = archive.getmember('asset.dat').offset_data
with bad.open('r+b') as out:
    out.seek(offset)
    b = out.read(1)
    out.seek(offset)
    out.write(bytes([b[0] ^ 1]))
