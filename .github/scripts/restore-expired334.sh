#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
ref=72e5b21b4331028f4adf4896a4cb3c1b9dcb9069
gh api "repos/$repo/actions/runs/50772964061" | jq -e --arg ref "$ref" '.conclusion=="success" and .head_sha==$ref'
gh api "repos/$repo/actions/jobs/156679961076" | jq -e '.conclusion=="success" and ([.steps[]|select(.number==90 or .number==91 or .number==92 or .number==120 or .number==121 or .number==141 or .number==142 or .number==154 or .number==155)]|length==9 and all(.[];.conclusion=="success"))'
gh api "repos/$repo/actions/artifacts/17430425843" | jq -e '.workflow_run.id==50772964061 and .expired==false and .name=="playforge-331-mttcg-library-build-only" and .size_in_bytes==3556024737 and .digest=="sha256:641f96c512147f3c16ee63f9ba8a7a4c25fff763627c566ccedcfda78710ff7d"'
archive="$RUNNER_TEMP/retained-331-recovery.zip"
recovery="$RUNNER_TEMP/retained-331-recovery"
candidate="$RUNNER_TEMP/large-sync-candidate"
fixture="$RUNNER_TEMP/wine11-170-fixture"
mkdir "$recovery" "$candidate" "$fixture"
curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 3556024737 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17430425843/zip" -o "$archive"
test "$(stat -c %s "$archive")" = 3556024737
echo "641f96c512147f3c16ee63f9ba8a7a4c25fff763627c566ccedcfda78710ff7d  $archive" | sha256sum -c -
unzip -p "$archive" SHA256SUMS > "$recovery/SHA256SUMS"
for member in PlayForge-preview-331.apk qemu-large-sync-corresponding-source.tar.xz qemu-large-sync-build-recipe.yml qemu-large-sync-manifest.json wine11-170-manifest.json wine11-170-bootstrap-source.txt; do
    unzip -p "$archive" "$member" > "$recovery/$member"
    test -s "$recovery/$member"
    awk -v member="$member" '$2==("./" member) || $2==member {print; count++} END {if(count!=1) exit 1}' "$recovery/SHA256SUMS" > "$recovery/member.sha256"
    (cd "$recovery"; sha256sum -c member.sha256)
done
apk="$recovery/PlayForge-preview-331.apk"
echo "7659409f2ab6f1e3e5d6eb3e502ef507be81c8777b63d6bb2fe1ddd3cbf684fc  $apk" | sha256sum -c -
test "$(stat -c %s "$apk")" = 1147060714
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
printf '%s\n' '166 candidate/review and 170 root fixture expired. Recovered exact previously signed 331 binary, notices, source, bootstrap and four independently pinned boot inputs from hash-pinned successful build archive; original raw root image is not bundled or freshly rehashed. No independent re-review or new root-disk proof claimed. Existing runtime root pins and all later APK/diagnostic checks remain mandatory.' >> "$GITHUB_STEP_SUMMARY"
echo PF334_EXACT_331_LARGE_SYNC_AND_WINE_BOOTSTRAP_RECOVERED
rm -rf "$archive" "$recovery"
