#!/usr/bin/env python3
"""PF429 sign-stage verification of exact unsigned and final signed entry sets.
Signing never compiles or modifies retained contents; only version429/code/four fixed diagnostic assets were reviewed."""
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
assert len(old)==553 and candidate==json.loads((p/"proof/all-entry-pins.json").read_text())
noncode=lambda n:n!="AndroidManifest.xml" and not re.fullmatch(r"classes(?:[0-9]+)?\.dex",n)
retain={n for n in old if noncode(n)}
code=json.loads((p/"proof/code-entry-pins.json").read_text())
assert len(retain)==546 and set(code)=={n for n in candidate if not noncode(n)}
ADDS={"assets/library426/experiment-screen-delta.bin":(23218,"0c46804f26df21ca05550f6dbeba42dc3f237ce45f22e4d0642d049ef6d8ee08"),"assets/library426/fixture/DirectRead355.exe":(476671,"8f1fb8b3ae415e0a1180f8767b21508ebc209473dbe09a5e9c450da0ef2fbcc3"),"assets/library426/fixture/data/large.rpf":(2097929,"e941ad351604d942f8115f39e8c68f27fa11c5b53d40b8948bf8b9264fedafca"),"assets/library426/fixture/data/empty.rpf":(0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")}
assert not set(ADDS)&set(old) and set(candidate)==retain|set(code)|set(ADDS)
for n,(size,digest) in ADDS.items():assert candidate[n]['bytes']==size and candidate[n]['sha256']==digest,n
assert all(old[n]==candidate[n] for n in retain)
assert all(candidate[n]==v for n,v in code.items())
assert sum(n.startswith("lib/") for n in retain)==62 and sum(n.startswith("assets/flutter_assets/") for n in retain)==12
assert sum(n=="resources.arsc" or n.startswith("res/") for n in retain)==58
assert candidate["assets/library355/trusted-direct.bin"]==old["assets/library355/trusted-direct.bin"]
assert candidate["assets/library416/live-screen-delta.bin"]==old["assets/library416/live-screen-delta.bin"]
assert candidate["assets/library421/production-screen-delta.bin"]==old["assets/library421/production-screen-delta.bin"]
assert candidate["assets/library425/production-screen-delta.bin"]==old["assets/library425/production-screen-delta.bin"]
r=json.loads((p/"proof/retained-payload-proof.json").read_text())
assert r["retained_noncode"]==546 and r["protected"]==300 and r["native"]==62 and r["flutter"]==12 and r["resources"]==58 and r["retained_compressed_streams"]==546
assert r["code_entries"]==len(code) and r["additive_assets"]=={n:{"bytes":size,"sha256":sha} for n,(size,sha) in ADDS.items()}
if mode=="signed":
    signed=p/"quarantine/PF429-SIGNED-DO-NOT-INSTALL.apk";assert records(signed)==candidate
    assert raw(signed)==raw(p/"unsigned.apk"),"signing changed compressed entry payload"
    (p/"evidence/all-entry-pins.json").write_text(json.dumps(candidate,indent=2,sort_keys=True)+"\n")
print("PF429_"+mode.upper()+"_EXACT_RETAINED_546_PLUS_REVIEWED_CODE_FOUR_EXACT_FIXED_DIAGNOSTIC_ASSETS_OK",len(candidate))
