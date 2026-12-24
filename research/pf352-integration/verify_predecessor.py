"""Compare signed PF349 predecessor and PF352 candidate protected APK data.
Only exact independently verified renderer and raw-GLES guest object may differ."""
import hashlib,json,sys,zipfile,pathlib
RENDERER="lib/arm64-v8a/libvirglrende256.so"
GUEST="assets/pf343/guest.bin"
PINS={
 RENDERER:((576840,"83ed14aeac3afc2ed9efa248e3a70b84a9b9892f61f249f4ed7a7b9c312a22f3"),(576752,"d5b633bf423e7307d546d6491b65e5bc7cb4b9f4ad63d2c304d624ec78dcdcb9")),
 GUEST:((17255513,"97bf9bc6b7277e9ee3ca938fa13d6299bce1d05fcb5eea2241e0b494b2f261f7"),(17255914,"9ea318e140274511706a9cf97145e57be2f4624a07a8adfae8c9055dd956abb0")),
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
    return {"baseline":"PF349 signed APK","candidate":"PF352 signed APK","protected_count":len(a),"unchanged_protected_count":len(a)-len(changed),"exact_changes":changed,"scope":"native/diagnostic/library/license/guest protected bytes only; application code allowed to differ"}
if __name__=="__main__":
    old,new,out=map(pathlib.Path,sys.argv[1:4])
    with zipfile.ZipFile(old) as a,zipfile.ZipFile(new) as b:
        report=compare(a,b)
    out.write_text(json.dumps(report,indent=2)+"\n")
    print("PF352_EXACT_SIGNED_PREDECESSOR_PROTECTED_DELTA_OK",json.dumps(report,sort_keys=True))
