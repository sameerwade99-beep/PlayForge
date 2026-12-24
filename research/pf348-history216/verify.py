#!/usr/bin/env python3
"""Revalidate historical PF216 evidence from two completed pinned jobs.
No files from the expired artifact are generated, imported or consumed."""
import json, pathlib, re, sys, hashlib
d=pathlib.Path(sys.argv[1])
def lines(n):
    return [re.sub(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z ","",l) for l in (d/n).read_text(encoding="utf-8-sig",errors="strict").splitlines()]
def exact(rows,marker):
    assert rows.count(marker)==1,(marker,rows.count(marker))
def payload(rows,prefix):
    m=[l[len(prefix):] for l in rows if l.startswith(prefix)]
    assert len(m)==1,(prefix,len(m))
    return json.loads(m[0])
a=lines("original216.log")
b=lines("signed347.log")
for marker in (
    "PLAYFORGE_216_PREVIEW_BEFORE_TOUCH_OK index=20",
    "GUI202_HD720_BOOTSTRAP_BYTES=23738019",
    "3edea3d5da086301fe48fc34e860b5bbef36d2266cf7f84933ea0d4c3e8c3da6  gui216-preview-before-touch-bootstrap.cpio.gz",
    "PLAYFORGE_216_PREVIEW_BEFORE_TOUCH_BOOTSTRAP_READY",
    "Artifact wine11-freedoom-216-preview-before-touch-report.zip successfully finalized. Artifact ID 16359881252",
    "SHA256 digest of uploaded artifact zip is 8cad82cd6c2cfcf9625a08077da23fa1d9a309d0657dfac98eb5180bab515f36"):
    exact(a,marker)
stream=payload(a,"PLAYFORGE_214_INTERACTIVE_STREAM_MATCH_OK ")
demo=payload(a,"PLAYFORGE_208_LIVE_BINARY_ONLY_MATCH_OK ")
movement=payload(a,"PLAYFORGE_198_PRESS_RELEASE_OK ")
assert (stream["width"],stream["height"],stream["interactive_frames"],stream["unique_rgb"])==(1280,720,8,8)
assert stream["overlap_frame_indices"]==list(range(21,28))
assert (demo["width"],demo["height"],demo["frames"])==(1280,720,20)
counts=movement["hold_tics"]
assert len(counts)==5 and all(3<=n<=90 for n in counts) and counts[1]>=counts[0]+15 and counts[1]>=2*counts[0]
assert counts==[7,28,10,12,21]
assert len(movement["commands"])==5 and len(set(movement["rgb_sha256"]))==6
assert movement["record_sha256"]==movement["transport_record_sha256"]=="fa80639dab0af16670789a2becedacd007ebc57a42dc4d6aab7e2b0fffc927c2"
for marker in (
    "- wine11-freedoom-216-preview-before-touch-report (ID: 16359881252, Size: 31915397, Expected Digest: sha256:8cad82cd6c2cfcf9625a08077da23fa1d9a309d0657dfac98eb5180bab515f36)",
    "SHA256 digest of downloaded artifact is 8cad82cd6c2cfcf9625a08077da23fa1d9a309d0657dfac98eb5180bab515f36",
    "gui216-preview-before-touch-bootstrap.cpio.gz: OK",
    "PLAYFORGE_217_PINNED_216_EVIDENCE_OK",
    "Application ID and upgrade version verified: ('com.playforge.playforge', 310) ('com.playforge.playforge', 347)",
    "PF347_PRESERVES_PF339_PROTECTED_APK_BYTES"):
    exact(b,marker)
assert b.count("V2 Signer: certificate SHA-256 digest: 6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477")>=1
assert b.index("PLAYFORGE_217_PINNED_216_EVIDENCE_OK")<b.index("PF347_PRESERVES_PF339_PROTECTED_APK_BYTES")
m={"scope":"Original completed 216 host proof and signed PF347 independent verification only; expired ZIP not reconstructed, not a new execution or current device result","original_run":48454940346,"original_job":148840759135,"original_commit":"a5c70f6637d92f27f28db417fa3a66b4e092c1b8","original_artifact":16359881252,"original_artifact_sha256":"8cad82cd6c2cfcf9625a08077da23fa1d9a309d0657dfac98eb5180bab515f36","prior_build_run":51481091312,"prior_build_job":159094539167,"prior_build_commit":"24727a5b66eaac4f9c78f7a12dc1401768ce58d4","prior_apk_artifact":17729470933,"prior_apk_sha256":"76933db9ed2cb9c8d6ff087b6e16ab27d9a63fc91296d30fcd82941b212e3aa5","original_log_sha256":hashlib.sha256((d/"original216.log").read_bytes()).hexdigest(),"prior_log_sha256":hashlib.sha256((d/"signed347.log").read_bytes()).hexdigest(),"frames":8,"overlap":7,"baseline_frames":20,"hold_tics":counts}
(d/"manifest.json").write_text(json.dumps(m,indent=2)+"\n")
print("PF348_HISTORICAL_216_ORIGINAL_AND_SIGNED_PF347_REVERIFIED",json.dumps(m,sort_keys=True))
