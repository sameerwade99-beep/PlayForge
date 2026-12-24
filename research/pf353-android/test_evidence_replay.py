"""Replay the actual PF353 final copy-only evidence tail using exact archived sources.
No APK is rebuilt or claimed in this replay. The direct gate JSON is taken only from the failed run's immutable log."""
import hashlib,json,os,pathlib,re,shutil,subprocess,sys,zipfile
P=pathlib.Path
root=P(sys.argv[1]).resolve()
d=root/"pf353-production";work=root/"replay-app";dest=root/"preview353-diagnostic"
work.mkdir();dest.mkdir()
old=P("research/pf353-android/preview-353-evidence-reviewed.yml").read_text()
failed=P(sys.argv[2]).read_text()
a='for f in patch_production.py LibraryVirgl353.kt.in LibraryVirgl353Test.kt protected_delta.py test_protected_delta.py; do'
b='for f in patch_production.py LibraryVirgl353.kt.in LibraryVirgl353Test.kt protected_delta.py test_protected_delta.py pack_evidence.py; do'
assert failed.count(a)==1
expected=failed.replace(a,b)
a='          python3 - "$old" <<\'PY\'\n          import hashlib,sys,zipfile\n          def protected(z):'
b='          python3 -B - "$old" <<\'PY\'\n          import hashlib,sys,zipfile\n          def protected(z):'
assert expected.count(a)==1;expected=expected.replace(a,b)
start='          cp "$d/protected-delta.json" "$d/native/manifest.json" "$out/"'
end='          mkdir "$dest/android343-source"'
i=expected.index(start);j=expected.index(end,i)
replacement='          python3 -B "$d/stage/research/pf353-android/pack_evidence.py" "$d" "$out" test/game_library353_viewport_test.dart\n          (cd "$out"; sha256sum --strict -c EVIDENCE_SHA256SUMS)\n'
expected=expected[:i]+replacement+expected[j:]
assert old==expected,"An unrelated workflow gate changed"
print("PF353_ALL_ORIGINAL_BUILD_SIGNING_PROTECTED_AND_OUTER_ARCHIVE_GATES_UNCHANGED")
# Immutable real prior-run proof for copy test only. No new candidate proof is manufactured.
log=(root/"actual-failed-job.log").read_text()
rows=re.findall(r'(?m)^\S+ PF353_EXACT_DIRECT_SIGNED_PF352_ADDITIVE_PROTECTED_DELTA_OK (\{.*\})$',log)
assert len(rows)==1
delta=json.loads(rows[0]);assert delta["unchanged_protected_count"]==292
assert "cp: -r not specified; omitting directory" in log and "__pycache__" in log
(d/"protected-delta.json").write_text(json.dumps(delta,indent=2)+"\n")
# Recover exactly the old evidence copies used by the following unchanged shell tail.
mapping={
 "android343-source/integrate.py":"pf343/integrate.py",
 "android343-source/patch338.py":"patch338.py",
 "android343-source/WineVirgl343.kt":"replay-app/android/app/src/main/kotlin/com/playforge/playforge/WineVirgl343.kt",
 "android340-unified-source/apk-size-audit.json":"apk-size-audit.json",
 "pf348-renderer-evidence/pf352-protected-delta.json":"pf352-protected-delta.json",
 "pf348-renderer-evidence/pf348-patch-finish.py":"pf348-patch-finish.py",
 "historical-review/original212.log":"pf212-original-review/original212.log",
 "historical-review/original345.log":"pf212-original-review/original345.log",
 "historical-review/pf348-history216-manifest.json":"pf348-history216/manifest.json",
 "historical-review/pf348-history216-verify.py":"pf348-history216/verify.py",
 "historical-review/original216.log":"pf348-history216/original216.log",
 "historical-review/signed347.log":"pf348-history216/signed347.log",
 "historical-review/original172-host-job.log":"wine11-172-arm64-evidence/original172-host-job.log",
 "historical-review/pf345-original-job.log":"wine11-172-arm64-evidence/pf345-original-job.log",
}
for n in ("integrate.py","unified_diagnostics_340.dart","panel.dart.inc","unified_diagnostics_340_test.dart","DEVICE_EVIDENCE.md"):mapping["android340-unified-source/"+n]="pf340-unified/"+n
for n in ("manifest.json","linktrace.patch","shader.patch","shader-key.patch","candidate-elf.txt","ndk.txt","apk-pins.tsv","signature.txt","original-renderer-pin.txt","original-engine-pin.txt","native-delta.json"):mapping["pf348-renderer-evidence/"+n]="pf348-renderer-evidence/"+n
for n in ("oldmesa.zip","oldmesa-section.log","PF351-user-report-scope.md","actual-stage-replay.zip"):mapping["pf348-renderer-evidence/"+n]="pf352-oldmesa-evidence/"+n
for n in ("prepare348.py","prepare349.py","prepare352.py","stage_renderer.py"):mapping["pf348-renderer-evidence/"+n]="pf343/"+n
with zipfile.ZipFile(root/"signed352-source.zip") as z:
    for source,target in mapping.items():
        assert z.namelist().count(source)==1,source
        f=root/target;f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(z.read(source))
# Use the current exact independently replayed protection scripts, not a pretend new build.
for source,target in (("finish-preview-338.sh","finish-preview-338.sh"),("verify-preview-338-addon.sh","verify-preview-338-addon.sh"),("verify-pf349.py","verify-pf352-predecessor.py")):
    shutil.copyfile(d/"protection"/source,root/target)
(root/"pf348-finish-patched.sha256").write_text("".join(f"{hashlib.sha256((root/n).read_bytes()).hexdigest()}  {root/n}\n" for n in ("finish-preview-338.sh","verify-preview-338-addon.sh")))
viewport=work/"test/game_library353_viewport_test.dart";viewport.parent.mkdir()
shutil.copyfile("research/pf353-android/game_library353_viewport_test.dart",viewport)
# Intentionally reproduce the precise omitted-directory failure condition and an unrelated regular file.
stage=d/"stage/research/pf353-android"
cache=stage/"__pycache__";cache.mkdir()
(cache/"protected_delta.cpython-312.pyc").write_bytes(b"REPLAY_ONLY_CACHE")
(stage/"unreviewed-extra.txt").write_text("REPLAY_ONLY_UNREVIEWED")
sys.path.insert(0,str(stage))
import pack_evidence
def reject():
    out=root/"negative";out.mkdir()
    try:
        pack_evidence.pack(d,out,viewport)
    except AssertionError:
        assert not list(out.iterdir())
    else:raise AssertionError("invalid input accepted")
    out.rmdir()
f=stage/"LibraryVirgl353Test.kt";backup=stage/"test-backup"
f.rename(backup);reject();f.symlink_to(stage/"protected_delta.py");reject();f.unlink();backup.rename(f)
a=d/"source.zip";raw=a.read_bytes();a.write_bytes(b"X"+raw[1:]);reject();a.write_bytes(raw)
bad=d/"protected-delta.json";raw=bad.read_bytes();bad.write_text(json.dumps({**delta,"unchanged_protected_count":291}));reject();bad.write_bytes(raw)
print("PF353_EVIDENCE_COPY_REJECTS_MISSING_SYMLINK_BAD_ARCHIVE_AND_BAD_GATE_JSON")
# Execute the exact complete post-verification tail from the reviewed candidate, including the
# original final whole-evidence SHA256SUMS check. The contents are archived proof only in this replay.
i=old.index('          dest="$RUNNER_TEMP/preview353-diagnostic"\n          mkdir "$dest/pf353-game-virgl-evidence"')
j=old.index("      - name: Retain gated signed preview and source",i)
script="set -euo pipefail\nd=\"$RUNNER_TEMP/pf353-production\"\n"+''.join(line[10:] if line.startswith('          ') else line for line in old[i:j].splitlines(keepends=True))
(root/"actual-post-gate-tail.sh").write_text(script)
subprocess.run(["bash","-n"],input=script,text=True,check=True)
# Clear explicit replay scope label, never upload an APK or treat copied old proofs as newly executed.
(dest/"REPLAY_ONLY.txt").write_text("Copy-only replay using previous signed PF352 source evidence and actual historical failed PF353 direct-gate log. No APK constructed, signed or published by this replay.\n")
subprocess.run(["bash","-c",script],cwd=work,env={**os.environ,"RUNNER_TEMP":str(root)},check=True)
out=dest/"pf353-game-virgl-evidence"
assert not any(p.is_dir() or p.name in ("unreviewed-extra.txt","__pycache__") for p in out.iterdir())
assert (cache/"protected_delta.cpython-312.pyc").read_bytes()==b"REPLAY_ONLY_CACHE"
assert (out/"EVIDENCE_SHA256SUMS").is_file()
assert (dest/"SHA256SUMS").is_file()
subprocess.run(["sha256sum","--strict","-c","SHA256SUMS"],cwd=dest,check=True)
print("PF353_ACTUAL_FINAL_POST_GATE_COPY_AND_ARCHIVE_CHECK_REPLAY_OK")
