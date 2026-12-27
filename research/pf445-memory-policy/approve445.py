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
assert review["review_version"]==445
for n in ("dex-inventory.json","dex-relocation-proof.json","unmatched-old-collision-aliases.json"):
    assert fsha(initial/n)==review["evidence_sha256"][n],n
    assert fsha(initial/n)==fsha(d/n),n
p=J(d/"dex-inventory.json");q=J(d/"dex-relocation-proof.json")
assert p["relocation_failures"]==q["failures"]==[]
assert p["residual"]==review["residual"]
for k,v in review["inventory"].items():assert p[k]==v,k
assert p["old_classes"]==9831 and p["new_classes"]==9843
assert len(q["classes"])==770 and len(q["methods"])==1245
assert len(p["exact_debug_remaps"])==51
assert all(x["exact"] for x in q["classes"]+q["methods"])
assert len({x["old"] for x in q["classes"]})==len({x["new"] for x in q["classes"]})==len(q["classes"])
assert len({tuple(x["old"]) for x in q["methods"]})==len({tuple(x["new"]) for x in q["methods"]})==len(q["methods"])
assert J(d/"unmatched-old-collision-aliases.json")==review["aliases"]
for k in ("unmatched_old_classes","unmatched_new_classes","unmatched_old_methods","unmatched_new_methods"):assert q[k]==review[k]
old={f.name:f for f in (src/"old-kotlin").glob("*.kt")}
new={f.name:f for f in (src/"new-kotlin").glob("*.kt")}
assert set(new)==set(old)|{"MemoryPolicy444.kt","MemoryPolicy445Test.kt"}
assert {n for n in old if old[n].read_bytes()!=new[n].read_bytes()}=={"MainActivity.kt","GameLibrary301.kt"}
assert all(new[n].read_bytes()==(src/"generated-kotlin"/n).read_bytes() for n in new)
assert {n:fsha(f) for n,f in sorted(old.items())}==review["old_kotlin_sha256"]
assert {n:fsha(f) for n,f in sorted(new.items())}==review["new_kotlin_sha256"]
assert {f.name:fsha(f) for f in (src/"generated-java").glob("*.java")}==review["new_java_sha256"]
for n in ("MemoryPolicy444.kt","MemoryPolicy445Test.kt"):assert new[n].read_bytes()==(overlay/n).read_bytes(),n
assert J(src/"source-delta445.json")=={"changed":["app/src/main/kotlin/com/playforge/playforge/GameLibrary301.kt","app/src/main/kotlin/com/playforge/playforge/MainActivity.kt"],"added":["app/src/main/kotlin/com/playforge/playforge/MemoryPolicy444.kt","app/src/test/java/com/playforge/playforge/MemoryPolicy445Test.kt"],"unchanged":234}
assert J(src/"flutter-retained445.json")=={}
assert "BUILD SUCCESSFUL" in (src/"compile.log").read_text()
assert "BUILD SUCCESSFUL" in (src/"android-shell-build.log").read_text()
assert "targetSdkVersion:'36'" in (src/"shell-badging.txt").read_text()
assert fsha(overlay/"memory_policy444.c")=="a3185ddd07859a74a3f5262a42030503019f67beeeefdb75dc0e40210536e059"
res=p["residual"];assert len(res)==16
notes=review["residual_review_notes"];assert set(notes)==set(res) and all(len(v)>20 for v in notes.values())
assert review["explicit_residual_exceptions"]=={}
for n,v in res.items():
    rootname=n.rsplit("/",1)[1].split("$",1)[0].removesuffix(".smali")
    assert rootname in {"MainActivity","GameLibrary301","MemoryPolicy444"} and (v["methods"] or v["fields"]),n
    for suffix,digest in (("old",v["old_sha256"]),("new",v["new_sha256"])):
        assert fsha(d/"class-diffs"/(v["key"]+"."+suffix))==digest,n
policy=new["MemoryPolicy444.kt"].read_text()
for needle in ('target==36','ProcessBuilder(exe.absolutePath)','pb.environment().clear()','sha(exe)==pin','raw else partialReport','raw output withheld','take(12)','take(3)','output.size()+n>8192','elapsedRealtime()+5000L','p.destroyForcibly()','work.parentFile==cache','S_ISREG(st.st_mode)'):assert needle in policy,needle
assert "Os.chmod" not in policy
work=d.parent/"work"
ad={f.relative_to(work/"old-dex").as_posix().split("/",1)[1]:f for f in (work/"old-dex").glob("*.smali/**/*.smali")}
bd={f.relative_to(work/"new-dex").as_posix().split("/",1)[1]:f for f in (work/"new-dex").glob("*.smali/**/*.smali")}
assert len(ad)==9831 and len(bd)==9843
for rootname in ("FixedSession315","SelectedDesktopSession395","DirectChoiceStyle394","KeyboardScreen443","LiveDeltaEscape439","LiveDeltaAdaptive433","LiveDelta415","AndroidDirectBridge355","UpdateCenterActivity","OfflineDelta394","DeltaPfd394","PrivateUser438"):
    n="com/playforge/playforge/"+rootname+".smali";assert ad[n].read_bytes()==bd[n].read_bytes(),n
stale="Lcom/playforge/playforge/GameLibrary301;-><init>(Landroid/app/Activity;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function4;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function6;Lkotlin/jvm/functions/Function1;)V"
assert all(stale not in f.read_text() for f in bd.values())
import xml.etree.ElementTree as ET
x=ET.parse(src/"MemoryPolicy445Test.xml").getroot()
assert x.attrib["tests"]=="7" and x.attrib["failures"]==x.attrib["errors"]==x.attrib["skipped"]=="0"
print("PF445_STRICT_EXACT_SOURCE_SYNTHETIC_POLICY_RETAINED_DEX_OK",len(res))
