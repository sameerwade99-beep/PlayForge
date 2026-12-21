#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
ref=72e5b21b4331028f4adf4896a4cb3c1b9dcb9069
gh api "repos/$repo/actions/runs/50772964061" | jq -e --arg ref "$ref" '.conclusion=="success" and .head_sha==$ref'
gh api "repos/$repo/actions/jobs/156679961076" | jq -e '.conclusion=="success" and ([.steps[]|select(.number==90 or .number==91 or .number==92 or .number==120 or .number==121 or .number==141 or .number==142 or .number==154 or .number==155)]|length==9 and all(.[];.conclusion=="success"))'
ref334=06466cfdc864faa8f8c1f199ef94be8991d26f71
gh api "repos/$repo/actions/runs/50817259770" | jq -e --arg ref "$ref334" '.conclusion=="success" and .head_sha==$ref'
gh api "repos/$repo/actions/jobs/156830369447" | jq -e '.conclusion=="success" and ([.steps[]|select(.number==90 or .number==118 or .number==122 or .number==124 or .number==126 or .number==128 or .number==138 or .number==139 or .number==151 or .number==152 or .number==154 or .number==155)]|length==12 and all(.[];.conclusion=="success"))'
gh api "repos/$repo/actions/artifacts/17447266986" | jq -e '.workflow_run.id==50817259770 and .expired==false and .name=="playforge-334-worker4-library-build-only" and .size_in_bytes==3623316717 and .digest=="sha256:a9b5f9a8e239e831434cca801d2a6c977ca53b9cfceb4ade5b40801b00084fc1"'
archive="$RUNNER_TEMP/retained-334-recovery.zip"
recovery="$RUNNER_TEMP/retained-334-recovery"
candidate="$RUNNER_TEMP/large-sync-candidate"
fixture="$RUNNER_TEMP/wine11-170-fixture"
mkdir "$recovery" "$candidate" "$fixture"
curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 3623316717 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17447266986/zip" -o "$archive"
test "$(stat -c %s "$archive")" = 3623316717
echo "a9b5f9a8e239e831434cca801d2a6c977ca53b9cfceb4ade5b40801b00084fc1  $archive" | sha256sum -c -
unzip -p "$archive" SHA256SUMS > "$recovery/SHA256SUMS"
for member in PlayForge-preview-334.apk qemu-large-sync-corresponding-source.tar.xz qemu-large-sync-build-recipe.yml qemu-large-sync-manifest.json wine11-170-manifest.json wine11-170-bootstrap-source.txt; do
    unzip -p "$archive" "$member" > "$recovery/$member"
    test -s "$recovery/$member"
    awk -v member="$member" '$2==("./" member) || $2==member {print; count++} END {if(count!=1) exit 1}' "$recovery/SHA256SUMS" > "$recovery/member.sha256"
    (cd "$recovery"; sha256sum -c member.sha256)
done
apk="$recovery/PlayForge-preview-334.apk"
echo "ce1f8d908d0af38c3bee5e267ab07fe9f0ee31e6134963ea1d1f50c472a1750e  $apk" | sha256sum -c -
test "$(stat -c %s "$apk")" = 1170159173
apksigner=$(find "$ANDROID_HOME/build-tools" -name apksigner | sort -V | tail -1)
test -x "$apksigner"
"$apksigner" verify --print-certs "$apk" > "$recovery/certs.txt"
grep -F '6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477' "$recovery/certs.txt"
unzip -p "$apk" lib/arm64-v8a/libplayforge_qemu_large_sync.so > "$candidate/qemu-fixed-sync-io-research"
echo "5398e7246f7c5207e88b3c34f9135da3def8f8dda61dede8682af0814d419bb7  $candidate/qemu-fixed-sync-io-research" | sha256sum -c -
test "$(stat -c %s "$candidate/qemu-fixed-sync-io-research")" = 67451840
cp "$recovery/qemu-large-sync-corresponding-source.tar.xz" "$candidate/corresponding-source.tar.xz"
cp "$recovery/qemu-large-sync-build-recipe.yml" "$candidate/build-recipe.yml"
cp "$recovery/qemu-large-sync-manifest.json" "$candidate/manifest.json"
dir=android/app/src/main/jniLibs/arm64-v8a
install -m 755 "$candidate/qemu-fixed-sync-io-research" "$dir/libplayforge_qemu_large_sync.so"
licenses=android/app/src/main/assets/licenses/qemu-large-sync
mkdir -p "$licenses"
for member in COPYING GLib-LGPL-2.1.txt libffi-LICENSE manifest.json fixed-sync-io.patch coroutine-provenance.patch SOURCE.txt; do
    unzip -p "$apk" "assets/licenses/qemu-large-sync/$member" > "$licenses/$member"
    test -s "$licenses/$member"
done
cmp "$candidate/manifest.json" "$licenses/manifest.json"
for member in COPYING GLib-LGPL-2.1.txt libffi-LICENSE; do
    cmp "android/app/src/main/assets/licenses/qemu-tci/$member" "$licenses/$member"
done
cp "$licenses/fixed-sync-io.patch" "$licenses/coroutine-provenance.patch" "$candidate/"
python3 - "$candidate/manifest.json" <<'PY'
import sys,json
m=json.load(open(sys.argv[1]))
assert m["build_commit"]=="fa9f51c22588cbac7766ba17d3e9b4690086fb89"
assert str(m["build_run"])=="47817752631"
assert m["large_disk_exact_size_bytes"]==8589934592 and m["max_sync_request_bytes"]==1048576
assert m["large_disk_same_inode_required"] and m["large_disk_explicit_path_required"]
assert m["cross_thread_restore_rejected"] and not m["fixed_sync_io_default_enabled"]
assert not m["android_policy_changed"] and not m["large_disk_device_execution_verified"]
PY

# 254/255 only consume these four boot inputs; recover exact bytes from both
# previously signed diagnostic copies. This is NOT the original full fixture.
mkdir "$fixture/firmware"
python3 - "$apk" "$fixture" <<'PYBOOT'
import hashlib, pathlib, sys, zipfile
apk, fixture = map(pathlib.Path, sys.argv[1:])
pins = {
    "bzImage": "83c9ad01c3198d234cdf451e416bb10f969c369b04855be1b5bcf9133b0c13cd",
    "firmware/bios-256k.bin": "ae6f6aa973aaccc143f57aa960fb035fd9de4daee4ad0cd713322f8c259e7650",
    "firmware/linuxboot.bin": "1ecfb26c19da9dc00cdec0d0d738db69aeea4f1231c0c0ffc483ff69b3cda6ce",
    "firmware/linuxboot_dma.bin": "9c49e255340c78fc12e54ed043462bca02fb7fca29b7cfab62ff88a5344b6950"
}
with zipfile.ZipFile(apk) as z:
    for target, digest in pins.items():
        member = "kernel" if target == "bzImage" else target
        a = "assets/diagnostic/winevirgl254/" + member
        b = "assets/diagnostic/winevirgl255/" + member
        assert z.namelist().count(a) == z.namelist().count(b) == 1, member
        data = z.read(a)
        assert data == z.read(b) and hashlib.sha256(data).hexdigest() == digest, member
        (fixture/target).write_bytes(data)
(fixture/"PF334_RECOVERED_BOOT_SHA256SUMS").write_text("".join(f"{digest}  {name}\n" for name,digest in pins.items()))
PYBOOT
(cd "$fixture"; sha256sum --strict -c PF334_RECOVERED_BOOT_SHA256SUMS)
echo PF334_WINE170_EXACT_SIGNED_254_255_BOOT_INPUTS_RECOVERED

# The bootstrap, manifest, bootstrap source and four boot inputs were recovered.
# Never simulate the missing raw root image or claim a new root-image hash check.
unzip -p "$apk" assets/diagnostic/wine11-170-bootstrap.bin > "$fixture/root-bootstrap.cpio.gz"
echo "eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26  $fixture/root-bootstrap.cpio.gz" | sha256sum -c -
test "$(stat -c %s "$fixture/root-bootstrap.cpio.gz")" = 1175171
gzip -t "$fixture/root-bootstrap.cpio.gz"
cp "$recovery/wine11-170-manifest.json" "$fixture/android-wine11-170-manifest.json"
cp "$recovery/wine11-170-bootstrap-source.txt" "$fixture/root-bootstrap-init"
python3 - "$fixture/android-wine11-170-manifest.json" <<'PY'
import json,sys
m=json.load(open(sys.argv[1]))
assert m["source_run"]==47805633123 and m["raw_bytes"]==8589934592
assert m["host_raw_test_passed"] and not m["android_wine_execution_verified"]
assert not m["network"] and not m["snapshot"] and m["prepared_prefix"]
PY

# Recover the exact archived GUI inputs from the successful, signed 334 build.
# All original checks remain unchanged. Recover omitted PPM bytes from retained
# serial gzip data and require the original frame manifest hash.
python3 - "$archive" "$apk" "$RUNNER_TEMP" <<'PYGUI'
import base64, gzip, hashlib, json, os, pathlib, re, shutil, sys, zipfile
archive,apk,temp=map(pathlib.Path,sys.argv[1:])
profiles={
    174:("gui","gui",1590264,"a0fead98adc18ac9535896f7fb244f6030b1567ddb326d1476bc1bb69c9b03a9",0),
    178:("gui","gui",1655369,"37bc7b8a90babc9b0aed2ad97f6074f5d67ed1407953817339ad47e66ffa8542",8),
    181:("gui","gui",1655384,"2fdeac362771a9b8b838dd020bfe74eb1a860bbee52bae67ec7c37332f9da2e4",60),
    185:("input","input",1670468,"51091e19b9b3673dcf12875eff84984f9f29ae2f0db1db6d95f893b09e154dfb",60),
}
def sha(data): return hashlib.sha256(data).hexdigest()
with zipfile.ZipFile(archive) as z, zipfile.ZipFile(apk) as a:
    assert z.namelist().count("SHA256SUMS")==1
    sums={}
    for line in z.read("SHA256SUMS").decode().splitlines():
        digest,name=line.split("  ",1)
        name=name.removeprefix("./")
        assert name not in sums and re.fullmatch(r"[0-9a-f]{64}",digest)
        sums[name]=digest
    for n,(suffix,asset_suffix,size,digest,frames) in profiles.items():
        d=temp/f"wine11-{n}-evidence"
        d.mkdir()
        try:
            folder=f"wine11-{n}-{suffix}-evidence/"
            names=["init","init-original","init-gui","pf-gui.c","pf-xwd.c",f"GUI{n}_BOOTSTRAP_SHA256","gui173-guest.log"]
            if frames:
                names+=["frame-manifest.json"]+[f"frame-{i}.png" for i in range(frames)]
            else:
                names+=["gui173-frame.png"]
            if n==185:
                names+=["pf-input.c","libxtst6-copyright.txt","libxtst6_1.2.3-1.1_amd64.deb","input-elf.txt","xtst-elf.txt","xtst-library.sha256"]
            for name in names:
                member=folder+name
                assert z.namelist().count(member)==1 and member in sums,member
                data=z.read(member)
                assert sha(data)==sums[member],member
                (d/name).write_bytes(data)
            member=f"assets/diagnostic/wine11-{n}-{asset_suffix}-bootstrap.bin"
            assert a.namelist().count(member)==1,member
            data=a.read(member)
            assert len(data)==size and sha(data)==digest,member
            (d/f"gui{n}-bootstrap.cpio.gz").write_bytes(data)
            if frames:
                m=json.loads((d/"frame-manifest.json").read_text())
                assert [x["index"] for x in m]==list(range(frames))
                log=re.sub(r'\x1b\[\?25[lh]','',(d/"gui173-guest.log").read_text(errors="replace").replace("\r",""))
                lines=log.splitlines()
                for i,x in enumerate(m):
                    start,end=f"PF_GUI_FRAME_BEGIN {i}",f"PF_GUI_FRAME_END {i}"
                    assert lines.count(start)==lines.count(end)==1
                    left,right=lines.index(start),lines.index(end)
                    assert left<right
                    compressed=base64.b64decode("".join(lines[left+1:right]),validate=True)
                    assert len(compressed)==x["serial_gzip_bytes"]<=65536
                    raw=gzip.decompress(compressed)
                    assert len(raw)==921615 and raw.startswith(b"P6\n640 480\n255\n") and sha(raw)==x["sha256"]
                    assert sha((d/f"frame-{i}.png").read_bytes())==x["png_sha256"]
                    (d/f"frame-{i}.ppm").write_bytes(raw)
            print(f"PF335_EXACT_GUI{n}_ARCHIVED_EVIDENCE_RECOVERED")
            with open(os.environ["GITHUB_ENV"],"a") as f:
                f.write(f"PF335_GUI{n}_RECOVERED=true\n")
        except Exception as exc:
            shutil.rmtree(d)
            if n==174:
                raise
            print(f"PF335_GUI{n}_RECOVERY_UNAVAILABLE: {type(exc).__name__}; use original artifact and unchanged verifier",flush=True)
PYGUI

printf '%s\n' '166 candidate/review and 170 root fixture expired. Recovered exact previously signed 331 binary, notices, source, bootstrap and four independently pinned boot inputs from hash-pinned successful 334 build archive; original raw root image is not bundled or freshly rehashed. No independent re-review or new root-disk proof claimed. Existing runtime root pins and all later APK/diagnostic checks remain mandatory.' >> "$GITHUB_STEP_SUMMARY"
echo PF335_EXACT_334_LARGE_SYNC_AND_WINE_BOOTSTRAP_RECOVERED
printf '%s\n' 'GUI: where recovered, original previously tested bootstrap bytes and evidence from signed 334 archive; restored frame bytes from retained serial data with original hashes. Other GUI inputs still require their original artifacts. No new host execution claimed.' >> "$GITHUB_STEP_SUMMARY"
# The original trace artifacts can expire independently. Recover the exact
# previously reviewed binaries, corresponding sources and retained review data,
# without claiming that the original independent review was executed again.
gh api "repos/$repo/actions/jobs/156830369447" | jq -e '.conclusion=="success" and ([.steps[]|select(.number>=91 and .number<=99)]|length==9 and all(.[];.conclusion=="success"))'
gh api "repos/$repo/actions/runs/50839428429" | jq -e '.conclusion=="success" and .head_sha=="544196f7100b18620841a1f0343f4f68afa54087"'
gh api "repos/$repo/actions/jobs/156907341385" | jq -e '.conclusion=="success" and ([.steps[]|select(.number>=91 and .number<=99)]|length==9 and all(.[];.conclusion=="success"))'
python3 - "$archive" "$apk" "$RUNNER_TEMP" <<'PYTRACE'
import hashlib, json, pathlib, re, shutil, sys, tarfile, zipfile
archive, apk, temp = map(pathlib.Path, sys.argv[1:])
profiles = {
  "owner-trace": ("owner_trace", 67454696, "f8b663e530ab42c9561cc73d7a82231cd522561c9555aab9ea9b530c7c03790e", "f2063ab9af122ec0657583afd49904a5affb2722", 47864431366),
  "io-trace": ("io_trace", 67454320, "bb63a4b5d916b3be3b694b31ff5c2f8c494f7dd24c8bbdbeeacdf17ed79f0841", "cac017bd9febe0db3fa2a7b018ab222a05db6e8c", 47939225278),
  "fragment": ("fragment", 67455840, "4ef21e2d082df86e89b845e53a11104be0147d1130e13f07a2abf60a6aa2f3bb", "e154f0bc5216a084c4d583c2f75114da2f976d0e", 47946544127),
}
def digest(path):
    with path.open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
native=pathlib.Path("android/app/src/main/jniLibs/arm64-v8a")
licenses=pathlib.Path("android/app/src/main/assets/licenses")
with zipfile.ZipFile(archive) as z, zipfile.ZipFile(apk) as a:
    assert z.namelist().count("SHA256SUMS")==1
    sums={}
    for line in z.read("SHA256SUMS").decode().splitlines():
        h,n=line.split("  ",1)
        n=n.removeprefix("./")
        assert n not in sums and re.fullmatch("[0-9a-f]{64}",h)
        sums[n]=h
    def archived(member,target):
        assert z.namelist().count(member)==1 and member in sums, member
        with z.open(member) as src, target.open("xb") as out: shutil.copyfileobj(src,out,1048576)
        assert target.stat().st_size>0 and digest(target)==sums[member], member
    def signed(member,target):
        assert a.namelist().count(member)==1, member
        with a.open(member) as src, target.open("xb") as out: shutil.copyfileobj(src,out,1048576)
        assert target.stat().st_size>0, member
    for label,(engine,size,sha,commit,run) in profiles.items():
        candidate=temp/f"{label}-candidate"
        review=temp/f"{label}-review"
        candidate.mkdir()
        review.mkdir()
        prefix=f"qemu-{label}"
        for name in ("corresponding-source.tar.xz","build-recipe.yml","manifest.json"):
            archived(f"{prefix}-{name}",candidate/name)
        archived(f"{prefix}-symbols.txt",review/"symbols-review.txt")
        binary=candidate/"qemu-fixed-sync-io-research"
        signed(f"lib/arm64-v8a/libplayforge_qemu_{engine}.so",binary)
        assert binary.stat().st_size==size and digest(binary)==sha,label
        m=json.loads((candidate/"manifest.json").read_text())
        assert m["build_commit"]==commit and str(m["build_run"])==str(run), label
        assert m["sha256"]==sha and m["bytes"]==size,label
        required=["cross_thread_restore_rejected","bounded_rejection_backtrace","raw_fallback_first_32_trace","large_disk_same_inode_required","large_disk_explicit_path_required"]
        if label!="owner-trace": required+=["raw_request_metadata_first_32_trace"]
        if label=="fragment": required+=["host_fragment_exact_write_readback"]
        assert all(m[k] is True for k in required),label
        assert m["large_disk_exact_size_bytes"]==8589934592 and m["max_sync_request_bytes"]==1048576
        if label=="fragment": assert m["fixed_fixture_block_max_transfer"]==1048576
        assert not any(m[k] for k in ("android_policy_changed","fixed_sync_io_default_enabled","guest_execution"))
        folder=licenses/prefix
        folder.mkdir()
        paths=["COPYING","GLib-LGPL-2.1.txt","libffi-LICENSE","manifest.json","fixed-sync-io.patch","coroutine-provenance.patch","owner-trace-177.patch","io-trace-177.patch","SOURCE.txt"]
        if label=="fragment": paths+=["fragment-184.patch"]
        for name in paths:
            signed(f"assets/licenses/{prefix}/{name}",folder/name)
        assert (folder/"manifest.json").read_bytes()==(candidate/"manifest.json").read_bytes()
        for name in ("COPYING","GLib-LGPL-2.1.txt","libffi-LICENSE"):
            assert (folder/name).read_bytes()==(licenses/"qemu-tci"/name).read_bytes(),name
        for name in paths:
            if name.endswith(".patch"): shutil.copyfile(folder/name,candidate/name)
        with tarfile.open(candidate/"corresponding-source.tar.xz","r:xz") as t:
            names=["qemu-11.1.4/util/coroutine-sigaltstack.c","qemu-11.1.4/block/file-posix.c"]
            if label=="fragment":names+=["qemu-11.1.4/block/io.c"]
            for name in names:
                member=t.getmember(name)
                assert member.isfile() and member.size>0,name
        if label=="fragment":
            for name in ("fragment-184.patch","fragment-host-positive.log","fragment-host-disabled.log","fragment-host-other.log","fragment-host-symlink.log"):
                archived(name,review/name)
            assert (review/"fragment-184.patch").read_bytes()==(folder/"fragment-184.patch").read_bytes()
        target=native/f"libplayforge_qemu_{engine}.so"
        assert not target.exists(),target
        shutil.copyfile(binary,target)
        target.chmod(0o755)
        print("PF338_EXACT_PREVIOUSLY_REVIEWED_TRACE_RESTORED",label,sha,flush=True)
PYTRACE
printf '%s\n' 'PF338 recovery: original QEMU 177/183/184 trace artifacts may expire. Exact binary sizes and original digests, source archives, manifests, notices and retained review data recovered from authenticated signed PF334 build archive. Original independent reviews were successful; no new independent source comparison or host execution claimed. Unchanged APK protected-payload comparison against signed PF335 is still required.' >> "$GITHUB_STEP_SUMMARY"

rm -rf "$archive" "$recovery"
