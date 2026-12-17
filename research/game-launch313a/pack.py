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
        items.append({'path':p.relative_to(files).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest()})
assert 1 <= len(items) <= 10000 and entry in {x['path'] for x in items}
(stage/'manifest.json').write_text(json.dumps({'schema':1,'entry':entry,'architecture':'x86_64','executed':False,'executionAuthorized':False,'cpu':int(cpu),'ramMiB':int(ram),'resolution':res,'files':items,'bytes':sum(x['bytes'] for x in items)}))
print(write_disk(stage,work/'game.raw',work/'expected.sha256'))
assert 67108864 <= (work/'game.raw').stat().st_size <= 268435456
