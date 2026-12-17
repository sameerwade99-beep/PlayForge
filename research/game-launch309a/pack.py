#!/usr/bin/env python3
import hashlib,json,sys
from pathlib import Path
from transfer307 import write_disk
work=Path(sys.argv[1])
entry,cpu,ram,res=sys.argv[2:]
stage=work/'snapshot'
files=stage/'files'
items=[]
for p in sorted(files.rglob('*')):
    if p.is_file():
        items.append({'path':p.relative_to(files).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
assert len(items)==3 and entry in {x['path'] for x in items}
(stage/'manifest.json').write_text(json.dumps({'schema':1,'entry':entry,'architecture':'x86_64','executed':False,'executionAuthorized':False,'cpu':int(cpu),'ramMiB':int(ram),'resolution':res,'files':items,'bytes':sum(x['bytes'] for x in items)}))
print(write_disk(stage,work/'game.raw',work/'expected.sha256'))
bad=work/'tampered.raw'
bad.write_bytes((work/'game.raw').read_bytes())
with bad.open('r+b') as f:
    f.seek(0)
    b=f.read(1)
    f.seek(0)
    f.write(bytes([b[0]^1]))
