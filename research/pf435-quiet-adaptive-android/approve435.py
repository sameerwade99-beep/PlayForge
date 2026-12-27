#!/usr/bin/env python3
"""PF435 strict approval of actual retained disassembly and exact source replay.
Requires a separately completed human/agent review manifest pinning every residual,
including exact non-scope exceptions. Inventory output alone is never approval."""
import hashlib,json,pathlib,re,shutil,subprocess,sys,tempfile
d,src,review_path,overlay=sys.argv[1:]
d,src,review_path,overlay=map(pathlib.Path,(d,src,review_path,overlay))
def sha(b):return hashlib.sha256(b).hexdigest()
def fsha(p):return sha(p.read_bytes())
def J(p):return json.loads(p.read_text())
review=J(review_path)
assert review["review_version"]==435
for n in ("dex-inventory.json","dex-relocation-proof.json","unmatched-old-collision-aliases.json"):
    assert fsha(d/n)==review["evidence_sha256"][n],n
p=J(d/"dex-inventory.json");q=J(d/"dex-relocation-proof.json")
assert p["residual"]==review["residual"]
for k in ("old_classes","new_classes","exact_relocated_classes","mapped_methods","exact_debug_remaps","unchanged_semantic"):
    assert p[k]==review["inventory"][k],k
assert p["old_classes"]==9721 and p["new_classes"]>=p["old_classes"]
assert p["relocation_failures"] in ([],0) and q["failures"]==[]
assert len(q["classes"])==p["exact_relocated_classes"] and len(q["methods"])==p["mapped_methods"]
assert all(x["exact"] for x in q["classes"]+q["methods"])
assert len({x["old"] for x in q["classes"]})==len({x["new"] for x in q["classes"]})==len(q["classes"])
assert len({tuple(x["old"]) for x in q["methods"]})==len({tuple(x["new"]) for x in q["methods"]})==len(q["methods"])
assert J(d/"unmatched-old-collision-aliases.json")==review["aliases"]
assert q["unmatched_old_classes"]==review["unmatched_old_classes"] and q["unmatched_new_classes"]==review["unmatched_new_classes"]
assert q["unmatched_old_methods"]==review["unmatched_old_methods"] and q["unmatched_new_methods"]==review["unmatched_new_methods"]
changed={"FixedSession315.kt","GameLibrary301.kt","SelectedDesktopSession395.kt","SelectedLaunch422.kt","DirectChoiceStyle394.kt","SelectedLaunch422Test.kt"}
added_k={"AdaptiveScreen435.kt","AdaptiveScreenEvidence435.kt"}
added_tests={"AdaptiveScreenEvidence435Test.kt"}
added_j={"AdaptiveTree433.java","LiveDeltaAdaptive433.java"}
old_j={"LiveDelta415.java","LiveFrame414.java","PerfReadTiming426.java","LiveDeltaCalTimed426.java","LiveDeltaPerfTimed426.java"}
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
sd=J(src/"source-delta435.json")
assert set(sd["changed"])=={(test if n.endswith("Test.kt") else root)+n for n in changed}
assert set(sd["added"])=={root+n for n in added_k}|{test+n for n in added_tests}|{java+n for n in added_j}
assert sd["unchanged"]>0
assert "PF414_JAVA_STRICT_FRAME_AND_VIEWPORT_TESTS_PASS count=23" in (src/"PF414-wire-regression.txt").read_text()
assert "PF415_JAVA_STRICT_KEYFRAME_DELTA_TESTS_PASS count=32" in (src/"PF415-wire-regression.txt").read_text()
assert "PF424_DIRTY_PIXEL_TESTS_PASS count=13" in (src/"PF424-dirty-pixel-regression.txt").read_text()
assert "PF426_TIMED_CLONE_STRUCTURAL_AND_DISJOINT_STAGES_PASS" in (src/"PF429-timed-parser-regression.txt").read_text()
assert "61 cross-language frame roots / independent full RGB SHA PASS" in (src/"PF435-adaptive-parser-regression.txt").read_text()
assert "32 negatives PASS" in (src/"PF435-adaptive-parser-regression.txt").read_text()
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
# Exact adaptive-only compiled entry points; no old transport/parser change.
def text(n):return texts[n+".smali"]
def method(t,name):
    m=[m.group(0) for m in re.finditer(r"(?ms)^\.method ([^\n]+)\n(.*?)^\.end method",t) if m[1].split()[-1].startswith(name+"(")]
    assert len(m)==1,name
    return m[0]
assert text("FixedSession315").count("library435/quiet-adaptive-screen.bin")==1
assert text("FixedSession315").count("library425/production-screen-delta.bin")==1
assert text("FixedSession315").count("library426/experiment-screen-delta.bin")==1
assert "AdaptiveScreen435" in text("FixedSession315") and "LiveScreen416" in text("FixedSession315") and "PerfScreen426" in text("FixedSession315")
assert "SELECTED_LIVE_ADAPTIVE" in text("SelectedLaunch422$Mode")
assert "0x50464134" in text("LiveDeltaAdaptive433")
read=method(text("LiveDeltaAdaptive433"),"read")
assert "AdaptiveTree433;->key" in read and "AdaptiveTree433;->update" in read and "AdaptiveTree433;->envelope" in read and "LiveFrame414;->hash" in read
assert "Static flat reuse without ACKed flat base" in read and "Periodic key required" in read and "ACKed base mode/seq/root mismatch" in read
serve=method(text("AdaptiveScreen435"),"serve")
assert serve.count("LiveDeltaAdaptive433;->respond")==1 and serve.index("LiveDeltaAdaptive433;->respond")<serve.index("AdaptiveScreenEvidence435$AckCounts;->accept")
assert all(token in serve for token in ("getPeerCredentials","getUid()","getPid()","requireEpoch424","LiveDeltaAdaptive433;->read"))
assert "AdaptiveScreenEvidence435;->verify" in text("AdaptiveScreen435")
assert "PF435_PRODUCTION_PFA4_ADAPTIVE_FRAME_BOUND" in text("AdaptiveScreenEvidence435")
import xml.etree.ElementTree as ET
for name,count in (("SelectedLaunch422Test",10),("AdaptiveScreenEvidence435Test",4),("PerfFixture426Test",5),("PerfAggregate426Test",7),("PerfAdmission426Test",2),("PerfGuestEvidence426Test",5)):
    x=ET.parse(src/(name+".xml")).getroot()
    assert x.attrib["tests"]==str(count) and x.attrib["failures"]==x.attrib["errors"]==x.attrib["skipped"]=="0",x.attrib
print("PF435_STRICT_EXACT_SOURCE_ADAPTIVE_PRODUCTION_RETAINED_DEX_OK",len(res))
