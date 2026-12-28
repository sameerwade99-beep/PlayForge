#!/usr/bin/env python3
"""PF451 sign-stage exact retained 556 old noncode plus reviewed code and single fixed PE.
Signing never compiles or modifies retained contents."""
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
assert len(old)==563 and candidate==json.loads((p/"proof/all-entry-pins.json").read_text())
noncode=lambda n:n!="AndroidManifest.xml" and not re.fullmatch(r"classes(?:[0-9]+)?\.dex",n)
retain={n for n in old if noncode(n)}
code=json.loads((p/"proof/code-entry-pins.json").read_text())
assert len(retain)==556 and set(code)=={n for n in candidate if not noncode(n)}
ADDS={"lib/arm64-v8a/libplayforge_memory_policy444.so":(10856,"5ebabc75f3f19a91a46d90e8e300938cd41ae77855c278858aabf144405c720e"),"assets/diagnostic/memory-policy444.sha256":(65,"4d169f87acce5d9f180130d35b9f0598593b44e2ef09271619662677d9bfcfaf")}
ASSET='assets/library451/PF444-CPU.exe'
fixture={ASSET:{'bytes':252082,'sha256':'00d04c9f5d885243c122b0425cf053f26e8416acab8720dbcf8ba346369188d7','compression':8}}
assert ASSET not in old and set(ADDS)<=set(old) and set(candidate)==retain|set(code)|{ASSET}
assert json.loads((p/'proof/fixture451-pin.json').read_text())==fixture and {ASSET:candidate[ASSET]}==fixture
for n,(size,digest) in ADDS.items():assert candidate[n]['bytes']==size and candidate[n]['sha256']==digest,n
assert all(old[n]==candidate[n] for n in retain)
assert json.loads((p/"proof/retained-helper-pins.json").read_text())=={n:candidate[n] for n in ADDS}
assert all(candidate[n]==v for n,v in code.items())
assert sum(n.startswith("lib/") for n in retain)==63 and sum(n.startswith("assets/flutter_assets/") for n in retain)==12
assert sum(n=="resources.arsc" or n.startswith("res/") for n in retain)==58
assert candidate["assets/library355/trusted-direct.bin"]==old["assets/library355/trusted-direct.bin"]
assert candidate["assets/library416/live-screen-delta.bin"]==old["assets/library416/live-screen-delta.bin"]
assert candidate["assets/library421/production-screen-delta.bin"]==old["assets/library421/production-screen-delta.bin"]
assert candidate["assets/library425/production-screen-delta.bin"]==old["assets/library425/production-screen-delta.bin"]
r=json.loads((p/"proof/retained-payload-proof.json").read_text())
assert r["retained_noncode"]==556 and r["protected"]==310 and r["native"]==63 and r["flutter"]==12 and r["resources"]==58 and r["retained_compressed_streams"]==556
assert r["code_entries"]==len(code) and r["retained_helper"]=={n:{"bytes":size,"sha256":sha} for n,(size,sha) in ADDS.items()}
assert r["added_fixed_fixture"]==fixture
if mode=="signed":
    signed=p/"quarantine/PF451-SIGNED-DO-NOT-INSTALL.apk";assert records(signed)==candidate
    assert raw(signed)==raw(p/"unsigned.apk"),"signing changed compressed entry payload"
    (p/"evidence/all-entry-pins.json").write_text(json.dumps(candidate,indent=2,sort_keys=True)+"\n")
print("PF451_"+mode.upper()+"_EXACT_RETAINED_556_PLUS_REVIEWED_CODE_SINGLE_FIXED_PE_OK",len(candidate))

