#!/usr/bin/env bash
set -euo pipefail
repo="${GITHUB_REPOSITORY:?}"
: "${GH_TOKEN:?}" "${RUNNER_TEMP:?}"
work="$RUNNER_TEMP"
review="$work/review"
fixture="$work/wine-fixture"
mkdir -p "$work/report" "$review/guest" "$review/firmware" "$fixture" "$work/wine11-candidate"
# The exact original reviewed Wine x86_64 build remains available.
rt=sameerwade99-beep/PlayForge-Runtimes
gh api "repos/$rt/actions/runs/47436828733" | jq -e '.conclusion=="success" and .head_sha=="ef8c66ae5f11e1c2984b016bac0ba1c7b1c4e5af"'
gh api "repos/$rt/actions/artifacts/15897288366" | jq -e '.workflow_run.id==47436828733 and .name=="wine11-bookworm-candidate" and .expired==false and .size_in_bytes==464008718 and .digest=="sha256:bbfaebb02514e822e658874e2b7e01d30a01b20ce9d96f79cb6d166c4fc204d6"'
download() {
  local repository="$1" artifact="$2" size="$3" dest="$4"
  curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 900 --max-filesize "$size" \
    -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repository/actions/artifacts/$artifact/zip" -o "$dest"
  test "$(stat -c %s "$dest")" = "$size"
}
check() { echo "$1  $2" | sha256sum -c -; }
download "$rt" 15897288366 464008718 "$work/wine11-original.zip"
check bbfaebb02514e822e658874e2b7e01d30a01b20ce9d96f79cb6d166c4fc204d6 "$work/wine11-original.zip"
unzip -q "$work/wine11-original.zip" -d "$work/wine11-candidate"
(cd "$work/wine11-candidate"; sha256sum -c SHA256SUMS; grep -Fx wine-11.0 wine-version.log)
rm -- "$work/wine11-original.zip"
# Recover only byte-identical boot inputs; the old root is NOT in this APK.
gh api "repos/$repo/actions/runs/50817259770" | jq -e '.conclusion=="success" and .head_sha=="06466cfdc864faa8f8c1f199ef94be8991d26f71"'
gh api "repos/$repo/actions/artifacts/17446073307" | jq -e '.workflow_run.id==50817259770 and .expired==false and .size_in_bytes==1170159173 and .digest=="sha256:ce1f8d908d0af38c3bee5e267ab07fe9f0ee31e6134963ea1d1f50c472a1750e"'
apk="$work/verified-334.apk"
if ! (set -e; download "$repo" 17446073307 1170159173 "$apk" && check ce1f8d908d0af38c3bee5e267ab07fe9f0ee31e6134963ea1d1f50c472a1750e "$apk"); then
  rm -f -- "$apk"
  gh api "repos/$repo/actions/artifacts/17447266986" | jq -e '.workflow_run.id==50817259770 and .expired==false and .size_in_bytes==3623316717 and .digest=="sha256:a9b5f9a8e239e831434cca801d2a6c977ca53b9cfceb4ade5b40801b00084fc1"'
  download "$repo" 17447266986 3623316717 "$work/334-reviewed.zip"
  check a9b5f9a8e239e831434cca801d2a6c977ca53b9cfceb4ade5b40801b00084fc1 "$work/334-reviewed.zip"
  unzip -p "$work/334-reviewed.zip" PlayForge-preview-334.apk > "$apk"
  rm -- "$work/334-reviewed.zip"
fi
test "$(stat -c %s "$apk")" = 1170159173
check ce1f8d908d0af38c3bee5e267ab07fe9f0ee31e6134963ea1d1f50c472a1750e "$apk"
apksigner=$(find "$ANDROID_HOME/build-tools" -name apksigner | sort -V | tail -1)
"$apksigner" verify --print-certs "$apk" > "$work/report/signed334-certs.txt"
grep -F '6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477' "$work/report/signed334-certs.txt"
python3 - "$apk" "$review" "$fixture" <<'PY'
import hashlib, pathlib, sys, zipfile
apk,review,fixture=map(pathlib.Path,sys.argv[1:])
pins={
 "guest/bzImage":("kernel","83c9ad01c3198d234cdf451e416bb10f969c369b04855be1b5bcf9133b0c13cd"),
 "firmware/bios-256k.bin":("firmware/bios-256k.bin","ae6f6aa973aaccc143f57aa960fb035fd9de4daee4ad0cd713322f8c259e7650"),
 "firmware/linuxboot.bin":("firmware/linuxboot.bin","1ecfb26c19da9dc00cdec0d0d738db69aeea4f1231c0c0ffc483ff69b3cda6ce"),
 "firmware/linuxboot_dma.bin":("firmware/linuxboot_dma.bin","9c49e255340c78fc12e54ed043462bca02fb7fca29b7cfab62ff88a5344b6950"),
}
with zipfile.ZipFile(apk) as z:
    for target,(member,digest) in pins.items():
        a="assets/diagnostic/winevirgl254/"+member
        b="assets/diagnostic/winevirgl255/"+member
        assert z.namelist().count(a)==z.namelist().count(b)==1
        data=z.read(a)
        assert data==z.read(b) and hashlib.sha256(data).hexdigest()==digest,target
        (review/target).write_bytes(data)
    n="assets/diagnostic/wine11-170-bootstrap.bin"
    assert z.namelist().count(n)==1
    data=z.read(n)
    assert len(data)==1175171 and hashlib.sha256(data).hexdigest()=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
    (fixture/"root-bootstrap.cpio.gz").write_bytes(data)
    assert not any(n.endswith("wine-root.ext4.gz") or n.endswith("wine-root.ext4") for n in z.namelist())
print("PF337A_EXACT_REVIEWED_BOOT_INPUTS_RECOVERED")
PY
gzip -t "$fixture/root-bootstrap.cpio.gz"
rm -- "$apk"
# Exact original guest init used by the successful 334A proof; no root substitution.
gh api "repos/$repo/actions/runs/50806825342" | jq -e '.conclusion=="success" and .head_sha=="c6db3ec3602fe9c7fd4542aab1abdb376a4d31fb"'
gh api "repos/$repo/actions/artifacts/17439624638" | jq -e '.workflow_run.id==50806825342 and .expired==false and .size_in_bytes==44035708 and .digest=="sha256:8953ac3d824fd1d08ead9e19814e9eb757d773aebe2e0e5335e068ccb9598dea"'
download "$repo" 17439624638 44035708 "$work/pf334a-reviewed.zip"
check 8953ac3d824fd1d08ead9e19814e9eb757d773aebe2e0e5335e068ccb9598dea "$work/pf334a-reviewed.zip"
unzip -q "$work/pf334a-reviewed.zip" -d "$work/pf334a-reviewed"
python3 research/game-launch326b/verify-bundle.py "$work/pf334a-reviewed"
grep -Fx PF334A_MTTCG_WORKER4_GENERIC_NEGATIVE_AND_SERIAL_OK "$work/pf334a-reviewed/result.txt"
rm -- "$work/pf334a-reviewed.zip"
echo PF337A_INPUT_PROVENANCE_OK
