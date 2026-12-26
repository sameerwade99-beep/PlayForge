#!/usr/bin/env python3
"""PF421 sign-stage verification of exact unsigned and final signed entry sets.
Signing never compiles or modifies retained contents; only version421/code/capsule were reviewed."""
import hashlib,json,pathlib,re,struct,sys,zipfile
p=pathlib.Path(sys.argv[1]);mode=sys.argv[2];assert mode in ("unsigned","signed")
ASSET="assets/library421/production-screen-delta.bin"
CAPSULE_BYTES=22818;CAPSULE_SHA="88e82e3f137aaa44cd1f4d835f3647d2fe32133340434c59287f778854905b33"
def records(path):
    with zipfile.ZipFile(path) as z:
        infos=[i for i in z.infolist() if not i.is_dir()];assert len(infos)==len({i.filename for i in infos})
        out={}
        for i in infos:
            with z.open(i) as f:h=hashlib.file_digest(f,"sha256").hexdigest()
            out[i.filename]={"bytes":i.file_size,"sha256":h,"compression":i.compress_type}
        return out
def raw(path):
    with zipfile.ZipFile(path) as z,open(path,"rb") as f:
        out={}
        for i in z.infolist():
            if i.is_dir():continue
            f.seek(i.header_offset);h=f.read(30);assert len(h)==30 and h[:4]==b"PK\x03\x04"
            n,x=struct.unpack_from("<HH",h,26);f.seek(i.header_offset+30+n+x)
            left=i.compress_size;d=hashlib.sha256()
            while left:
                b=f.read(min(1048576,left));assert b;d.update(b);left-=len(b)
            out[i.filename]=d.hexdigest()
        return out
old=json.loads((p/"oldproof/all-entry-pins.json").read_text());candidate=records(p/"unsigned.apk")
assert len(old)==551 and candidate==json.loads((p/"proof/all-entry-pins.json").read_text())
noncode=lambda n:n!="AndroidManifest.xml" and not re.fullmatch(r"classes(?:[0-9]+)?\.dex",n)
retain={n for n in old if noncode(n)}
code=json.loads((p/"proof/code-entry-pins.json").read_text())
assert len(retain)==544 and set(code)=={n for n in candidate if not noncode(n)}
assert set(candidate)==retain|set(code)|{ASSET}
assert all(old[n]==candidate[n] for n in retain)
assert all(candidate[n]==v for n,v in code.items())
assert candidate[ASSET]=={"bytes":CAPSULE_BYTES,"sha256":CAPSULE_SHA,"compression":8}
assert sum(n.startswith("lib/") for n in retain)==62 and sum(n.startswith("assets/flutter_assets/") for n in retain)==12
assert sum(n=="resources.arsc" or n.startswith("res/") for n in retain)==58
assert candidate["assets/library355/trusted-direct.bin"]==old["assets/library355/trusted-direct.bin"]
assert candidate["assets/library416/live-screen-delta.bin"]==old["assets/library416/live-screen-delta.bin"]
r=json.loads((p/"proof/retained-payload-proof.json").read_text())
assert r["retained_noncode"]==544 and r["protected"]==298 and r["native"]==62 and r["flutter"]==12 and r["resources"]==58 and r["retained_compressed_streams"]==544
assert r["code_entries"]==len(code) and r["additive_asset"]==ASSET and r["additive_bytes"]==CAPSULE_BYTES and r["additive_sha256"]==CAPSULE_SHA
if mode=="signed":
    signed=p/"quarantine/PF421-SIGNED-DO-NOT-INSTALL.apk";assert records(signed)==candidate
    assert raw(signed)==raw(p/"unsigned.apk"),"signing changed compressed entry payload"
    (p/"evidence/all-entry-pins.json").write_text(json.dumps(candidate,indent=2,sort_keys=True)+"\n")
print("PF421_"+mode.upper()+"_EXACT_RETAINED_544_PLUS_REVIEWED_CODE_AND_ONE_CAPSULE_OK",len(candidate))
