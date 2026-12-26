#!/usr/bin/env python3
"""PF416 batch evidence inventory, never approves an APK."""
import pathlib,sys,json,hashlib,difflib,re
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf360-unified-graphics"))
from repack_unsigned360 import Mapping,normalized_width,exact_debug_remap,methods_delta,field_lines,class_map
from dex_relocation416 import prove
base,shell,work,evidence,oldsrc,newsrc=map(pathlib.Path,sys.argv[1:7]);baksmali=sys.argv[7]
a_dir=work/"old-dex";b_dir=work/"new-dex"
if baksmali=="retained":
    def retained(d):
        result={}
        for p in d.glob("*.smali/**/*.smali"):
            key=p.relative_to(d).as_posix().split("/",1)[1]
            assert key not in result,key
            result[key]=p
        assert len(result)>9000,len(result)
        return result
    a=retained(a_dir);b=retained(b_dir)
else:
    a_dir.mkdir();b_dir.mkdir()
    a=class_map(base,a_dir,baksmali);b=class_map(shell,b_dir,baksmali)
common=sorted({p.name for p in oldsrc.glob("*.kt")} & {p.name for p in newsrc.glob("*.kt")})
assert {"MainActivity.kt","GameLibrary301.kt","FixedSession315.kt","SelectedDesktopSession395.kt","DirectChoiceStyle394.kt"}<=set(common)
maps={name:Mapping((oldsrc/name).read_text(),(newsrc/name).read_text()) for name in common}
maps['ApprovedUpdates.kt']=maps['UpdateCenterActivity.kt']
cm,mm,remap,relocation=prove(a,b,maps,normalized_width,evidence,strict=False)
aa=set(a)-set(cm);bb=set(b)-set(cm.values())
added=sorted(bb-aa);removed=sorted(aa-bb)
changed=sorted(n for n in aa&bb if a[n].read_bytes()!=b[n].read_bytes() or remap(n,a[n].read_text())!=b[n].read_text())
result={"old_classes":len(a),"new_classes":len(b),"exact_relocated_classes":len(cm),"mapped_methods":len(mm),"relocation_failures":relocation["failures"],"unchanged_semantic":[],"exact_debug_remaps":[],"residual":{}}
delta=evidence/"class-diffs";delta.mkdir()
for n in added+removed+changed:
    ox=a[n].read_text() if n in aa else "";x=remap(n,ox) if ox else "";y=b[n].read_text() if n in bb else ""
    if x and y and normalized_width(x)==normalized_width(y):
        result["unchanged_semantic"].append(n);continue
    if x and y and exact_debug_remap(x,y,maps):
        result["exact_debug_remaps"].append(n);continue
    key=hashlib.sha256(n.encode()).hexdigest()[:16]
    diff="".join(difflib.unified_diff(x.splitlines(keepends=True),y.splitlines(keepends=True),fromfile="PF395-remapped/"+n,tofile="PF416/"+n))
    (delta/(key+".diff")).write_text(diff)
    (delta/(key+".old")).write_text(x);(delta/(key+".new")).write_text(y)
    rec={"key":key,"old_sha256":hashlib.sha256(x.encode()).hexdigest(),"new_sha256":hashlib.sha256(y.encode()).hexdigest(),"methods":methods_delta(x,y),"fields":sorted(field_lines(x)^field_lines(y))}
    result["residual"][n]=rec
    print("PF416_RESIDUAL_CLASS",n,json.dumps(rec,sort_keys=True))
(evidence/"dex-inventory.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
print("PF416_BATCH_DEX_INVENTORY_NOT_APPROVAL",{k:len(v) if isinstance(v,(list,dict)) else v for k,v in result.items()})
