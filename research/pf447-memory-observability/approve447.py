#!/usr/bin/env python3
"""PF443 strict approval of actual retained disassembly and exact source replay.
Requires a separately completed human/agent review manifest pinning every residual,
including exact non-scope exceptions. Inventory output alone is never approval."""
import hashlib,json,pathlib,re,shutil,subprocess,sys,tempfile
initial,d,src,review_path,overlay=map(pathlib.Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
def fsha(p):return sha(p.read_bytes())
def J(p):return json.loads(p.read_text())
review=J(review_path)
assert review["review_version"]==447
for n in ("dex-inventory.json","dex-relocation-proof.json","unmatched-old-collision-aliases.json"):
    assert fsha(initial/n)==review["evidence_sha256"][n],n
    if n=="unmatched-old-collision-aliases.json":assert fsha(initial/n)==fsha(d/n),n
p=J(d/"dex-inventory.json");q=J(d/"dex-relocation-proof.json")
assert p["relocation_failures"]==q["failures"]==[]
original_p=J(initial/"dex-inventory.json");original_q=J(initial/"dex-relocation-proof.json")
key=["MemoryPolicy444","partialReport$lambda$0(Lkotlin/text/Regex;Ljava/lang/String;)Lkotlin/Pair;"]
assert original_p["relocation_failures"]==original_q["failures"]==[["method",key,key]]
assert {k:v for k,v in original_p.items() if k!="relocation_failures"}=={k:v for k,v in p.items() if k!="relocation_failures"}
assert {k:v for k,v in original_q.items() if k not in ("failures","methods")}=={k:v for k,v in q.items() if k not in ("failures","methods")}
assert len(original_q["methods"])==len(q["methods"])==1263
changes=[]
for before,after in zip(original_q["methods"],q["methods"]):
    if before==after:continue
    assert before["old"]==before["new"]==after["old"]==after["new"]==key
    assert before["exact"] is False and after["exact"] is True
    assert before["normalized_full_sha256"]==after["normalized_full_sha256"]=="64d3103e1d789b209c039d5d796ae5d97b716edc82d9a63c4780fc9c09c12439"
    assert {k:v for k,v in before.items() if k!="exact"}=={k:v for k,v in after.items() if k!="exact"}
    changes.append(key)
assert changes==[key]
assert p["residual"]==review["residual"]
for k,v in review["inventory"].items():assert p[k]==v,k
assert p["old_classes"]==9843 and p["new_classes"]==9844
assert len(q["classes"])==p["exact_relocated_classes"] and len(q["methods"])==p["mapped_methods"]
assert len(p["exact_debug_remaps"])==len(review["inventory"]["exact_debug_remaps"])
assert all(x["exact"] for x in q["classes"]+q["methods"])
assert len({x["old"] for x in q["classes"]})==len({x["new"] for x in q["classes"]})==len(q["classes"])
assert len({tuple(x["old"]) for x in q["methods"]})==len({tuple(x["new"]) for x in q["methods"]})==len(q["methods"])
assert J(d/"unmatched-old-collision-aliases.json")==review["aliases"]
for k in ("unmatched_old_classes","unmatched_new_classes","unmatched_old_methods","unmatched_new_methods"):assert q[k]==review[k]
old={f.name:f for f in (src/"old-kotlin").glob("*.kt")}
new={f.name:f for f in (src/"new-kotlin").glob("*.kt")}
assert set(new)==set(old)|{"MemoryPolicy447Test.kt"}
assert {n for n in old if old[n].read_bytes()!=new[n].read_bytes()}=={"MemoryPolicy444.kt"}
assert all(new[n].read_bytes()==(src/"generated-kotlin"/n).read_bytes() for n in new)
assert {n:fsha(f) for n,f in sorted(old.items())}==review["old_kotlin_sha256"]
assert {n:fsha(f) for n,f in sorted(new.items())}==review["new_kotlin_sha256"]
assert {f.name:fsha(f) for f in (src/"generated-java").glob("*.java")}==review["new_java_sha256"]
for n in ("MemoryPolicy444.kt","MemoryPolicy447Test.kt"):assert new[n].read_bytes()==(overlay/n).read_bytes(),n
assert J(src/"source-delta447.json")=={"changed":["MemoryPolicy444.kt"],"added":["MemoryPolicy447Test.kt"]}
assert J(src/"flutter-retained447.json")=={}
assert "BUILD SUCCESSFUL" in (src/"compile.log").read_text()
assert "BUILD SUCCESSFUL" in (src/"android-shell-build.log").read_text()
assert "targetSdkVersion:'36'" in (src/"shell-badging.txt").read_text()
assert fsha(old["MemoryPolicy444.kt"])=="3bdfdb6067224eee099ac7557c2dc79007943bf6ed93343f4638490d8aed2719"
assert fsha(new["MemoryPolicy444.kt"])=="12a53719d95fa89d69c9e3495b17d647add15e5c1ef4233506cd6de83e19c833"
res=p["residual"];assert len(res)==len(review["residual"])
notes=review["residual_review_notes"];assert set(notes)==set(res) and all(len(v)>20 for v in notes.values())
assert review["explicit_residual_exceptions"]=={}
for n,v in res.items():
    rootname=n.rsplit("/",1)[1].split("$",1)[0].removesuffix(".smali")
    assert rootname in {"MemoryPolicy444"} and (v["methods"] or v["fields"]),n
    for suffix,digest in (("old",v["old_sha256"]),("new",v["new_sha256"])):
        assert fsha(d/"class-diffs"/(v["key"]+"."+suffix))==digest,n
policy=new["MemoryPolicy444.kt"].read_text()
for needle in ('target==36','ProcessBuilder(exe.absolutePath)','pb.environment().clear()','sha(exe)==pin','raw else partialReport','raw output withheld','take(12)','take(3)','output.size()+n>8192','elapsedRealtime()+5000L','p.destroyForcibly()','work.parentFile==cache','S_ISREG(st.st_mode)'):assert needle in policy,needle
assert "Os.chmod" not in policy
work=d.parent/"work"
ad={f.relative_to(work/"old-dex").as_posix().split("/",1)[1]:f for f in (work/"old-dex").glob("*.smali/**/*.smali")}
bd={f.relative_to(work/"new-dex").as_posix().split("/",1)[1]:f for f in (work/"new-dex").glob("*.smali/**/*.smali")}
assert len(ad)==9843 and len(bd)==9844
for rootname in ("MainActivity","GameLibrary301","FixedSession315","SelectedDesktopSession395","DirectChoiceStyle394","KeyboardScreen443","LiveDeltaEscape439","LiveDeltaAdaptive433","LiveDelta415","AndroidDirectBridge355","UpdateCenterActivity","OfflineDelta394","DeltaPfd394","PrivateUser438"):
    n="com/playforge/playforge/"+rootname+".smali";assert ad[n].read_bytes()==bd[n].read_bytes(),n
stale="Lcom/playforge/playforge/GameLibrary301;-><init>(Landroid/app/Activity;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function4;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function6;Lkotlin/jvm/functions/Function1;)V"
assert all(stale not in f.read_text() for f in bd.values())
import xml.etree.ElementTree as ET
x=ET.parse(src/"MemoryPolicy447Test.xml").getroot()
assert x.attrib["tests"]=="4" and x.attrib["failures"]==x.attrib["errors"]==x.attrib["skipped"]=="0"
assert "PF447_ANDROID_FAILURE stage=" in policy and "PF447_ANDROID_NO_CHILD_REPORT" in policy and "PF447_ANDROID_CHECKPOINT stage=" in policy and "failureLine(Stage.CLEANUP,e)" in policy
print("PF447_STRICT_EXACT_SOURCE_SYNTHETIC_POLICY_RETAINED_DEX_OK",len(res))
