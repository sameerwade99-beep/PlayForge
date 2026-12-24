"""Compare signed PF348 predecessor and PF349 candidate protected APK data.
Only exact independently verified renderer and raw-GLES guest object may differ."""
import hashlib,json,sys,zipfile,pathlib
RENDERER="lib/arm64-v8a/libvirglrende256.so"
GUEST="assets/pf343/guest.bin"
PINS={
 RENDERER:((575088,"1038288c87904bb43b4acdb89862771af058f5a43190ce9fce64993413e20e43"),(576840,"83ed14aeac3afc2ed9efa248e3a70b84a9b9892f61f249f4ed7a7b9c312a22f3")),
 GUEST:((17253012,"618b327479da2448771389a2482c9ffa1240c40b97b53dd9cd5ba40cc7be5ccf"),(17255513,"97bf9bc6b7277e9ee3ca938fa13d6299bce1d05fcb5eea2241e0b494b2f261f7")),
}
def protected(z):
    return {n for n in z.namelist() if n.startswith(("assets/diagnostic/","assets/library","assets/licenses/","assets/pf343/","lib/arm64-v8a/")) and not n.endswith("/") and n!="lib/arm64-v8a/libapp.so"}
def identity(z,n):
    assert z.namelist().count(n)==1,n
    with z.open(n) as f:return z.getinfo(n).file_size,hashlib.file_digest(f,"sha256").hexdigest()
def compare(old,new,pins=PINS):
    assert __debug__
    a,b=protected(old),protected(new)
    assert a==b,(a-b,b-a)
    assert set(pins)=={RENDERER,GUEST} and set(pins)<=a
    changed={}
    for n in sorted(a):
        x,y=identity(old,n),identity(new,n)
        if n in pins:
            assert (x,y)==pins[n],(n,x,y)
            assert x!=y,n
            changed[n]={"old_bytes":x[0],"old_sha256":x[1],"new_bytes":y[0],"new_sha256":y[1]}
        else:
            assert x==y,(n,x,y)
    assert set(changed)==set(pins)
    return {"baseline":"PF348 signed APK","candidate":"PF349 signed APK","protected_count":len(a),"unchanged_protected_count":len(a)-len(changed),"exact_changes":changed,"scope":"native/diagnostic/library/license/guest protected bytes only; application code allowed to differ"}
if __name__=="__main__":
    old,new,out=map(pathlib.Path,sys.argv[1:4])
    with zipfile.ZipFile(old) as a,zipfile.ZipFile(new) as b:
        report=compare(a,b)
    out.write_text(json.dumps(report,indent=2)+"\n")
    print("PF349_EXACT_SIGNED_PREDECESSOR_PROTECTED_DELTA_OK",json.dumps(report,sort_keys=True))
