#!/usr/bin/env python3
"""PF443 sign-stage verification of exact unsigned and final signed entry sets.
Signing never compiles or modifies retained contents; only version443/code/one UI kernel and optimized capsule were reviewed."""
import hashlib,json,pathlib,re,struct,sys,zipfile
p=pathlib.Path(sys.argv[1]);mode=sys.argv[2];assert mode in ("unsigned","signed")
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
assert len(old)==560 and candidate==json.loads((p/"proof/all-entry-pins.json").read_text())
UI="assets/flutter_assets/kernel_blob.bin"
noncode=lambda n:n not in ("AndroidManifest.xml",UI) and not re.fullmatch(r"classes(?:[0-9]+)?\.dex",n)
retain={n for n in old if noncode(n)}
code=json.loads((p/"proof/code-entry-pins.json").read_text())
ui=json.loads((p/"proof/ui-entry-pins.json").read_text());assert set(ui)=={UI}
pin=ui[UI];assert old[UI]["sha256"]==pin["old_sha256"]
code[UI]={"bytes":pin["new_bytes"],"sha256":pin["new_sha256"],"compression":pin["new_compression"]}
assert len(retain)==552 and set(code)=={n for n in candidate if not noncode(n)}
ADDS={"assets/library443/optimized-screen.bin":(30631,"b15380d4d3ec7b53fe8012df756baeb5c6164169fb2b7bd347ecc96c9f7ef81a")}
assert not set(ADDS)&set(old) and set(candidate)==retain|set(code)|set(ADDS)
for n,(size,digest) in ADDS.items():assert candidate[n]['bytes']==size and candidate[n]['sha256']==digest,n
assert all(old[n]==candidate[n] for n in retain)
assert all(candidate[n]==v for n,v in code.items())
assert sum(n.startswith("lib/") for n in retain)==62 and sum(n.startswith("assets/flutter_assets/") for n in retain)==11
assert sum(n=="resources.arsc" or n.startswith("res/") for n in retain)==58
assert candidate["assets/library355/trusted-direct.bin"]==old["assets/library355/trusted-direct.bin"]
assert candidate["assets/library416/live-screen-delta.bin"]==old["assets/library416/live-screen-delta.bin"]
assert candidate["assets/library421/production-screen-delta.bin"]==old["assets/library421/production-screen-delta.bin"]
assert candidate["assets/library425/production-screen-delta.bin"]==old["assets/library425/production-screen-delta.bin"]
r=json.loads((p/"proof/retained-payload-proof.json").read_text())
assert r["retained_noncode"]==552 and r["protected"]==307 and r["native"]==62 and r["flutter"]==11 and r["resources"]==58 and r["retained_compressed_streams"]==552
assert r["code_entries"]==len(code) and r["additive_assets"]=={n:{"bytes":size,"sha256":sha} for n,(size,sha) in ADDS.items()}
if mode=="signed":
    signed=p/"quarantine/PF443-SIGNED-DO-NOT-INSTALL.apk";assert records(signed)==candidate
    assert raw(signed)==raw(p/"unsigned.apk"),"signing changed compressed entry payload"
    (p/"evidence/all-entry-pins.json").write_text(json.dumps(candidate,indent=2,sort_keys=True)+"\n")
print("PF443_"+mode.upper()+"_EXACT_RETAINED_552_PLUS_REVIEWED_CODE_ONE_UI_KERNEL_ONE_OPTIMIZED_ASSET_OK",len(candidate))

