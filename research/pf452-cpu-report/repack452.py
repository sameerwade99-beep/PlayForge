#!/usr/bin/env python3
"""PF452 retain PF451 exact payload including fixed PF444 PE; replace only reviewed DEX+manifest."""
import pathlib,sys,zipfile,hashlib,copy,shutil,json,re,struct,subprocess
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf356-socket-wait"))
from repack_unsigned356 import records,sha,item,dex,signer_meta,protected,manifest_tree
def pins(z):
    out={}
    for n in records(z):
        size,digest,compression=item(z,n);out[n]={"bytes":size,"sha256":digest,"compression":compression}
    return out
def compressed_sha(z,n):
    i=z.getinfo(n);f=z.fp;f.seek(i.header_offset);h=f.read(30)
    assert len(h)==30 and h[:4]==b"PK\x03\x04",n
    name,extra=struct.unpack_from("<HH",h,26);f.seek(i.header_offset+30+name+extra)
    digest=hashlib.sha256();left=i.compress_size
    while left:
        data=f.read(min(left,1048576));assert data,n;digest.update(data);left-=len(data)
    return digest.hexdigest()
def verify_manifest(base,shell,aapt2,evidence):
    old,new=manifest_tree(base,aapt2),manifest_tree(shell,aapt2)
    def scrub(text,v):
        rows=[re.sub(r' \(line=[0-9]+\)$','',x) for x in text.splitlines()]
        idx=[i for i,l in enumerate(rows) if re.search(r'A:\s+(?:android:|http://schemas\.android\.com/apk/res/android:)versionCode\(0x0101021b\)=',l)]
        assert len(idx)==1 and re.search(r'(?:0x'+format(v,'x')+r'|\b'+str(v)+r')\s*$',rows[idx[0]])
        rows[idx[0]]=re.sub(r'(?:0x'+format(v,'x')+r'|\b'+str(v)+r')\s*$','<VERSION>',rows[idx[0]])
        return rows
    assert scrub(old,451)==scrub(new,452),"Only versionCode may change in manifest"
    (evidence/'old-manifest.txt').write_text(old);(evidence/'new-manifest.txt').write_text(new)
ADDS={"lib/arm64-v8a/libplayforge_memory_policy444.so":(10856,"5ebabc75f3f19a91a46d90e8e300938cd41ae77855c278858aabf144405c720e"),"assets/diagnostic/memory-policy444.sha256":(65,"4d169f87acce5d9f180130d35b9f0598593b44e2ef09271619662677d9bfcfaf")}
ASSET='assets/library451/PF444-CPU.exe'
ASSET_PIN=(252082,'00d04c9f5d885243c122b0425cf053f26e8416acab8720dbcf8ba346369188d7',8)
def changed(n):return dex(n) or n=="AndroidManifest.xml"
def exact_sets(a,s,oldproof,codeproof):
    ar,sr=records(a),records(s)
    old=json.loads(oldproof.read_text());assert pins(a)==old
    retain={n for n in ar if not changed(n) and not signer_meta(n)}
    assert len(retain)==557 and len(ar)==564
    assert len({n for n in ar if changed(n)})==7
    # Actual reviewed inventory/compiled shell must supply exact DEX+manifest names and bytes, no inferred count.
    code=json.loads(codeproof.read_text())
    assert set(code)=={n for n in sr if changed(n)}
    assert set(code)=={"AndroidManifest.xml"}|{"classes"+("" if n==1 else str(n))+".dex" for n in range(1,len(code))}
    for n,v in code.items():
        size,digest,compression=item(s,n);assert v=={"bytes":size,"sha256":digest,"compression":compression},n
    assert set(ADDS)<=set(ar) and set(ADDS)<=set(sr)
    add=json.loads((codeproof.parent/"retained-helper-pins.json").read_text());assert set(add)==set(ADDS)
    for n,pin in ADDS.items():
        assert item(s,n)[0:2]==pin and item(a,n)==item(s,n),n
        size,digest,compression=item(s,n);assert add[n]=={"bytes":size,"sha256":digest,"compression":compression},n
    assert ASSET in ar and ASSET in sr and item(a,ASSET)==item(s,ASSET)==ASSET_PIN
    fixture=json.loads((codeproof.parent/'retained-fixture451-pin.json').read_text());assert fixture=={ASSET:{'bytes':ASSET_PIN[0],'sha256':ASSET_PIN[1],'compression':ASSET_PIN[2]}}
    return retain,set(code)
def verify(base,candidate,shell,evidence,oldproof,codeproof):
    with zipfile.ZipFile(base) as a,zipfile.ZipFile(candidate) as b,zipfile.ZipFile(shell) as s:
        retain,code=exact_sets(a,s,oldproof,codeproof);br=records(b)
        assert set(br)==retain|code
        assert item(a,ASSET)==item(b,ASSET)==item(s,ASSET)==ASSET_PIN
        for n,pin in ADDS.items():assert item(b,n)==item(s,n) and item(b,n)[0:2]==pin,n
        for n in retain:
            assert item(a,n)==item(b,n),n
            assert compressed_sha(a,n)==compressed_sha(b,n),("Retained compressed stream changed",n)
        for n in code:assert item(s,n)==item(b,n),n
        r={"retained_noncode":len(retain),"protected":sum(protected(n) for n in retain),"native":sum(n.startswith("lib/") for n in retain),"flutter":sum(n.startswith("assets/flutter_assets/") for n in retain),"resources":sum(n=="resources.arsc" or n.startswith("res/") for n in retain),"code_entries":len(code),"retained_compressed_streams":len(retain),"retained_helper":{n:{"bytes":size,"sha256":sha} for n,(size,sha) in ADDS.items()},"retained_fixed_fixture":{ASSET:{"bytes":ASSET_PIN[0],"sha256":ASSET_PIN[1],"compression":ASSET_PIN[2]}}}
        assert (r["protected"],r["native"],r["flutter"],r["resources"])==(311,63,12,58),r
        assert item(a,"assets/library355/trusted-direct.bin")==item(b,"assets/library355/trusted-direct.bin")
        assert item(a,"assets/library416/live-screen-delta.bin")==item(b,"assets/library416/live-screen-delta.bin")
        assert item(a,"assets/library421/production-screen-delta.bin")==item(b,"assets/library421/production-screen-delta.bin")
        assert item(a,"assets/library425/production-screen-delta.bin")==item(b,"assets/library425/production-screen-delta.bin")
        (evidence/"all-entry-pins.json").write_text(json.dumps(pins(b),indent=2,sort_keys=True)+"\n")
        (evidence/"retained-payload-proof.json").write_text(json.dumps(r,indent=2)+"\n")
        print("PF452_EXACT_RETAINED_557_NONCODE_311_PROTECTED_63_NATIVE_12_FLUTTER_58_RESOURCES_NO_ADDITIONS",r)
def repack(base,shell,candidate,evidence,aapt2,oldproof,codeproof):
    verify_manifest(base,shell,aapt2,evidence)
    # Retain compressed bytes directly: copy the original signed ZIP, delete
    # only code/manifest (and any legacy signature metadata), then append
    # reviewed code only. Info-ZIP rewrites the central directory
    # and removes the old signing block, and exact raw payload checks below
    # fail closed if any retained bytes changed.
    assert not candidate.exists()
    with zipfile.ZipFile(base) as a,zipfile.ZipFile(shell) as b:
        ar,br=records(a),records(b);retain,code=exact_sets(a,b,oldproof,codeproof)
        res={n for n in ar if n=="resources.arsc" or n.startswith("res/")}
        assert res=={n for n in br if n=="resources.arsc" or n.startswith("res/")} and len(res)==58
        assert all(ar[n].file_size==br[n].file_size and sha(a,n)==sha(b,n) for n in res)
        flutter={n for n in ar if n.startswith("assets/flutter_assets/")}
        assert flutter=={n for n in br if n.startswith("assets/flutter_assets/")} and len(flutter)==12
        assert all(item(a,n)==item(b,n) for n in flutter)
        remove=sorted(set(ar)-retain);assert remove and all(changed(n) or signer_meta(n) for n in remove)
    with base.open("rb") as inp,candidate.open("xb") as dst:shutil.copyfileobj(inp,dst,1024*1024)
    subprocess.run(["zip","-qd",str(candidate)]+remove,check=True)
    with zipfile.ZipFile(candidate) as z:
        assert set(records(z))==retain
        with candidate.open("rb") as f:
            f.seek(z.start_dir-16);assert f.read(16)!=b"APK Sig Block 42","old APK signing block retained"
    with zipfile.ZipFile(shell) as b,zipfile.ZipFile(candidate,"a",allowZip64=True) as out:
        for n in sorted(code):
            i=copy.copy(b.getinfo(n));i.extra=b"";i.flag_bits=0;i._compresslevel=1
            with b.open(n) as inp,out.open(i,"w") as dst:shutil.copyfileobj(inp,dst,1024*1024)
    verify(base,candidate,shell,evidence,oldproof,codeproof)
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="repack":
        base,shell,candidate,evidence=map(pathlib.Path,sys.argv[2:6])
        aapt2=sys.argv[6];oldproof,codeproof=map(pathlib.Path,sys.argv[7:9])
        repack(base,shell,candidate,evidence,aapt2,oldproof,codeproof)
    elif mode=="verify":
        base,candidate,shell,evidence,oldproof,codeproof=map(pathlib.Path,sys.argv[2:8])
        verify(base,candidate,shell,evidence,oldproof,codeproof)
    else:raise ValueError(mode)

