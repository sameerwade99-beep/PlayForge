"""Authenticate the single direct-guest asset while preserving every PF353 protected entry.
Historical PF353 script outputs must match their existing reviewed snapshots before augmenting.
"""
import hashlib,json,pathlib,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"pf353-android"))
import protected_delta as prior
NEW={"assets/library355/trusted-direct.bin":(36994324,"d7ee2d6d4b60407c6e1b81d52ade6c4070ba4946941ccd024e0456c18509f586")}
COMBINED={**prior.PINS,**NEW}

def augment(shell,verifier,previous,additional=NEW):
    assert set(additional)==set(NEW)
    combined={**prior.PINS,**additional}
    old=repr(prior.PINS);new=repr(combined)
    assert shell.count("pf353_additions="+old)==14
    assert verifier.count("pf353_additions="+old)==1
    assert previous.count("additions="+old)==1
    # Only extend the already exact mandatory pin dictionaries, never drop checks.
    a=shell.replace("pf353_additions="+old,"pf353_additions="+new)
    b=verifier.replace("pf353_additions="+old,"pf353_additions="+new)
    c=previous.replace("additions="+old,"additions="+new)
    assert a.replace(new,old)==shell and b.replace(new,old)==verifier and c.replace(new,old)==previous
    compile(c,"previous-extended","exec")
    return a,b,c

def direct(old,new,pins=NEW):
    assert set(pins)==set(NEW)
    a,b=prior.protected(old),prior.protected(new)
    assert not set(pins)&set(old.namelist())
    assert b-a==set(pins) and not a-b,(a-b,b-a)
    for n,v in pins.items(): assert prior.identity(new,n)==v,n
    for n in sorted(a): assert prior.identity(old,n)==prior.identity(new,n),n
    return {"baseline":"PF353 signed APK","candidate":"PF355 signed APK","unchanged_protected_count":len(a),"exact_additions":{n:{"bytes":v[0],"sha256":v[1]} for n,v in pins.items()}}

def main():
    mode=sys.argv[1]
    if mode=="augment":
        fs,vs,ps=map(pathlib.Path,sys.argv[2:])
        a,b,c=augment(fs.read_text(),vs.read_text(),ps.read_text())
        fs.write_text(a);vs.write_text(b);ps.write_text(c)
        print("PF355_ALL_15_HISTORICAL_GATES_AND_PREDECESSOR_EXTENDED_EXACT_PIN")
    elif mode=="direct":
        p,q,out=map(pathlib.Path,sys.argv[2:])
        with zipfile.ZipFile(p) as old,zipfile.ZipFile(q) as new:r=direct(old,new)
        assert r["unchanged_protected_count"]==295
        out.write_text(json.dumps(r,indent=2)+"\n")
        print("PF355_PRESERVES_ALL_PF353_PROTECTED_BYTES",json.dumps(r,sort_keys=True))
    else: raise ValueError(mode)
if __name__=="__main__":main()
