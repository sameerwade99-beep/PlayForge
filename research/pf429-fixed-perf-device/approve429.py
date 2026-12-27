#!/usr/bin/env python3
"""PF429 strict approval of actual retained disassembly and exact source replay.
Requires a separately completed human/agent review manifest pinning every residual,
including exact non-scope exceptions. Inventory output alone is never approval."""
import hashlib,json,pathlib,re,shutil,subprocess,sys,tempfile
d,src,review_path,overlay=sys.argv[1:]
d,src,review_path,overlay=map(pathlib.Path,(d,src,review_path,overlay))
def sha(b):return hashlib.sha256(b).hexdigest()
def fsha(p):return sha(p.read_bytes())
def J(p):return json.loads(p.read_text())
review=J(review_path)
assert review["review_version"]==429
for n in ("dex-inventory.json","dex-relocation-proof.json","unmatched-old-collision-aliases.json"):
    assert fsha(d/n)==review["evidence_sha256"][n],n
p=J(d/"dex-inventory.json");q=J(d/"dex-relocation-proof.json")
assert p["residual"]==review["residual"]
for k in ("old_classes","new_classes","exact_relocated_classes","mapped_methods","exact_debug_remaps","unchanged_semantic"):
    assert p[k]==review["inventory"][k],k
assert p["old_classes"]==9635 and p["new_classes"]>=p["old_classes"]
assert p["relocation_failures"] in ([],0) and q["failures"]==[]
assert len(q["classes"])==p["exact_relocated_classes"] and len(q["methods"])==p["mapped_methods"]
assert all(x["exact"] for x in q["classes"]+q["methods"])
assert len({x["old"] for x in q["classes"]})==len({x["new"] for x in q["classes"]})==len(q["classes"])
assert len({tuple(x["old"]) for x in q["methods"]})==len({tuple(x["new"]) for x in q["methods"]})==len(q["methods"])
assert J(d/"unmatched-old-collision-aliases.json")==review["aliases"]
assert q["unmatched_old_classes"]==review["unmatched_old_classes"] and q["unmatched_new_classes"]==review["unmatched_new_classes"]
assert q["unmatched_old_methods"]==review["unmatched_old_methods"] and q["unmatched_new_methods"]==review["unmatched_new_methods"]
changed={"FixedSession315.kt","MainActivity.kt","GameLibrary301.kt","AndroidDirectBridge355.kt"}
added_k={"PerfSerial426.kt","PerfScreen426.kt","PerfFixture426.kt","PerfAggregate426.kt","PerfCorrectness426.kt","PerfWire426.kt","PerfAdmission426.kt","PerfSession426.kt","PerfGuestEvidence426.kt"}
added_tests={"PerfFixture426Test.kt","PerfAggregate426Test.kt","PerfAdmission426Test.kt","PerfGuestEvidence426Test.kt"}
added_j={"PerfReadTiming426.java","LiveDeltaCalTimed426.java","LiveDeltaPerfTimed426.java"}
changed_j=set()
old={f.name:f for f in (src/"old-kotlin").glob("*.kt")}
new={f.name:f for f in (src/"new-kotlin").glob("*.kt")}
assert set(new)==set(old)|added_k|added_tests
assert {n for n in old if old[n].read_bytes()!=new[n].read_bytes()}==changed
assert all(new[n].read_bytes()==(src/"generated-kotlin"/n).read_bytes() for n in new)
assert {n:fsha(f) for n,f in sorted(old.items())}==review["old_kotlin_sha256"]
assert {n:fsha(f) for n,f in sorted(new.items())}==review["new_kotlin_sha256"]
assert {n:fsha(src/"generated-java"/n) for n in {"LiveDelta415.java","LiveFrame414.java"}|added_j}==review["new_java_sha256"]
assert (src/"generated-java"/"LiveFrame414.java").read_bytes()==(overlay.parent/"pf414-live-display/LiveFrame414.java").read_bytes()
assert fsha(src/"generated-java"/"LiveDelta415.java")=="846d6219e358d671db022dce102ac97bda346b0ff18c41c1e2347c40c330b09a"
for n in (added_k-{"PerfSerial426.kt","PerfScreen426.kt"})|added_tests:
    assert new[n].read_bytes()==(overlay/n).read_bytes(),n
# Exact source replay from prior signed sources, independent of the compiler's delta summary.
with tempfile.TemporaryDirectory() as temp:
    k=pathlib.Path(temp)/"k";t=pathlib.Path(temp)/"t";k.mkdir();t.mkdir();j=pathlib.Path(temp)/"j";j.mkdir()
    for n in ("LiveDelta415.java","LiveFrame414.java"):shutil.copyfile(src/"generated-java"/n,j/n)
    for n,f in old.items():shutil.copyfile(f,(t if n.endswith("Test.kt") else k)/n)
    subprocess.run([sys.executable,"-B",str(overlay/"patch_device426.py"),str(k),str(t),str(j)],check=True)
    for n in changed|added_k|added_tests:
        assert (t if n.endswith("Test.kt") else k).joinpath(n).read_bytes()==new[n].read_bytes(),n
    for n in added_j:assert (j/n).read_bytes()==(src/"generated-java"/n).read_bytes(),n
root="app/src/main/kotlin/com/playforge/playforge/";test="app/src/test/java/com/playforge/playforge/";java="app/src/main/java/com/playforge/playforge/"
sd=J(src/"source-delta429.json")
assert set(sd["changed"])=={root+n for n in changed}|{java+n for n in changed_j}
assert set(sd["added"])=={root+n for n in added_k}|{test+n for n in added_tests}|{java+n for n in added_j}
assert sd["unchanged"]>0
assert "PF414_JAVA_STRICT_FRAME_AND_VIEWPORT_TESTS_PASS count=23" in (src/"PF414-wire-regression.txt").read_text()
assert "PF415_JAVA_STRICT_KEYFRAME_DELTA_TESTS_PASS count=32" in (src/"PF415-wire-regression.txt").read_text()
assert "PF424_DIRTY_PIXEL_TESTS_PASS count=13" in (src/"PF424-dirty-pixel-regression.txt").read_text()
assert "PF426_TIMED_CLONE_STRUCTURAL_AND_DISJOINT_STAGES_PASS" in (src/"PF429-timed-parser-regression.txt").read_text()
assert "BUILD SUCCESSFUL" in (src/"compile.log").read_text()
assert "BUILD SUCCESSFUL" in (src/"android-shell-build.log").read_text()
assert not re.search(r"(?m)^> Task .*?compileFlutterBuildDebug(?:$| )",(src/"android-shell-build.log").read_text())
# Shell CMake helper tasks may run. Repack independently retains every original native entry and compressed stream unchanged; shell native outputs are never selected.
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
# Exact diagnostic-only compiled entry points, separate wire magic and untouched production source.
def text(n):return texts[n+".smali"]
assert text("FixedSession315").count("library426/experiment-screen-delta.bin")==1
assert "preparePerf426" in text("AndroidDirectBridge355$Companion")
assert "runPerfNoHash426" in text("MainActivity")
assert "PerfScreen426;->prepare" in text("FixedSession315") or "PerfScreen426$Companion;->prepare" in text("FixedSession315")
assert "PerfGuestEvidence426;->verify" in text("PerfScreen426")
assert "LiveDeltaCalTimed426" in text("PerfWire426") and "LiveDeltaPerfTimed426" in text("PerfWire426")
assert "0x50465032" in text("LiveDeltaPerfTimed426") and "0x50465332" in text("LiveDeltaCalTimed426")
def method(t,name):
    m=[m.group(0) for m in re.finditer(r"(?ms)^\.method ([^\n]+)\n(.*?)^\.end method",t) if m[1].split()[-1].startswith(name+"(")]
    assert len(m)==1,name
    return m[0]
main=text("MainActivity")
for name,mask in (("runDirectGame355","const/high16 v20, 0x40000"),("runPreparedGame317","const v24, 0x7c000"),("testFixedProfile309","const v27, 0x7fe00")):
    assert mask in method(main,name),name
perf=method(main,"runPerfNoHash426")
assert "preparePerf426" in perf and "ContentResolver" not in perf and "prepareSynthetic390" not in perf and "PerfSession426;->end" in perf
bridge=method(text("AndroidDirectBridge355$Companion"),"preparePerf426")
assert "PerfFixture426;->manifest" in bridge and "openManifest" in bridge and "const/4 v1, 0x0" in bridge
p2=method(text("LiveDeltaPerfTimed426"),"read");p1=method(text("LiveDeltaCalTimed426"),"read")
assert "LiveFrame414;->hash" not in p2 and "PerfReadTiming426;->verified" not in p2 and "PFP2 digest fields must be zero" in p2
assert p1.count("LiveFrame414;->hash")==2 and p1.count("PerfReadTiming426;->verified")==2
screen=method(text("PerfScreen426"),"serve")
assert screen.count("PerfWire426$Frame;->respond")==1 and screen.index("PerfWire426$Frame;->respond")<screen.index("PerfWire426$Frame;->observerSha")
assert all(token in screen for token in ("getPeerCredentials","getUid()","getPid()","PerfCorrectness426;->needsObserver","PerfAggregate426;->record","requireEpoch424"))
assert all(not n.startswith(("com/playforge/playforge/LiveDelta415","com/playforge/playforge/LiveScreen416","com/playforge/playforge/ProductionScreen425")) for n in res)
for n in ("LiveDeltaCalTimed426-IA","LiveDeltaPerfTimed426-IA"):
    assert text(n)==".class public final synthetic Lcom/playforge/playforge/"+n+";\n.super Ljava/lang/Object;\n.source \"D8$$SyntheticClass\"\n"
import xml.etree.ElementTree as ET
for name,count in (("PerfFixture426Test",5),("PerfAggregate426Test",7),("PerfAdmission426Test",2),("PerfGuestEvidence426Test",5)):
    x=ET.parse(src/(name+".xml")).getroot()
    assert x.attrib["tests"]==str(count) and x.attrib["failures"]==x.attrib["errors"]==x.attrib["skipped"]=="0",x.attrib
print("PF429_STRICT_EXACT_SOURCE_FIXED_DIAGNOSTIC_RETAINED_DEX_OK",len(res))
