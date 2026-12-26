#!/usr/bin/env python3
"""PF421 strict approval of actual retained disassembly and exact source replay.
Requires a separately completed human/agent review manifest pinning every residual,
including exact non-scope exceptions. Inventory output alone is never approval."""
import hashlib,json,pathlib,re,shutil,subprocess,sys,tempfile
d,src,review_path,overlay,capsule_size,capsule_sha=sys.argv[1:]
d,src,review_path,overlay=map(pathlib.Path,(d,src,review_path,overlay))
size=int(capsule_size);assert 0<size<=1024*1024 and re.fullmatch(r"[0-9a-f]{64}",capsule_sha)
def sha(b):return hashlib.sha256(b).hexdigest()
def fsha(p):return sha(p.read_bytes())
def J(p):return json.loads(p.read_text())
review=J(review_path)
assert review["review_version"]==421
for n in ("dex-inventory.json","dex-relocation-proof.json","unmatched-old-collision-aliases.json"):
    assert fsha(d/n)==review["evidence_sha256"][n],n
p=J(d/"dex-inventory.json");q=J(d/"dex-relocation-proof.json")
assert p["residual"]==review["residual"]
for k in ("old_classes","new_classes","exact_relocated_classes","mapped_methods","exact_debug_remaps","unchanged_semantic"):
    assert p[k]==review["inventory"][k],k
assert p["old_classes"]==9617 and p["new_classes"]>=p["old_classes"]
assert p["relocation_failures"] in ([],0) and q["failures"]==[]
assert len(q["classes"])==p["exact_relocated_classes"] and len(q["methods"])==p["mapped_methods"]
assert all(x["exact"] for x in q["classes"]+q["methods"])
assert len({x["old"] for x in q["classes"]})==len({x["new"] for x in q["classes"]})==len(q["classes"])
assert len({tuple(x["old"]) for x in q["methods"]})==len({tuple(x["new"]) for x in q["methods"]})==len(q["methods"])
assert J(d/"unmatched-old-collision-aliases.json")==review["aliases"]
assert q["unmatched_old_classes"]==review["unmatched_old_classes"] and q["unmatched_new_classes"]==review["unmatched_new_classes"]
assert q["unmatched_old_methods"]==review["unmatched_old_methods"] and q["unmatched_new_methods"]==review["unmatched_new_methods"]
changed={"FixedSession315.kt","LiveScreen416.kt","SelectedDesktopSession395.kt"}
added_k={"LiveStop421.kt"}
added_tests={"LiveStop421Test.kt"}
added_j=set()
old={f.name:f for f in (src/"old-kotlin").glob("*.kt")}
new={f.name:f for f in (src/"new-kotlin").glob("*.kt")}
assert set(new)==set(old)|added_k|added_tests
assert {n for n in old if old[n].read_bytes()!=new[n].read_bytes()}==changed
assert all(new[n].read_bytes()==(src/"generated-kotlin"/n).read_bytes() for n in new)
assert {n:fsha(f) for n,f in sorted(old.items())}==review["old_kotlin_sha256"]
assert {n:fsha(f) for n,f in sorted(new.items())}==review["new_kotlin_sha256"]
assert {n:fsha(src/"generated-java"/n) for n in ("LiveDelta415.java","LiveFrame414.java")}==review["new_java_sha256"]
assert (src/"generated-java"/"LiveFrame414.java").read_bytes()==(overlay.parent/"pf414-live-display/LiveFrame414.java").read_bytes()
assert (src/"generated-java"/"LiveDelta415.java").read_bytes()==(overlay.parent/"pf416-live-screen/LiveDelta415.java").read_bytes()
for n in ("LiveStop421.kt","LiveStop421Test.kt"):
    assert new[n].read_bytes()==(overlay/n).read_bytes(),n
# Exact source replay from prior signed sources, independent of the compiler's delta summary.
with tempfile.TemporaryDirectory() as temp:
    k=pathlib.Path(temp)/"k";t=pathlib.Path(temp)/"t";k.mkdir();t.mkdir()
    for n,f in old.items():shutil.copyfile(f,(t if n.endswith("Test.kt") else k)/n)
    subprocess.run([sys.executable,"-B",str(overlay/"patch_live_stop421.py"),str(k),str(t),str(size),capsule_sha],check=True)
    for n in changed|added_k|added_tests:
        assert (t if n.endswith("Test.kt") else k).joinpath(n).read_bytes()==new[n].read_bytes(),n
root="app/src/main/kotlin/com/playforge/playforge/";test="app/src/test/java/com/playforge/playforge/";java="app/src/main/java/com/playforge/playforge/"
sd=J(src/"source-delta421.json")
assert set(sd["changed"])=={root+n for n in changed}
assert set(sd["added"])=={root+n for n in added_k}|{test+n for n in added_tests}|{java+n for n in added_j}
assert sd["unchanged"]>0
assert "PF414_JAVA_STRICT_FRAME_AND_VIEWPORT_TESTS_PASS count=23" in (src/"PF414-wire-regression.txt").read_text()
assert "PF415_JAVA_STRICT_KEYFRAME_DELTA_TESTS_PASS count=32" in (src/"PF415-wire-regression.txt").read_text()
assert "BUILD SUCCESSFUL" in (src/"compile.log").read_text()
assert "BUILD SUCCESSFUL" in (src/"android-shell-build.log").read_text()
assert not re.search(r"(?m)^> Task .*?compileFlutterBuildDebug(?:$| )",(src/"android-shell-build.log").read_text())
# Shell CMake helper tasks may run. Repack independently retains every original native entry and compressed stream unchanged; shell native outputs are never selected.
# Exact residual body pins and separately explained exceptions; no class wildcard approval.
scope={n.removesuffix(".kt") for n in changed|added_k}|{"LiveStopCause421","LiveStopRequested421","ProductionScreen421"}
res=p["residual"];issues=review["explicit_residual_exceptions"];notes=review["residual_review_notes"]
assert set(notes)==set(res) and all(isinstance(v,str) and len(v.strip())>=20 for v in notes.values())
texts={}
for n,v in res.items():
    assert n.startswith("com/playforge/playforge/") and n.endswith(".smali"),n
    rootname=n.rsplit("/",1)[1].split("$",1)[0].removesuffix(".smali")
    x=(d/"class-diffs"/(v["key"]+".old")).read_text();y=(d/"class-diffs"/(v["key"]+".new")).read_text()
    assert sha(x.encode())==v["old_sha256"] and sha(y.encode())==v["new_sha256"],n
    if rootname not in scope or not(v["methods"] or v["fields"]):
        assert n in issues and issues[n]["old_sha256"]==v["old_sha256"] and issues[n]["new_sha256"]==v["new_sha256"] and len(issues[n]["reason"].strip())>=30,n
    else:assert n not in issues,n
    texts[n.rsplit("/",1)[-1]]=y
assert set(issues)=={n for n,v in res.items() if n.rsplit("/",1)[1].split("$",1)[0].removesuffix(".smali") not in scope or not(v["methods"] or v["fields"])}
# Exact compiled route, new production proof and truthful user stop.
def text(n):return texts[n+".smali"]
fixed=text("FixedSession315");selected=text("SelectedDesktopSession395");state=text("SelectedDesktopSession395$State");screen=text("LiveScreen416")
for token in ('LiveScreen416','DesktopGameRoute416','DesktopGameRoute395','library416/live-screen-delta.bin','library421/production-screen-delta.bin','PF421_ANDROID_EXACT_ADDITIVE_PRODUCTION_CAPSULE_OK','PF421_ANDROID_LIVE_TERMINATION_FACTS','PF416_ANDROID_REAL_720P_SURFACE_AND_GUEST_TERMINAL_VERIFIED_NO_GAME_CERTIFICATION'):
    assert token in fixed,token
assert "LiveStopCause421;->BACKGROUND" in selected
assert "LiveStopCause421;->USER_PREFLIGHT" in state
assert "LiveStopCause421;->USER_LIVE_BUTTON" in screen and "ProductionScreen421;->verify" in screen
prod=text("ProductionScreen421")
for token in ("PF418_SHM_READY","PF418_WINE_UID_SHM_ATTACH_DENIED","PF420_CAPTURE_PACING","PF418_ROOT_SHM_ID_GONE"):
    assert token in prod,token
assert "USER_STOP_SESSION_INCOMPLETE" in text("LiveStop421$Snapshot")
import xml.etree.ElementTree as ET
x=ET.parse(src/"LiveStop421Test.xml").getroot()
assert x.attrib["tests"]=="16" and x.attrib["failures"]==x.attrib["errors"]==x.attrib["skipped"]=="0",x.attrib
print("PF421_STRICT_EXACT_SOURCE_ADDITIVE_PRODUCTION_SCREEN_AND_STOP_RETAINED_DEX_OK",len(res))
