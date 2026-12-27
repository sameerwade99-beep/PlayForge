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
assert review["review_version"]==448
for n in ("dex-inventory.json","dex-relocation-proof.json","unmatched-old-collision-aliases.json"):
    assert fsha(initial/n)==review["evidence_sha256"][n],n
    assert fsha(initial/n)==fsha(d/n),n
p=J(d/"dex-inventory.json");q=J(d/"dex-relocation-proof.json")
assert p["relocation_failures"]==q["failures"]==[]
assert p["residual"]==review["residual"]
for k,v in review["inventory"].items():assert p[k]==v,k
assert p["old_classes"]==9844 and p["new_classes"]==9844
assert len(q["classes"])==p["exact_relocated_classes"] and len(q["methods"])==p["mapped_methods"]
assert len(p["exact_debug_remaps"])==len(review["inventory"]["exact_debug_remaps"])
assert all(x["exact"] for x in q["classes"]+q["methods"])
assert len({x["old"] for x in q["classes"]})==len({x["new"] for x in q["classes"]})==len(q["classes"])
assert len({tuple(x["old"]) for x in q["methods"]})==len({tuple(x["new"]) for x in q["methods"]})==len(q["methods"])
assert J(d/"unmatched-old-collision-aliases.json")==review["aliases"]
for k in ("unmatched_old_classes","unmatched_new_classes","unmatched_old_methods","unmatched_new_methods"):assert q[k]==review[k]
old={f.name:f for f in (src/"old-kotlin").glob("*.kt")}
new={f.name:f for f in (src/"new-kotlin").glob("*.kt")}
assert set(new)==set(old)|{"MemoryPolicy448Test.kt"}
assert {n for n in old if old[n].read_bytes()!=new[n].read_bytes()}=={"MemoryPolicy444.kt"}
assert all(new[n].read_bytes()==(src/"generated-kotlin"/n).read_bytes() for n in new)
assert {n:fsha(f) for n,f in sorted(old.items())}==review["old_kotlin_sha256"]
assert {n:fsha(f) for n,f in sorted(new.items())}==review["new_kotlin_sha256"]
assert {f.name:fsha(f) for f in (src/"generated-java").glob("*.java")}==review["new_java_sha256"]
for n in ("MemoryPolicy444.kt","MemoryPolicy448Test.kt"):assert new[n].read_bytes()==(overlay/n).read_bytes(),n
assert J(src/"source-delta448.json")=={"changed":["MemoryPolicy444.kt"],"added":["MemoryPolicy448Test.kt"]}
assert J(src/"flutter-retained448.json")=={}
assert "BUILD SUCCESSFUL" in (src/"compile.log").read_text()
assert "BUILD SUCCESSFUL" in (src/"android-shell-build.log").read_text()
assert "targetSdkVersion:'36'" in (src/"shell-badging.txt").read_text()
assert fsha(old["MemoryPolicy444.kt"])=="12a53719d95fa89d69c9e3495b17d647add15e5c1ef4233506cd6de83e19c833"
assert fsha(new["MemoryPolicy444.kt"])=="6a157bb923f000a6538632e45347d47a3a45626a8965a4c28ef5b187ab9d653a"
res=p["residual"];assert set(res)=={"com/playforge/playforge/MemoryPolicy444.smali","com/playforge/playforge/MemoryPolicy444$Stage.smali"}
notes=review["residual_review_notes"];assert set(notes)==set(res) and all(len(v)>20 for v in notes.values())
assert review["explicit_residual_exceptions"]=={}
for n,v in res.items():
    rootname=n.rsplit("/",1)[1].split("$",1)[0].removesuffix(".smali")
    assert rootname in {"MemoryPolicy444"} and (v["methods"] or v["fields"]),n
    for suffix,digest in (("old",v["old_sha256"]),("new",v["new_sha256"])):
        assert fsha(d/"class-diffs"/(v["key"]+"."+suffix))==digest,n
policy=new["MemoryPolicy444.kt"].read_text()
for needle in ('target==36','ProcessBuilder(exe.absolutePath)','pb.environment().clear()','sha(exe)==pin','raw else partialReport','raw output withheld','take(12)','take(3)','output.size()+n>8192','elapsedRealtime()+5000L','p.destroyForcibly()','work.parentFile==cache','S_ISREG(st.st_mode)'):assert needle in policy,needle
assert "Os.chmod" not in policy and policy.count("Os.fchmod(fd,448)")==1
smali=(d/"class-diffs"/(res["com/playforge/playforge/MemoryPolicy444.smali"]["key"]+".new")).read_text()
assert smali.count("Landroid/system/Os;->fchmod(Ljava/io/FileDescriptor;I)V")==1 and "Landroid/system/Os;->chmod" not in smali
assert "const/16 v6, 0x1c0" in smali and "clearInheritedSetgid$android_app_debug(I)Z" in smali
for needle in ("OsConstants.O_NONBLOCK","OsConstants.O_NOFOLLOW","OsConstants.O_CLOEXEC","sameDirectory(st,before)","clearInheritedSetgid(before.st_mode and 4095)","normalizedModeAccepted(finalPathCheck.st_mode and 4095","sameDirectory(pinnedBeforeStart,finalPathCheck)","sameDirectory(pinned,actual)"):assert needle in policy,needle
assert (src/"pf448-host-mode.txt").read_text().strip()=="PF448_HOST_OWN_FD_NORMALIZES_ONLY_SGID_EXACT_IDENTITY_AND_CLEANUP"
work=d.parent/"work"
ad={f.relative_to(work/"old-dex").as_posix().split("/",1)[1]:f for f in (work/"old-dex").glob("*.smali/**/*.smali")}
bd={f.relative_to(work/"new-dex").as_posix().split("/",1)[1]:f for f in (work/"new-dex").glob("*.smali/**/*.smali")}
assert len(ad)==9844 and len(bd)==9844
for rootname in ("MainActivity","GameLibrary301","FixedSession315","SelectedDesktopSession395","DirectChoiceStyle394","KeyboardScreen443","LiveDeltaEscape439","LiveDeltaAdaptive433","LiveDelta415","AndroidDirectBridge355","UpdateCenterActivity","OfflineDelta394","DeltaPfd394","PrivateUser438"):
    n="com/playforge/playforge/"+rootname+".smali";assert ad[n].read_bytes()==bd[n].read_bytes(),n
stale="Lcom/playforge/playforge/GameLibrary301;-><init>(Landroid/app/Activity;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function4;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function6;Lkotlin/jvm/functions/Function1;)V"
assert all(stale not in f.read_text() for f in bd.values())
import xml.etree.ElementTree as ET
x=ET.parse(src/"MemoryPolicy448Test.xml").getroot()
assert x.attrib["tests"]=="4" and x.attrib["failures"]==x.attrib["errors"]==x.attrib["skipped"]=="0"
assert "PF447_ANDROID_FAILURE stage=" in policy and "PF447_ANDROID_NO_CHILD_REPORT" in policy and "PF447_ANDROID_CHECKPOINT stage=" in policy and "failureLine(Stage.CLEANUP,e)" in policy
print("PF448_STRICT_EXACT_SOURCE_SYNTHETIC_POLICY_RETAINED_DEX_OK",len(res))
