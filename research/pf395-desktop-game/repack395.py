#!/usr/bin/env python3
"""PF395 retained payload repack only after separately reviewed exact DEX proof."""
import pathlib,sys,zipfile,hashlib,copy,shutil,json,re,subprocess
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf356-socket-wait"))
from repack_unsigned356 import records,sha,item,dex,signer_meta,protected,manifest_tree
def pins(z):
    out={}
    for n in records(z):
        size,digest,compression=item(z,n);out[n]={"bytes":size,"sha256":digest,"compression":compression}
    return out
def verify_manifest(base,shell,aapt2,evidence):
    old,new=manifest_tree(base,aapt2),manifest_tree(shell,aapt2)
    def scrub(text,v):
        rows=[re.sub(r' \(line=[0-9]+\)$','',x) for x in text.splitlines()]
        idx=[i for i,l in enumerate(rows) if re.search(r'A:\s+(?:android:|http://schemas\.android\.com/apk/res/android:)versionCode\(0x0101021b\)=',l)]
        assert len(idx)==1 and re.search(r'(?:0x'+format(v,'x')+r'|\b'+str(v)+r')\s*$',rows[idx[0]])
        rows[idx[0]]=re.sub(r'(?:0x'+format(v,'x')+r'|\b'+str(v)+r')\s*$','<VERSION>',rows[idx[0]])
        return rows
    a=scrub(old,394);b=scrub(new,395)
    assert a==b,"Only versionCode may change in manifest"
    (evidence/'old-manifest.txt').write_text(old);(evidence/'new-manifest.txt').write_text(new)
KERNEL="assets/flutter_assets/kernel_blob.bin"
def changed(n):return dex(n) or n=="AndroidManifest.xml" or n==KERNEL
def verify(base,candidate,shell,evidence,oldproof):
    with zipfile.ZipFile(base) as a,zipfile.ZipFile(candidate) as b,zipfile.ZipFile(shell) as s:
        ar,br,sr=records(a),records(b),records(s)
        old=json.loads(oldproof.read_text());assert pins(a)==old
        retain={n for n in ar if not changed(n) and not signer_meta(n)}
        code={n for n in ar if changed(n)}
        assert len(retain)==542 and len(code)==8 and set(br)==set(ar)
        assert code=={n for n in sr if changed(n)}
        assert item(a,KERNEL)!=item(b,KERNEL), "Flutter UI kernel did not change"
        assert item(s,KERNEL)==item(b,KERNEL)
        for n in retain:assert item(a,n)==item(b,n),n
        for n in code:assert item(s,n)==item(b,n),n
        r={"retained_noncode":len(retain),"protected":sum(protected(n) for n in retain),"native":sum(n.startswith("lib/") for n in retain),"flutter":sum(n.startswith("assets/flutter_assets/") for n in retain),"code_entries":len(code)}
        assert r=={"retained_noncode":542,"protected":297,"native":62,"flutter":11,"code_entries":8},r
        assert item(a,"assets/library360/trusted-graphics.bin")==item(b,"assets/library360/trusted-graphics.bin")
        (evidence/"all-entry-pins.json").write_text(json.dumps(pins(b),indent=2,sort_keys=True)+"\n")
        (evidence/"retained-payload-proof.json").write_text(json.dumps(r,indent=2)+"\n")
        print("PF395_EXACT_ALL_RETAINED_NONCODE_PROTECTED_NATIVE_FLUTTER",r)
def repack(base,shell,candidate,evidence,aapt2,oldproof):
    verify_manifest(base,shell,aapt2,evidence)
    with zipfile.ZipFile(base) as a,zipfile.ZipFile(shell) as b,zipfile.ZipFile(candidate,"w",allowZip64=True) as out:
        ar,br=records(a),records(b)
        res={n for n in ar if n=="resources.arsc" or n.startswith("res/")}
        assert res=={n for n in br if n=="resources.arsc" or n.startswith("res/")} and len(res)==58
        assert all(ar[n].file_size==br[n].file_size and sha(a,n)==sha(b,n) for n in res)
        flutter={n for n in ar if n.startswith("assets/flutter_assets/")}
        assert flutter=={n for n in br if n.startswith("assets/flutter_assets/")} and len(flutter)==12
        assert all(item(a,n)==item(b,n) for n in flutter-{KERNEL})
        for src,names in ((a,[n for n in ar if not changed(n) and not signer_meta(n)]),(b,sorted(n for n in br if changed(n)))):
            for n in names:
                i=copy.copy(src.getinfo(n));i.extra=b"";i.flag_bits=0;i._compresslevel=1
                with src.open(n) as inp,out.open(i,"w") as dst:shutil.copyfileobj(inp,dst,1024*1024)
    verify(base,candidate,shell,evidence,oldproof)
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="repack":repack(*map(pathlib.Path,sys.argv[2:6]),sys.argv[6],pathlib.Path(sys.argv[7]))
    elif mode=="verify":verify(*map(pathlib.Path,sys.argv[2:7]))
    else:raise ValueError(mode)
