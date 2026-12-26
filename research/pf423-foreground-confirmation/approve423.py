#!/usr/bin/env python3
"""PF423 strict approval of actual retained disassembly and exact source replay.
Requires a separately completed human/agent review manifest pinning every residual,
including exact non-scope exceptions. Inventory output alone is never approval."""
import hashlib,json,pathlib,re,shutil,subprocess,sys,tempfile
d,src,review_path,overlay=sys.argv[1:]
d,src,review_path,overlay=map(pathlib.Path,(d,src,review_path,overlay))
def sha(b):return hashlib.sha256(b).hexdigest()
def fsha(p):return sha(p.read_bytes())
def J(p):return json.loads(p.read_text())
review=J(review_path)
assert review["review_version"]==423
for n in ("dex-inventory.json","dex-relocation-proof.json","unmatched-old-collision-aliases.json"):
    assert fsha(d/n)==review["evidence_sha256"][n],n
p=J(d/"dex-inventory.json");q=J(d/"dex-relocation-proof.json")
assert p["residual"]==review["residual"]
for k in ("old_classes","new_classes","exact_relocated_classes","mapped_methods","exact_debug_remaps","unchanged_semantic"):
    assert p[k]==review["inventory"][k],k
assert p["old_classes"]==9622 and p["new_classes"]>=p["old_classes"]
assert p["relocation_failures"] in ([],0) and q["failures"]==[]
assert len(q["classes"])==p["exact_relocated_classes"] and len(q["methods"])==p["mapped_methods"]
assert all(x["exact"] for x in q["classes"]+q["methods"])
assert len({x["old"] for x in q["classes"]})==len({x["new"] for x in q["classes"]})==len(q["classes"])
assert len({tuple(x["old"]) for x in q["methods"]})==len({tuple(x["new"]) for x in q["methods"]})==len(q["methods"])
assert J(d/"unmatched-old-collision-aliases.json")==review["aliases"]
assert q["unmatched_old_classes"]==review["unmatched_old_classes"] and q["unmatched_new_classes"]==review["unmatched_new_classes"]
assert q["unmatched_old_methods"]==review["unmatched_old_methods"] and q["unmatched_new_methods"]==review["unmatched_new_methods"]
changed={"GameLibrary301.kt","LiveScreen416.kt"}
added_k={"SelectedLaunch422.kt"}
added_tests={"SelectedLaunch422Test.kt"}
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
for n in ("SelectedLaunch422.kt","SelectedLaunch422Test.kt"):
    assert new[n].read_bytes()==(overlay/n).read_bytes(),n
# Exact source replay from prior signed sources, independent of the compiler's delta summary.
with tempfile.TemporaryDirectory() as temp:
    k=pathlib.Path(temp)/"k";t=pathlib.Path(temp)/"t";k.mkdir();t.mkdir()
    for n,f in old.items():shutil.copyfile(f,(t if n.endswith("Test.kt") else k)/n)
    subprocess.run([sys.executable,"-B",str(overlay/"patch_keep_screen422.py"),str(k),str(t)],check=True)
    for n in changed|added_k|added_tests:
        assert (t if n.endswith("Test.kt") else k).joinpath(n).read_bytes()==new[n].read_bytes(),n
root="app/src/main/kotlin/com/playforge/playforge/";test="app/src/test/java/com/playforge/playforge/";java="app/src/main/java/com/playforge/playforge/"
sd=J(src/"source-delta423.json")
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
scope={n.removesuffix(".kt") for n in changed|added_k}|{"LiveAwake422"}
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
# Actual DEX contains the distinct selected vs synthetic confirmation and
# foreground Surface-holder awake lifecycle; old guest and execution untouched.
def text(n):return texts[n+".smali"]
lib=text("GameLibrary301");screen=text("LiveScreen416");sel=text("SelectedLaunch422");awake=text("LiveAwake422")
for token in ("SelectedLaunch422;->mode","SelectedLaunch422;->basename","SelectedLaunch422$Mode;->getGraphicsOnly","PF390-fixture.exe","Uri;->EMPTY","runDirectGame355","RadioGroup;->check(I)V"):
    assert token in lib,token
assert "Run graphics test only" in text("SelectedLaunch422$Mode")
assert "will NOT run" in text("SelectedLaunch422$Mode")
for token in ("LiveAwake422","SurfaceHolder;->setKeepScreenOn"):
    assert token in screen,token
assert "LiveAwake422;->update" in text("LiveScreen416$show$1$2")
assert "LiveAwake422;->destroyed" in text("LiveScreen416$show$1$2")
import xml.etree.ElementTree as ET
x=ET.parse(src/"SelectedLaunch422Test.xml").getroot()
assert x.attrib["tests"]=="10" and x.attrib["failures"]==x.attrib["errors"]==x.attrib["skipped"]=="0",x.attrib
print("PF423_STRICT_EXACT_SOURCE_FOREGROUND_KEEP_SCREEN_SELECTION_RETAINED_DEX_OK",len(res))
