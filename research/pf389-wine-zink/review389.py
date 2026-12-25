#!/usr/bin/env python3
"""Strict PF389 retained disassembly review. No compilation, no blanket class scope."""
import pathlib,sys,json,hashlib,re,difflib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf360-unified-graphics"))
from repack_unsigned360 import Mapping,normalized_width,exact_debug_remap,methods_delta,field_lines,methods
from dex_relocation389 import prove
work,evidence,oldsrc,newsrc=map(pathlib.Path,sys.argv[1:])
def cmap(root):
    out={}
    for folder in sorted(root.glob("*.smali")):
        assert folder.is_dir()
        for p in sorted(folder.rglob("*.smali")):
            n=p.relative_to(folder).as_posix();assert n not in out;out[n]=p
    return out
a,b=cmap(work/"old-dex"),cmap(work/"new-dex")
assert len(a)==9527 and len(b)==9535
maps={n:Mapping((oldsrc/n).read_text(),(newsrc/n).read_text()) for n in ("MainActivity.kt","GameLibrary301.kt","FixedSession315.kt")}
cm,mm,remap,p=prove(a,b,maps,normalized_width,evidence,strict=True)
assert len(cm)==570 and len(mm)==1017 and p["failures"]==[]
aa=set(a)-set(cm);bb=set(b)-set(cm.values());res={};debug=[]
for n in sorted(aa|bb):
    if n in aa and n in bb and a[n].read_bytes()==b[n].read_bytes() and remap(n,a[n].read_text())==b[n].read_text():continue
    x=remap(n,a[n].read_text()) if n in aa else "";y=b[n].read_text() if n in bb else ""
    if x and y and normalized_width(x)==normalized_width(y):continue
    if x and y and exact_debug_remap(x,y,maps):debug.append(n);continue
    res[n]=(x,y)
pkg="com/playforge/playforge/"
def S(n):return pkg+n+".smali"
added=["FixedSession315$$ExternalSyntheticLambda3","GameLibrary301$$ExternalSyntheticLambda1","GameLibrary301$$ExternalSyntheticLambda16"]+[f"ZinkModule389$$ExternalSyntheticLambda{i}" for i in range(4)]+["ZinkModule389$Identity","ZinkModule389$Module","ZinkModule389"]
removed=["GameLibrary301$$ExternalSyntheticLambda15","GameLibrary301$$ExternalSyntheticLambda23"]
changed=["FixedSession315","GameLibrary301","MainActivity$gameLibrary301$2$5","MainActivity"]
assert set(res)=={S(n) for n in added+removed+changed},sorted(res)
assert len(debug)==27,debug
for n in added:assert not res[S(n)][0] and res[S(n)][1],n
for n in removed:assert res[S(n)][0] and not res[S(n)][1],n
for n in changed:assert all(res[S(n)]),n
def names(x,y):return {k.split("(",1)[0] for k in methods_delta(x,y)}
def fields(x,y):return field_lines(x)^field_lines(y)
f0,f1=res[S("FixedSession315")]
assert names(f0,f1)=={"<init>","run","run$lambda$5"},methods_delta(f0,f1)
assert fields(f0,f1)=={".field private final zink389:Z"}
g0,g1=res[S("GameLibrary301")]
assert names(g0,g1)=={"<init>","handle","handle$lambda$14","handle$lambda$14$0","handle$lambda$17","handle$lambda$17$0","$r8$lambda$m9L57druGd02LN9YSIEHpov8HLA","$r8$lambda$uGzXDeXwbgAaEIeKefumqBiqrbA"},methods_delta(g0,g1)
assert fields(g0,g1)=={".field private final runDirectGame355:Lkotlin/jvm/functions/Function4;",".field private final runDirectGame355:Lkotlin/jvm/functions/Function5;"}
m0,m1=res[S("MainActivity")]
assert names(m0,m1)=={"runDirectGame355","access$runDirectGame355","gameLibrary301_delegate$lambda$0","runPreparedGame317","testFixedProfile309"},methods_delta(m0,m1)
assert not fields(m0,m1)
c0,c1=res[S("MainActivity$gameLibrary301$2$5")]
assert names(c0,c1)=={"<init>","invoke"} and not fields(c0,c1)
assert "Lkotlin/jvm/functions/Function4;" in c0 and "Lkotlin/jvm/functions/Function5;" in c1
# The only legacy call-site change is one additional false default and mask bit.
ma,mb=methods(m0),methods(m1)
fail=[]
for name,loc,mask,reg,first,last,following in (
    ("runPreparedGame317",23,"c000",21,4,22,"\n    move-object/from16 v14, p1"),
    ("testFixedProfile309",26,"fe00",24,7,25,"\n    move-object v7, v4")):
    sig=next(k for k in ma if k.startswith(name+"("));old,new=ma[sig],mb[sig]
    def one(a,b):
        global old
        assert old.count(a)==1,(name,a,old.count(a));old=old.replace(a,b)
    try:
        one("    .locals "+str(loc),"    .locals "+str(loc+1))
        one("    const v"+str(reg)+", 0x"+mask,"    const v"+str(reg+1)+", 0x"+format(int(mask,16)|0x10000,"x"))
        one("    const/16 v"+str(reg+1)+", 0x0","    const/16 v"+str(reg+2)+", 0x0")
        anchor="    const/16 v"+str(reg-1)+", 0x0"
        one(anchor+following,anchor+"\n    const/16 v"+str(reg)+", 0x0"+following)
        one("    invoke-direct/range {v"+str(first)+" .. v"+str(last)+"}, Lcom/playforge/playforge/FixedSession315;-><init>","    invoke-direct/range {v"+str(first)+" .. v"+str(last+1)+"}, Lcom/playforge/playforge/FixedSession315;-><init>")
        one("AndroidDirectBridge355;ZILkotlin/jvm/internal/DefaultConstructorMarker;)V","AndroidDirectBridge355;ZZILkotlin/jvm/internal/DefaultConstructorMarker;)V")
        if old!=new and name=="testFixedProfile309":
            # Dex payload alignment NOP only, immediately adjacent switch data.
            if "    nop\n    :pswitch_data_0" in old and "    nop\n    :pswitch_data_0" not in new:one("    nop\n    :pswitch_data_0","    :pswitch_data_0")
            elif "    nop\n    :pswitch_data_0" not in old and "    nop\n    :pswitch_data_0" in new:one("    :pswitch_data_0","    nop\n    :pswitch_data_0")
        assert old==new,name
        print("PF389_LEGACY_FALSE_DEFAULT_EXACT",name)
    except AssertionError as ex:
        print("PF389_LEGACY_DEFAULT_DIFF",name,ex,"\n"+"".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True))))
        fail.append(name)
# Function4 -> Function5 callback only; no change to other delegate bindings.
sig=next(k for k in ma if k.startswith("gameLibrary301_delegate$lambda$0("))
old,new=ma[sig],mb[sig]
assert old.count("check-cast v6, Lkotlin/jvm/functions/Function4;")==1
old=old.replace("check-cast v6, Lkotlin/jvm/functions/Function4;","check-cast v6, Lkotlin/jvm/functions/Function5;")
target="Lcom/playforge/playforge/GameLibrary301;-><init>(Landroid/app/Activity;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function4;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function4;)V"
assert old.count(target)==1
if old.replace(target,target.replace("Function4;)V","Function5;)V"))!=new:
    print("PF389_DELEGATE_DIFF","".join(difflib.unified_diff(old.splitlines(True),new.splitlines(True))));fail.append("delegate")
# Explicit actual synthetic delegate holders, methods, and prototypes. No wildcard acceptance.
def delegate(text):
    m=re.search(r'(?ms)^\.annotation runtime Lcom/android/tools/r8/annotations/LambdaMethod;\n[ \t]+holder = "([^"]+)"\n[ \t]+method = "([^"]+)"\n[ \t]+proto = "([^"]+)"\n\.end annotation$',text)
    assert m and '.source "D8$$SyntheticClass"' in text
    return m.groups()
def holder(n):return "L"+pkg+n+";"
for n,side,owner,method,proto in (
    ("FixedSession315$$ExternalSyntheticLambda3",1,"FixedSession315","run$lambda$5","(Lcom/playforge/playforge/FixedSession315;JJ)Lkotlin/Unit;"),
    ("GameLibrary301$$ExternalSyntheticLambda1",1,"GameLibrary301","handle$lambda$17$0","(Lorg/json/JSONObject;Lcom/playforge/playforge/GameLibrary301;ZZ)Ljava/lang/Object;"),
    ("GameLibrary301$$ExternalSyntheticLambda16",1,"GameLibrary301","handle$lambda$17","(Landroid/widget/RadioGroup;Landroid/widget/RadioButton;Landroid/widget/RadioButton;Lkotlin/jvm/internal/Ref$BooleanRef;Lcom/playforge/playforge/GameLibrary301;Lio/flutter/plugin/common/MethodChannel$Result;Lorg/json/JSONObject;Landroid/content/DialogInterface;I)V"),
    ("GameLibrary301$$ExternalSyntheticLambda15",0,"GameLibrary301","handle$lambda$14","(Landroid/widget/CheckBox;Lkotlin/jvm/internal/Ref$BooleanRef;Lcom/playforge/playforge/GameLibrary301;Lio/flutter/plugin/common/MethodChannel$Result;Lorg/json/JSONObject;Landroid/content/DialogInterface;I)V"),
    ("GameLibrary301$$ExternalSyntheticLambda23",0,"GameLibrary301","handle$lambda$14$0","(Lorg/json/JSONObject;Lcom/playforge/playforge/GameLibrary301;Z)Ljava/lang/Object;")):
    got=delegate(res[S(n)][side]);assert got==(holder(owner),method,proto),(n,got)
module_delegates={delegate(res[S(f"ZinkModule389$$ExternalSyntheticLambda{i}")][1]) for i in range(4)}
expected={(holder("ZinkModule389"),"sha$lambda$0","(B)Ljava/lang/CharSequence;"),(holder("ZinkModule389"),"verify$lambda$2","(B)Ljava/lang/CharSequence;"),(holder("ZinkModule389"),"oneLine$lambda$0","(Ljava/lang/String;)Ljava/lang/String;"),(holder("ZinkModule389"),"oneLine$lambda$1","(Ljava/lang/String;Ljava/lang/String;)Z")}
assert module_delegates==expected,module_delegates
for n in ("ZinkModule389","ZinkModule389$Identity","ZinkModule389$Module"):assert '.source "ZinkModule389.kt"' in res[S(n)][1]
assert "PF389_ANDROID_INSTALLED_MODULE_CERT_VERSION_HASH_OK" in f1 and "PF389_ANDROID_WINE_ZINK_ADRENO_SYNTHETIC_MATRIX_COMPLETE_NO_GAME_CERTIFICATION" in f1
assert "PLAYFORGE_FIXED_SYNC_IO" in f1 and "PLAYFORGE_LARGE_DISK_PATH" in f1 and "PLAYFORGE_SCRATCH_DISK_PATH" in f1 and "PLAYFORGE_DATA_DISK_PATH" in f1
assert "library360/trusted-graphics.bin" in f1 and "library355/trusted-direct.bin" in f1
assert "Run selected game (original backend)" in g1 and "Graphics inventory + Zink Adreno" in g1
# Retain every exact reviewed residual class hash and method scope.
report={"old_classes":len(a),"new_classes":len(b),"mapped_classes":len(cm),"mapped_methods":len(mm),"exact_debug_remaps":debug,"legacy_default_failures":fail,"reviewed":{}}
for n,(x,y) in res.items():
    report["reviewed"][n]={"old_sha256":hashlib.sha256(x.encode()).hexdigest(),"new_sha256":hashlib.sha256(y.encode()).hexdigest(),"methods":methods_delta(x,y),"fields":sorted(fields(x,y))}
(evidence/"review389.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
print("PF389_EXACT_REVIEWED_RESIDUAL_METHOD_SCOPE",len(res),len(debug))
assert not fail,fail
print("PF389_STRICT_DEX_SOURCE_SCOPE_AND_LEGACY_DEFAULT_FALSE_OK")
