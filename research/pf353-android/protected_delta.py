"""PF353 additive protection: authenticate each exact addition before any historical comparison."""
import hashlib,json,pathlib,re,sys,zipfile
PINS={
 "lib/arm64-v8a/libplayforge_qemu_game353.so":(68308488,"812dfb56efbd876f5ca95b971557013a7bc0209c60805369ec7a57b7d737520f"),
 "assets/library353/trusted.bin":(36460106,"b14ac2dac55ebc15600dcc92ffd21cdec646f1427775c76d3b2ea5e9c9acaa29"),
 "assets/library353/fixture.exe":(486518,"a403a98dd6d9f228f515af072b4984c5c937ed3fdedcd15ae37c418e4419e915"),
}
OLD_HASHES=("fd65615d57da7798d389116176eeb99787cdb7054163324f3e07ba383849b5aa","71d5799bd9eeafa7305f54be324062695b31fabad53645e073446ecdd87726a8")
TAGS=("PY308","PY313","PY314","PY315","PY322","PY323","PY324","PY325","PY328","PY329","PY330","PY331","PY334","PY335")
def identity(z,n):
    assert z.namelist().count(n)==1,n
    with z.open(n) as f:return z.getinfo(n).file_size,hashlib.file_digest(f,"sha256").hexdigest()
def check_additions(old,new,pins=PINS):
    assert set(pins)==set(PINS)
    assert not set(pins)&set(old.namelist())
    for n,pin in pins.items():assert identity(new,n)==pin,n
    return set(pins)
def protected(z):
    return {n for n in z.namelist() if n.startswith(("assets/diagnostic/","assets/library","assets/licenses/","assets/pf343/","lib/arm64-v8a/")) and not n.endswith("/") and n!="lib/arm64-v8a/libapp.so"}
def direct(old,new,pins=PINS):
    a,b=protected(old),protected(new)
    additions=check_additions(old,new,pins)
    assert b-a==additions and not a-b,(a-b,b-a)
    for n in sorted(a):assert identity(old,n)==identity(new,n),n
    return {"baseline":"PF352 signed APK","candidate":"PF353 signed APK","unchanged_protected_count":len(a),"exact_additions":{n:{"bytes":v[0],"sha256":v[1]} for n,v in pins.items()}}
def trim_historical(body,pins=PINS):
    assert "def protected(z):" in body
    assert "protected(new)" in body
    # Each historical comparison receives only an authenticated, exact additive delta.
    m=re.search(r'(?m)^(    )assert .*protected\(new\)',body);assert m
    code="    pf353_additions="+repr(pins)+"\n"
    code+="    assert not set(pf353_additions)&set(old.namelist())\n"
    code+="    for p53, v53 in pf353_additions.items():\n        assert new.namelist().count(p53)==1,p53\n        with new.open(p53) as f53: assert (new.getinfo(p53).file_size,__import__('hashlib').file_digest(f53,'sha256').hexdigest())==v53,p53\n"
    # No old loop or original pin removed; subtract additions only from new protected set.
    body=body[:m.start()]+code+body[m.start():]
    body=body.replace("protected(new)","(protected(new)-set(pf353_additions))")
    compile(body,"historical","exec")
    return body
def heredocs(shell,tags,pins=PINS):
    count=0
    for tag in tags:
        rx=re.compile(r"(<<'"+tag+r"'\n)(.*?)(\n"+tag+r"\n)",re.S)
        matches=list(rx.finditer(shell));assert len(matches)==1,tag
        m=matches[0];shell=shell[:m.start(2)]+trim_historical(m.group(2),pins)+shell[m.end(2):];count+=1
    assert count==len(tags)
    return shell
def patch_finish(f,a):
    assert tuple(hashlib.sha256(x).hexdigest() for x in (f,a))==OLD_HASHES
    return heredocs(f.decode(),TAGS),heredocs(a.decode(),("PY",))
def patch_pf349(script,pins=PINS):
    old="    a,b=protected(old),protected(new)\n"
    assert script.count(old)==1
    # Exact original PF349→PF352 change pins remain mandatory.
    new="    additions="+repr(pins)+"\n    assert not set(additions)&set(old.namelist())\n    for n,pin in additions.items():assert identity(new,n)==pin,n\n    a,b=protected(old),protected(new)-set(additions)\n"
    script=script.replace(old,new)
    compile(script,"pf349","exec")
    return script
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="patch":
        f,a,p=map(pathlib.Path,sys.argv[2:5])
        ff,aa=patch_finish(f.read_bytes(),a.read_bytes())
        f.write_text(ff);a.write_text(aa);p.write_text(patch_pf349(p.read_text()))
        print("PF353_HISTORICAL_15_FINISH_AND_PF349_EXACT_ADDITIONS_PATCHED")
    elif mode=="direct":
        old,new,out=map(pathlib.Path,sys.argv[2:5])
        with zipfile.ZipFile(old) as a,zipfile.ZipFile(new) as b: report=direct(a,b)
        out.write_text(json.dumps(report,indent=2)+"\n")
        print("PF353_EXACT_DIRECT_SIGNED_PF352_ADDITIVE_PROTECTED_DELTA_OK",json.dumps(report,sort_keys=True))
    else: raise ValueError(mode)
