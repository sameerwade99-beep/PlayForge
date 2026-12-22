#!/usr/bin/env bash
set -euo pipefail
build_number="${PLAYFORGE_BUILD_NUMBER:-338}"
[[ "$build_number" =~ ^[1-9][0-9]*$ ]]
export PLAYFORGE_BUILD_NUMBER="$build_number"
repo="$GITHUB_REPOSITORY"
e="$RUNNER_TEMP/pf337b-reviewed"
dest="$RUNNER_TEMP/preview${build_number}-diagnostic"
old="$RUNNER_TEMP/previous-335.apk"
gh api "repos/$repo/actions/runs/50839428429" | jq -e '.conclusion=="success" and .head_sha=="544196f7100b18620841a1f0343f4f68afa54087"'
gh api "repos/$repo/actions/artifacts/17456824511" | jq -e '.workflow_run.id==50839428429 and .expired==false and .size_in_bytes==1170164781 and .digest=="sha256:7a69899aa5f2cab3fb9e48d2042900d664bc3f1b504d56cff763755f4ae02dd1"'
if ! curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 1170164781 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17456824511/zip" -o "$old" || ! echo "7a69899aa5f2cab3fb9e48d2042900d664bc3f1b504d56cff763755f4ae02dd1  $old" | sha256sum -c -; then
    rm -f "$old"
    gh api "repos/$repo/actions/artifacts/17458231557" | jq -e '.workflow_run.id==50839428429 and .expired==false and .size_in_bytes==3623355181 and .digest=="sha256:95ffbcc5009f48ab8f4d2e3abdef40c93d54164e34ddd312c457097bde798a5d"'
    curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 600 --max-filesize 3623355181 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17458231557/zip" -o "$old.zip"
    echo "95ffbcc5009f48ab8f4d2e3abdef40c93d54164e34ddd312c457097bde798a5d  $old.zip" | sha256sum -c -
    unzip -p "$old.zip" PlayForge-preview-335.apk > "$old"
    rm "$old.zip"
fi
echo "7a69899aa5f2cab3fb9e48d2042900d664bc3f1b504d56cff763755f4ae02dd1  $old" | sha256sum -c -
APKSIGNER=$(find "$ANDROID_HOME/build-tools" -name apksigner | sort -V | tail -1)
AAPT=$(find "$ANDROID_HOME/build-tools" -name aapt | sort -V | tail -1)
for pair in "$old" PlayForge-preview.apk; do
    "$APKSIGNER" verify --print-certs "$pair" > "$RUNNER_TEMP/${build_number}-cert.txt"
    sed -nE 's/^(Signer #[0-9]+|V[0-9]+ Signer):? certificate SHA-256 digest: ([0-9a-fA-F]{64})$/\2/p' "$RUNNER_TEMP/${build_number}-cert.txt" | sort -u > "$RUNNER_TEMP/${build_number}-digests.txt"
    test "$(cat "$RUNNER_TEMP/${build_number}-digests.txt")" = 6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477
done
"$AAPT" dump badging "$old" | grep -E "^package: name='com.playforge.playforge' versionCode='335'"
"$AAPT" dump badging PlayForge-preview.apk | grep -E "^package: name='com.playforge.playforge' versionCode='${build_number}'"
python3 - "$old" "$e" <<'PY'
import hashlib,sys,zipfile
from pathlib import Path
def protected(z):
    return {n for n in z.namelist() if n.startswith(("assets/diagnostic/","assets/library","assets/licenses/","lib/arm64-v8a/libplayforge_","lib/arm64-v8a/libvirgl")) and not n.endswith("/")}
def digest(z,n):
    with z.open(n) as f:return hashlib.file_digest(f,"sha256").hexdigest()
name="assets/library338/trusted.bin"
with zipfile.ZipFile(sys.argv[1]) as old, zipfile.ZipFile("PlayForge-preview.apk") as new:
    assert name not in protected(old)
    assert protected(new)==protected(old)|{name}
    for n in sorted(protected(old)):
        assert old.namelist().count(n)==new.namelist().count(n)==1,n
        assert old.getinfo(n).file_size==new.getinfo(n).file_size and digest(old,n)==digest(new,n),n
    prefix=new.read("assets/diagnostic/wine11-170-bootstrap.bin")
    tail=(Path(sys.argv[2])/"trusted.cpio.gz").read_bytes()
    assert hashlib.sha256(tail).hexdigest()=="e293209bff00bb9a70c410f68e967e3521a4a91b1e9415859d70d5c4691c20e5"
    assert new.namelist().count(name)==1 and new.read(name)==prefix+tail
    assert Path("android/app/src/main/assets/library338/trusted.bin").read_bytes()==prefix+tail
print("PF339_SIGNED_APK_PRESERVES_335_ALL_PROTECTED_INPUTS_AND_EXACT_SERIALIZED_PAYLOAD")
PY
rm "$old"
python3 "$RUNNER_TEMP/patch338.py" "$RUNNER_TEMP/pf335-integrated" "$e" --verify
mkdir -p "$dest/android338-source"
cp android/app/src/main/kotlin/com/playforge/playforge/{FixedSession315,MainActivity,GameLibrary301}.kt android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt lib/features/runtime/presentation/runtime_tools_screen.dart "$RUNNER_TEMP/patch338.py" "$dest/android338-source/"
cp -a "$e" "$dest/pf337b-reviewed"
printf '%s\n' 'PF339: build-only preview carries forward the separately verified PF338 root/profile. No general Wine 11 game launch, live game frames, touchscreen/gamepad input, Adreno acceleration, audio or save persistence is claimed. Signed APK checks validate package identity, signer and protected payloads; they are not device gameplay tests.' > "$dest/android338-source/SCOPE.txt"
