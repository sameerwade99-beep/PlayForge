#!/usr/bin/env python3
"""PF436 retained PF435 payload, exact reviewed Android DEX with every old guest asset unchanged."""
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
    assert scrub(old,438)==scrub(new,443),"Only versionCode may change in manifest"
    (evidence/'old-manifest.txt').write_text(old);(evidence/'new-manifest.txt').write_text(new)
ADDS={"assets/library443/optimized-screen.bin":(30631,"b15380d4d3ec7b53fe8012df756baeb5c6164169fb2b7bd347ecc96c9f7ef81a")}
UI="assets/flutter_assets/kernel_blob.bin"
def changed(n):return dex(n) or n=="AndroidManifest.xml" or n==UI
def exact_sets(a,s,oldproof,codeproof):
    ar,sr=records(a),records(s)
    old=json.loads(oldproof.read_text());assert pins(a)==old
    retain={n for n in ar if not changed(n) and not signer_meta(n)}
    assert len(retain)==552 and len(ar)==560
    assert len({n for n in ar if changed(n)})==8
    # Actual reviewed inventory/compiled shell must supply exact DEX+manifest names and bytes, no inferred count.
    code=json.loads(codeproof.read_text())
    assert set(code)=={n for n in sr if changed(n) and n!=UI}
    assert set(code)=={"AndroidManifest.xml"}|{"classes"+("" if n==1 else str(n))+".dex" for n in range(1,len(code))}
    ui=json.loads((codeproof.parent/"ui-entry-pins.json").read_text());assert set(ui)=={UI}
    pin=ui[UI];assert old[UI]["sha256"]==pin["old_sha256"]
    code[UI]={"bytes":pin["new_bytes"],"sha256":pin["new_sha256"],"compression":pin["new_compression"]}
    assert set(code)=={n for n in sr if changed(n)}
    for n,v in code.items():
        size,digest,compression=item(s,n);assert v=={"bytes":size,"sha256":digest,"compression":compression},n
    assert not set(ADDS)&set(ar) and set(ADDS)<=set(sr)
    for n,pin in ADDS.items():assert item(s,n)[0:2]==pin,n
    return retain,set(code)
def verify(base,candidate,shell,evidence,oldproof,codeproof):
    with zipfile.ZipFile(base) as a,zipfile.ZipFile(candidate) as b,zipfile.ZipFile(shell) as s:
        retain,code=exact_sets(a,s,oldproof,codeproof);br=records(b)
        assert set(br)==retain|code|set(ADDS)
        for n,pin in ADDS.items():assert item(b,n)==item(s,n) and item(b,n)[0:2]==pin,n
        for n in retain:
            assert item(a,n)==item(b,n),n
            assert compressed_sha(a,n)==compressed_sha(b,n),("Retained compressed stream changed",n)
        for n in code:assert item(s,n)==item(b,n),n
        r={"retained_noncode":len(retain),"protected":sum(protected(n) for n in retain),"native":sum(n.startswith("lib/") for n in retain),"flutter":sum(n.startswith("assets/flutter_assets/") for n in retain),"resources":sum(n=="resources.arsc" or n.startswith("res/") for n in retain),"code_entries":len(code),"retained_compressed_streams":len(retain),"additive_assets":{n:{"bytes":size,"sha256":sha} for n,(size,sha) in ADDS.items()}}
        assert (r["protected"],r["native"],r["flutter"],r["resources"])==(307,62,11,58),r
        assert item(a,"assets/library355/trusted-direct.bin")==item(b,"assets/library355/trusted-direct.bin")
        assert item(a,"assets/library416/live-screen-delta.bin")==item(b,"assets/library416/live-screen-delta.bin")
        assert item(a,"assets/library421/production-screen-delta.bin")==item(b,"assets/library421/production-screen-delta.bin")
        assert item(a,"assets/library425/production-screen-delta.bin")==item(b,"assets/library425/production-screen-delta.bin")
        (evidence/"all-entry-pins.json").write_text(json.dumps(pins(b),indent=2,sort_keys=True)+"\n")
        (evidence/"retained-payload-proof.json").write_text(json.dumps(r,indent=2)+"\n")
        print("PF443_EXACT_RETAINED_552_NONCODE_307_PROTECTED_62_NATIVE_11_FLUTTER_58_RESOURCES_ONE_UI_KERNEL_ONE_OPTIMIZED_ASSET",r)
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
        assert {n for n in flutter if item(a,n)!=item(b,n)}=={UI}
        remove=sorted(set(ar)-retain);assert remove and all(changed(n) or signer_meta(n) for n in remove)
    with base.open("rb") as inp,candidate.open("xb") as dst:shutil.copyfileobj(inp,dst,1024*1024)
    subprocess.run(["zip","-qd",str(candidate)]+remove,check=True)
    with zipfile.ZipFile(candidate) as z:
        assert set(records(z))==retain
        with candidate.open("rb") as f:
            f.seek(z.start_dir-16);assert f.read(16)!=b"APK Sig Block 42","old APK signing block retained"
    with zipfile.ZipFile(shell) as b,zipfile.ZipFile(candidate,"a",allowZip64=True) as out:
        for n in sorted(code|set(ADDS)):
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

