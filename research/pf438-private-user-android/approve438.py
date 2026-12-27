#!/usr/bin/env python3
"""PF438 strict approval of actual retained disassembly and exact source replay.
Requires a separately completed human/agent review manifest pinning every residual,
including exact non-scope exceptions. Inventory output alone is never approval."""
import hashlib,json,pathlib,re,shutil,subprocess,sys,tempfile
initial,d,src,review_path,overlay=map(pathlib.Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
def fsha(p):return sha(p.read_bytes())
def J(p):return json.loads(p.read_text())
review=J(review_path)
assert review["review_version"]==438
for n in ("dex-inventory.json","dex-relocation-proof.json","unmatched-old-collision-aliases.json"):
    assert fsha(initial/n)==review["evidence_sha256"][n],n
p=J(d/"dex-inventory.json");q=J(d/"dex-relocation-proof.json")
# Preserve the original failed proof; require independent fresh recomputation to
# establish all relocated method bodies equal. Every original evidence field,
# including all normalized body hashes, must agree except the sole exact
# independently inspected compiler debug-local label result.
original_p=J(initial/"dex-inventory.json");original_q=J(initial/"dex-relocation-proof.json")
failures=original_q["failures"]
assert original_p["relocation_failures"]==failures and len(failures)==4
expected={
    ("GameLibrary301","handle$lambda$24$0$2(Lcom/playforge/playforge/SelectedDesktopSession395$State;)Lkotlin/Unit;"):"75ad69bdf35429415ae54e42a8bb80fcf94de890520be7d5894779a0e9c55976",
    ("GameLibrary301","handle$lambda$29$0(Lkotlin/jvm/internal/Ref$BooleanRef;Lcom/playforge/playforge/GameLibrary301;Lio/flutter/plugin/common/MethodChannel$Result;Landroid/content/DialogInterface;I)V"):"44ba2278090aa668f8aa6ed2071dc951aed38bb15413352bafd5c802dcbdef28",
    ("GameLibrary301","onActivityResult$lambda$0(Landroid/net/Uri;ZLcom/playforge/playforge/GameLibrary301;)Ljava/lang/Object;"):"5cc1a48bae825e011e2a0f1b4d97f97094eed3c4a412ba106b933c1cd936c64f",
    ("GameLibrary301","stageCandidates$lambda$0()Lkotlin/Unit;"):"1a86370ccf5ab4c6c78c6890eb940627376913f3690b8c21f38a3a103a387855"}
assert {tuple(f[2]) for f in failures}==set(expected)
assert p["relocation_failures"]==q["failures"]==[]
assert {k:v for k,v in original_p.items() if k!="relocation_failures"}=={k:v for k,v in p.items() if k!="relocation_failures"}
assert {k:v for k,v in original_q.items() if k not in ("failures","methods")}=={k:v for k,v in q.items() if k not in ("failures","methods")}
assert len(original_q["methods"])==len(q["methods"])==1216
changed_debug=set()
for before,after in zip(original_q["methods"],q["methods"]):
    if before==after:continue
    key=tuple(after["new"])
    assert key in expected and ["method",before["old"],after["new"]] in failures
    assert before["exact"] is False and after["exact"] is True
    assert before["normalized_full_sha256"]==after["normalized_full_sha256"]==expected[key]
    assert {k:v for k,v in before.items() if k!="exact"}=={k:v for k,v in after.items() if k!="exact"}
    changed_debug.add(key)
assert changed_debug==set(expected)
assert fsha(initial/"unmatched-old-collision-aliases.json")==fsha(d/"unmatched-old-collision-aliases.json")
assert p["residual"]==review["residual"]
for k in ("old_classes","new_classes","exact_relocated_classes","mapped_methods","exact_debug_remaps","unchanged_semantic"):
    assert p[k]==review["inventory"][k],k
assert p["old_classes"]==9791 and p["new_classes"]==9792
assert p["relocation_failures"] in ([],0) and q["failures"]==[]
assert len(q["classes"])==p["exact_relocated_classes"] and len(q["methods"])==p["mapped_methods"]
assert all(x["exact"] for x in q["classes"]+q["methods"])
assert len({x["old"] for x in q["classes"]})==len({x["new"] for x in q["classes"]})==len(q["classes"])
assert len({tuple(x["old"]) for x in q["methods"]})==len({tuple(x["new"]) for x in q["methods"]})==len(q["methods"])
assert J(d/"unmatched-old-collision-aliases.json")==review["aliases"]
assert q["unmatched_old_classes"]==review["unmatched_old_classes"] and q["unmatched_new_classes"]==review["unmatched_new_classes"]
assert q["unmatched_old_methods"]==review["unmatched_old_methods"] and q["unmatched_new_methods"]==review["unmatched_new_methods"]
changed={"FixedSession315.kt","GameLibrary301.kt","SelectedDesktopSession395.kt","SelectedLaunch422.kt","DirectChoiceStyle394.kt","SelectedLaunch422Test.kt"}
added_k={"PrivateUser438.kt"}
added_tests={"PrivateUser438Test.kt"}
added_j=set()
old_j={"LiveDelta415.java","LiveFrame414.java","PerfReadTiming426.java","LiveDeltaCalTimed426.java","LiveDeltaPerfTimed426.java","AdaptiveTree433.java","LiveDeltaAdaptive433.java","KeyboardQueue436.java","LiveDeltaKeyboard436.java"}
old={f.name:f for f in (src/"old-kotlin").glob("*.kt")}
new={f.name:f for f in (src/"new-kotlin").glob("*.kt")}
assert set(new)==set(old)|added_k|added_tests
assert {n for n in old if old[n].read_bytes()!=new[n].read_bytes()}==changed
assert all(new[n].read_bytes()==(src/"generated-kotlin"/n).read_bytes() for n in new)
assert {n:fsha(f) for n,f in sorted(old.items())}==review["old_kotlin_sha256"]
assert {n:fsha(f) for n,f in sorted(new.items())}==review["new_kotlin_sha256"]
assert {n:fsha(src/"generated-java"/n) for n in old_j|added_j}==review["new_java_sha256"]
assert fsha(src/"generated-java/LiveDelta415.java")=="846d6219e358d671db022dce102ac97bda346b0ff18c41c1e2347c40c330b09a"
for n in changed|added_k|added_tests:
    assert new[n].read_bytes()==(overlay/n).read_bytes(),n
for n in added_j:assert (src/"generated-java"/n).read_bytes()==(overlay/n).read_bytes(),n
root="app/src/main/kotlin/com/playforge/playforge/";test="app/src/test/java/com/playforge/playforge/";java="app/src/main/java/com/playforge/playforge/"
sd=J(src/"source-delta438.json")
assert set(sd["changed"])=={(test if n.endswith("Test.kt") else root)+n for n in changed}
assert set(sd["added"])=={root+n for n in added_k}|{test+n for n in added_tests}|{java+n for n in added_j}
assert sd["unchanged"]>0
assert "PF414_JAVA_STRICT_FRAME_AND_VIEWPORT_TESTS_PASS count=23" in (src/"PF414-wire-regression.txt").read_text()
assert "PF415_JAVA_STRICT_KEYFRAME_DELTA_TESTS_PASS count=32" in (src/"PF415-wire-regression.txt").read_text()
assert "PF424_DIRTY_PIXEL_TESTS_PASS count=13" in (src/"PF424-dirty-pixel-regression.txt").read_text()
assert "PF426_TIMED_CLONE_STRUCTURAL_AND_DISJOINT_STAGES_PASS" in (src/"PF429-timed-parser-regression.txt").read_text()
assert "61 cross-language frame roots / independent full RGB SHA PASS" in (src/"PF435-adaptive-parser-regression.txt").read_text()
assert "32 negatives PASS" in (src/"PF435-adaptive-parser-regression.txt").read_text()
assert "PF436_PFK2_CONTROL_AND_QUEUE_SOURCE_TESTS_PASS" in (src/"PF436-keyboard-regression.txt").read_text()
assert "BUILD SUCCESSFUL" in (src/"compile.log").read_text()
assert "BUILD SUCCESSFUL" in (src/"android-shell-build.log").read_text()
assert not re.search(r"(?m)^> Task .*?compileFlutterBuildDebug(?:$| )",(src/"android-shell-build.log").read_text())
# All retained native/Flutter outputs are independently exact in final repack.
# Exact residual body pins and separately explained exceptions; no class wildcard approval.
scope={n.removesuffix(".kt") for n in changed|added_k}|{n.removesuffix(".java") for n in added_j}
res=p["residual"];issues=review["explicit_residual_exceptions"];notes=review["residual_review_notes"]
assert set(notes)==set(res) and all(isinstance(v,str) and len(v.strip())>=20 for v in notes.values())
texts={};oldtexts={}
for n,v in res.items():
    assert n.startswith("com/playforge/playforge/") and n.endswith(".smali"),n
    rootname=n.rsplit("/",1)[1].split("$",1)[0].removesuffix(".smali")
    x=(d/"class-diffs"/(v["key"]+".old")).read_text();y=(d/"class-diffs"/(v["key"]+".new")).read_text()
    assert sha(x.encode())==v["old_sha256"] and sha(y.encode())==v["new_sha256"],n
    if rootname not in scope or not(v["methods"] or v["fields"]):
        assert n in issues and issues[n]["old_sha256"]==v["old_sha256"] and issues[n]["new_sha256"]==v["new_sha256"] and len(issues[n]["reason"].strip())>=30,n
    else:assert n not in issues,n
    texts[n.rsplit("/",1)[-1]]=y;oldtexts[n.rsplit("/",1)[-1]]=x
assert set(issues)=={n for n,v in res.items() if n.rsplit("/",1)[1].split("$",1)[0].removesuffix(".smali") not in scope or not(v["methods"] or v["fields"])}
# Exact option9 admission only. Whole-DEX checks fail closed on stale prototypes.
def text(n):return texts[n+".smali"]
def method(t,name):
    m=[m.group(0) for m in re.finditer(r"(?ms)^\.method ([^\n]+)\n(.*?)^\.end method",t) if m[1].split()[-1].startswith(name+"(")]
    assert len(m)==1,name
    return m[0]
fixed=text("FixedSession315")
for asset in ("library438/private-user-screen.bin","library436/keyboard-screen.bin","library435/quiet-adaptive-screen.bin","library425/production-screen-delta.bin","library426/experiment-screen-delta.bin"):
    assert fixed.count(asset)==1,asset
assert all(token in fixed for token in ("KeyboardScreen436","AdaptiveScreen435","LiveScreen416","PerfScreen426","PF438_ANDROID_PRIVATE_USER_SESSION_ONLY_CAP_AND_CLEANUP_VERIFIED"))
assert fixed.index("KeyboardScreen436;->requireClean")<fixed.index("PrivateUser438;->verify")
assert "SELECTED_LIVE_KEYBOARD_PRIVATE_USER" in text("SelectedLaunch422$Mode")
assert "getPrivateUser438()Z" in text("SelectedLaunch422$Mode")
lib=text("GameLibrary301")
for token in ("PrivateUser438;->requireRootEntry","PrivateUser438;->requireScannedPath","SelectedDesktopSession395$State;->admitPrivateUser438","9. Keyboard + Private user (session only)"):
    assert lib.count(token)==1,token
default=method(lib,"stageCandidates$default")
assert "and-int/lit8 p6, p5, 0x4" in default and "const/4 p3, 0x0" in default
scan=method(lib,"stageCandidates")
assert "if-eqz p3, :cond_4" in scan and "PrivateUser438;->requireScannedPath" in scan
priv=text("PrivateUser438")
for token in ("PF438_SOURCE_USER_VIEW_ABSENT","PF438_PRIVATE_LOOP_CAP_OK","PF438_RO_PROJECTION_READY","PF438_PROJECTION_IDENTITIES_CAP_OK","PF438_PROJECTION_ALL_MOUNTS_AND_LOOP_CLEAN","PF355_DIRECT_SOURCE_UNMOUNTED"):
    assert token in priv,token
assert "android/content/" not in priv and "java/io/File;" not in priv
work=d.parent/"work"
ad={f.relative_to(work/"old-dex").as_posix().split("/",1)[1]:f for f in (work/"old-dex").glob("*.smali/**/*.smali")}
bd={f.relative_to(work/"new-dex").as_posix().split("/",1)[1]:f for f in (work/"new-dex").glob("*.smali/**/*.smali")}
assert len(ad)==9791 and len(bd)==9792
for rootname in ("KeyboardScreen436","KeyboardEvidence436","KeyboardQueue436","LiveDeltaKeyboard436","AdaptiveScreen435","LiveDeltaAdaptive433","LiveDelta415","LiveScreen416","AndroidDirectBridge355","MainActivity"):
    n="com/playforge/playforge/"+rootname+".smali";assert ad[n].read_bytes()==bd[n].read_bytes(),n
refs=("Lcom/playforge/playforge/SelectedDesktopSession395;->begin(Landroid/app/Activity;ZZZ)Lcom/playforge/playforge/SelectedDesktopSession395$State;",
"Lcom/playforge/playforge/SelectedDesktopSession395$State;-><init>(Landroid/app/Activity;Lcom/playforge/playforge/LibraryLive328;ZZZ)V",
"Lcom/playforge/playforge/GameLibrary301;->stageCandidates(Landroid/net/Uri;Landroid/os/CancellationSignal;Lkotlin/jvm/functions/Function0;)Ljava/util/List;")
for f in bd.values():
    t=f.read_text()
    assert all(r not in t for r in refs),f
import xml.etree.ElementTree as ET
for name,count in (("SelectedLaunch422Test",10),("AdaptiveScreenEvidence435Test",4),("KeyboardEvidence436Test",4),("PrivateUser438Test",6),("PerfFixture426Test",5),("PerfAggregate426Test",7),("PerfAdmission426Test",2),("PerfGuestEvidence426Test",5)):
    x=ET.parse(src/(name+".xml")).getroot()
    assert x.attrib["tests"]==str(count) and x.attrib["failures"]==x.attrib["errors"]==x.attrib["skipped"]=="0",x.attrib
print("PF438_STRICT_EXACT_SOURCE_PRIVATE_USER_RETAINED_DEX_OK",len(res))
