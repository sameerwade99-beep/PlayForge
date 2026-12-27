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
assert review["review_version"]==443
for n in ("dex-inventory.json","dex-relocation-proof.json","unmatched-old-collision-aliases.json"):
    assert fsha(initial/n)==review["evidence_sha256"][n],n
p=J(d/"dex-inventory.json");q=J(d/"dex-relocation-proof.json")
# Preserve the original failed proof; require independent fresh recomputation to
# establish all relocated method bodies equal. Every original evidence field,
# including all normalized body hashes, must agree except the sole exact
# independently inspected compiler debug-local label result.
original_p=J(initial/"dex-inventory.json");original_q=J(initial/"dex-relocation-proof.json")
failures=original_q["failures"]
assert original_p["relocation_failures"]==failures and failures==[["method",["FixedSession315","run$lambda$40$0$1(Ljava/io/ByteArrayOutputStream;[BI)Lkotlin/Unit;"],["FixedSession315","run$lambda$44$0$1(Ljava/io/ByteArrayOutputStream;[BI)Lkotlin/Unit;"]]]
expected={tuple(failures[0][2]):"d4357309361c6fb5fd5f720adeee3ba196cf44be4683e35ac3d890b3f99c7800"}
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
assert p["old_classes"]==9792 and p["new_classes"]==9831
assert p["relocation_failures"] in ([],0) and q["failures"]==[]
assert len(q["classes"])==p["exact_relocated_classes"] and len(q["methods"])==p["mapped_methods"]
assert all(x["exact"] for x in q["classes"]+q["methods"])
assert len({x["old"] for x in q["classes"]})==len({x["new"] for x in q["classes"]})==len(q["classes"])
assert len({tuple(x["old"]) for x in q["methods"]})==len({tuple(x["new"]) for x in q["methods"]})==len(q["methods"])
assert J(d/"unmatched-old-collision-aliases.json")==review["aliases"]
assert q["unmatched_old_classes"]==review["unmatched_old_classes"] and q["unmatched_new_classes"]==review["unmatched_new_classes"]
assert q["unmatched_old_methods"]==review["unmatched_old_methods"] and q["unmatched_new_methods"]==review["unmatched_new_methods"]
changed={"FixedSession315.kt","GameLibrary301.kt","SelectedDesktopSession395.kt","SelectedLaunch422.kt","DirectChoiceStyle394.kt","SelectedLaunch422Test.kt","MainActivity.kt"}
added_k={"KeyboardScreen443.kt","KeyboardEvidence439.kt","RawEvidence443.kt","DeveloperLinks395.kt"}
added_tests={"Optimization443Test.kt","DeveloperLinks395Test.kt"}
added_j={"KeyboardQueue439.java","LiveDeltaEscape439.java"}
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
for n in (changed|added_k|added_tests)-{"MainActivity.kt","DeveloperLinks395.kt","DeveloperLinks395Test.kt"}:
    assert new[n].read_bytes()==(overlay/n).read_bytes(),n
for n in added_j:assert (src/"generated-java"/n).read_bytes()==(overlay.parent/"pf439-escape-host"/n).read_bytes(),n
root="app/src/main/kotlin/com/playforge/playforge/";test="app/src/test/java/com/playforge/playforge/";java="app/src/main/java/com/playforge/playforge/"
sd=J(src/"source-delta443.json")
assert set(sd["changed"])=={(test if n.endswith("Test.kt") else root)+n for n in changed-{"MainActivity.kt"}}
assert set(sd["added"])=={root+n for n in added_k-{"DeveloperLinks395.kt"}}|{test+n for n in added_tests-{"DeveloperLinks395Test.kt"}}|{java+n for n in added_j}
assert sd["unchanged"]>0
assert "PF414_JAVA_STRICT_FRAME_AND_VIEWPORT_TESTS_PASS count=23" in (src/"PF414-wire-regression.txt").read_text()
assert "PF415_JAVA_STRICT_KEYFRAME_DELTA_TESTS_PASS count=32" in (src/"PF415-wire-regression.txt").read_text()
assert "PF424_DIRTY_PIXEL_TESTS_PASS count=13" in (src/"PF424-dirty-pixel-regression.txt").read_text()
assert "PF426_TIMED_CLONE_STRUCTURAL_AND_DISJOINT_STAGES_PASS" in (src/"PF429-timed-parser-regression.txt").read_text()
assert "61 cross-language frame roots / independent full RGB SHA PASS" in (src/"PF435-adaptive-parser-regression.txt").read_text()
assert "32 negatives PASS" in (src/"PF435-adaptive-parser-regression.txt").read_text()
assert "PF436_PFK2_CONTROL_AND_QUEUE_SOURCE_TESTS_PASS" in (src/"PF436-keyboard-regression.txt").read_text()
assert "PF439_PFK3_ESCAPE_CONTROL_QUEUE_AND_OLD_PFK2_NEGATIVES_PASS" in (src/"PF439-escape-regression.txt").read_text()
assert "BUILD SUCCESSFUL" in (src/"compile.log").read_text()
assert "BUILD SUCCESSFUL" in (src/"android-shell-build.log").read_text()
assert re.search(r"(?m)^> Task .*?compileFlutterBuildDebug(?:$| )",(src/"android-shell-build.log").read_text())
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
# Exact approved source/UI and old paths.
assert fsha(old["MainActivity.kt"])=="acae8d4eff6232346f0c6df58577de091cbbfe8813a0593e003c005393dbdeda"
assert fsha(new["MainActivity.kt"])=="6cf57b646aa8773c8a8e3a1cb2a957776856f1f05bbdd67f45dd49a902bd11fb"
assert fsha(new["DeveloperLinks395.kt"])=="467a880c017f8c5a8db65ea4eee23c4b01e5aa9ab92d7001a7a0c31bafe0e1af"
assert fsha(new["DeveloperLinks395Test.kt"])=="a719166bed710795238ebaf9b06d47324435892e7e290a71475b1f10ddd32124"
ui={"assets/flutter_assets/kernel_blob.bin":{"old_sha256":"36e94f82cdbf79cd8c5202715d8f26ef337dadfe6da982fb304fe7fc4aa6cf4b","new_sha256":"88184a01ac2e1f640fb8499ba6d3ff72d3eda253cf8d8007421001895e5e00b2","new_bytes":75296808,"new_compression":8}}
assert J(src/"flutter-compiled-ui-delta.json")==ui
assert "No issues found!" in (src/"flutter-analyze443.txt").read_text()
ft=[]
started=0
for s in (src/"flutter-tests443.jsonl").read_text().splitlines():
    if not s.strip():continue
    x=json.loads(s)
    if isinstance(x,list):
        assert x==[{"event":"test.startedProcess","params":{"vmServiceUri":None}}]
        started+=1
    else:
        assert isinstance(x,dict)
        ft.append(x)
assert started==15
assert all(x.get("result")=="success" and x.get("skipped") is False for x in ft if x.get("type")=="testDone" and x.get("hidden") is False)
assert sum(x.get("type")=="testDone" and x.get("hidden") is False and x.get("skipped") is False and x.get("result")=="success" for x in ft)==39
assert ft[-1]["type"]=="done" and ft[-1]["success"] is True
work=d.parent/"work"
ad={f.relative_to(work/"old-dex").as_posix().split("/",1)[1]:f for f in (work/"old-dex").glob("*.smali/**/*.smali")}
bd={f.relative_to(work/"new-dex").as_posix().split("/",1)[1]:f for f in (work/"new-dex").glob("*.smali/**/*.smali")}
assert len(ad)==9792 and len(bd)==9831
for rootname in ("KeyboardScreen436","KeyboardEvidence436","KeyboardQueue436","LiveDeltaKeyboard436","AdaptiveScreen435","LiveDeltaAdaptive433","LiveDelta415","LiveScreen416","AndroidDirectBridge355","PrivateUser438"):
    n="com/playforge/playforge/"+rootname+".smali";assert ad[n].read_bytes()==bd[n].read_bytes(),n
refs=("Lcom/playforge/playforge/SelectedDesktopSession395;->begin(Landroid/app/Activity;ZZZZ)Lcom/playforge/playforge/SelectedDesktopSession395$State;","Lcom/playforge/playforge/SelectedDesktopSession395$State;-><init>(Landroid/app/Activity;Lcom/playforge/playforge/LibraryLive328;ZZZZ)V")
for f in bd.values():
    t=f.read_text()
    assert all(r not in t for r in refs),f
import xml.etree.ElementTree as ET
for name,count in (("SelectedLaunch422Test",10),("Optimization443Test",5),("DeveloperLinks395Test",2),("AdaptiveScreenEvidence435Test",4),("KeyboardEvidence436Test",4),("PrivateUser438Test",6),("PerfFixture426Test",5),("PerfAggregate426Test",7),("PerfAdmission426Test",2),("PerfGuestEvidence426Test",5)):
    x=ET.parse(src/(name+".xml")).getroot()
    assert x.attrib["tests"]==str(count) and x.attrib["failures"]==x.attrib["errors"]==x.attrib["skipped"]=="0",x.attrib
print("PF443_STRICT_EXACT_SOURCE_OPTIMIZED_UI_RETAINED_DEX_OK",len(res))
