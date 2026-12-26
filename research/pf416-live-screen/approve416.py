#!/usr/bin/env python3
"""PF416 strict approval of actual retained disassembly and exact source replay.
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
assert review["review_version"]==416
for n in ("dex-inventory.json","dex-relocation-proof.json","unmatched-old-collision-aliases.json"):
    assert fsha(d/n)==review["evidence_sha256"][n],n
p=J(d/"dex-inventory.json");q=J(d/"dex-relocation-proof.json")
assert p["residual"]==review["residual"]
for k in ("old_classes","new_classes","exact_relocated_classes","mapped_methods","exact_debug_remaps","unchanged_semantic"):
    assert p[k]==review["inventory"][k],k
assert p["old_classes"]==9591 and p["new_classes"]>=p["old_classes"]
assert p["relocation_failures"] in ([],0) and q["failures"]==[]
assert len(q["classes"])==p["exact_relocated_classes"] and len(q["methods"])==p["mapped_methods"]
assert all(x["exact"] for x in q["classes"]+q["methods"])
assert len({x["old"] for x in q["classes"]})==len({x["new"] for x in q["classes"]})==len(q["classes"])
assert len({tuple(x["old"]) for x in q["methods"]})==len({tuple(x["new"]) for x in q["methods"]})==len(q["methods"])
assert J(d/"unmatched-old-collision-aliases.json")==review["aliases"]
assert q["unmatched_old_classes"]==review["unmatched_old_classes"] and q["unmatched_new_classes"]==review["unmatched_new_classes"]
assert q["unmatched_old_methods"]==review["unmatched_old_methods"] and q["unmatched_new_methods"]==review["unmatched_new_methods"]
changed={"FixedSession315.kt","GameLibrary301.kt","SelectedDesktopSession395.kt","DirectChoiceStyle394.kt"}
added_k={"DesktopGameRoute416.kt","LiveScreen416.kt","LiveScreenExit416.kt"}
added_tests={"DesktopGameRoute416Test.kt","LiveScreenExit416Test.kt","LiveScreenMode416Test.kt"}
added_j={"LiveFrame414.java","LiveDelta415.java"}
old={f.name:f for f in (src/"old-kotlin").glob("*.kt")}
new={f.name:f for f in (src/"new-kotlin").glob("*.kt")}
assert set(new)==set(old)|added_k|added_tests
assert {n for n in old if old[n].read_bytes()!=new[n].read_bytes()}==changed
assert all(new[n].read_bytes()==(src/"generated-kotlin"/n).read_bytes() for n in new)
assert {n:fsha(f) for n,f in sorted(old.items())}==review["old_kotlin_sha256"]
assert {n:fsha(f) for n,f in sorted(new.items())}==review["new_kotlin_sha256"]
assert {n:fsha(src/"generated-java"/n) for n in sorted(added_j)}==review["new_java_sha256"]
assert (src/"generated-java"/"LiveFrame414.java").read_bytes()==(overlay.parent/"pf414-live-display/LiveFrame414.java").read_bytes()
assert (src/"generated-java"/"LiveDelta415.java").read_bytes()==(overlay/"LiveDelta415.java").read_bytes()
for n in ("LiveScreen416.kt","LiveScreenExit416.kt","LiveScreenExit416Test.kt","LiveScreenMode416Test.kt"):
    assert new[n].read_bytes()==(overlay/n).read_bytes(),n
# Exact source replay from prior signed sources, independent of the compiler's delta summary.
with tempfile.TemporaryDirectory() as temp:
    k=pathlib.Path(temp)/"k";t=pathlib.Path(temp)/"t";k.mkdir();t.mkdir()
    for n,f in old.items():shutil.copyfile(f,(t if n.endswith("Test.kt") else k)/n)
    subprocess.run([sys.executable,"-B",str(overlay/"patch_live416.py"),str(k),str(t),str(size),capsule_sha],check=True)
    for n in changed|{"DesktopGameRoute416.kt","DesktopGameRoute416Test.kt"}:
        assert (t if n.endswith("Test.kt") else k).joinpath(n).read_bytes()==new[n].read_bytes(),n
root="app/src/main/kotlin/com/playforge/playforge/";test="app/src/test/java/com/playforge/playforge/";java="app/src/main/java/com/playforge/playforge/"
sd=J(src/"source-delta416.json")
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
scope={n.removesuffix(".kt") for n in changed|added_k}|{n.removesuffix(".java") for n in added_j}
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
# The actual compiled residual must contain the reviewed mode boundary and real
# guest surface/peer transport, not a metadata-only marker.
def text(n):return texts[n+".smali"]
fixed=text("FixedSession315");lib=text("GameLibrary301")
for token in ('LiveScreen416','DesktopGameRoute416','DesktopGameRoute395','library416/live-screen-delta.bin','PF416_ANDROID_PRIVATE_LIVE_SCREEN_TRANSPORT_STARTED','PF416_ANDROID_REAL_720P_SURFACE_AND_GUEST_TERMINAL_VERIFIED_NO_GAME_CERTIFICATION'):
    assert token in fixed,token
assert "Live Screen 720p + Zink Desktop Adreno" in lib and "Run selected game + Zink Desktop Adreno" in lib
assert "RadioGroup;->check(I)V" in lib
all_live="\n".join(y for n,y in texts.items() if n.startswith("LiveScreen416"))
for token in ("LocalSocket;->getPeerCredentials", "Credentials;->getUid", "Credentials;->getPid", "Os;->poll", "SurfaceHolder;->lockHardwareCanvas", "SurfaceHolder;->unlockCanvasAndPost", "LiveDelta415;->read", "LiveDelta415;->respond"):
    assert token in all_live,token
for n in ("LiveFrame414","LiveDelta415","LiveScreen416","LiveScreenExit416","DesktopGameRoute416"):
    assert any(k==n+".smali" for k in texts),n
print("PF416_STRICT_EXACT_SOURCE_EXPLICIT_SIXTH_MODE_REAL_SURFACE_SCOPE_RETAINED_DEX_OK",len(res))
