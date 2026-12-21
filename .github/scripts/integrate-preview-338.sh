#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
e="$RUNNER_TEMP/pf337b-reviewed"
gh api "repos/$repo/actions/runs/50880652918" | jq -e '.conclusion=="success" and .head_sha=="f198501c9d449f71811dcba4925d34f8536a65d9"'
gh api "repos/$repo/actions/artifacts/17473097557" | jq -e '.workflow_run.id==50880652918 and .expired==false and .size_in_bytes==44050709 and .digest=="sha256:08c743e1f6cb1a2524b0e74cc1b37760ff8e5fc62d45fb34dedf5675cee6c7d4"'
gh api "repos/$repo/actions/artifacts/17473097557/zip" > "$e.zip"
echo "08c743e1f6cb1a2524b0e74cc1b37760ff8e5fc62d45fb34dedf5675cee6c7d4  $e.zip" | sha256sum -c -
test "$(stat -c %s "$e.zip")" = 44050709
unzip -q "$e.zip" -d "$e"
rm "$e.zip"
echo "e293209bff00bb9a70c410f68e967e3521a4a91b1e9415859d70d5c4691c20e5  $e/trusted.cpio.gz" | sha256sum -c -
echo "616e812a80a63ef8be2bde111d94edc4f7dc4efd806cd08ef9bf8b3385fdc72d  $e/trusted-supplement/pf326-live-probe" | sha256sum -c -
grep -Fx PF337B_NEW_ROOT_ARM64_MTTCG_WORKER4_GENERIC_NEGATIVE_AND_SERIAL_OK "$e/result.txt"
grep -Fx PF330A_ACTUAL_GODOT_POST_512_CLICK_AND_4096_BOUND_OK "$e/result.txt"
grep -Fx PF326_GODOT_LEFT_CLICK_RECEIVED "$e/godot-click-readback.txt"
grep -Fx PF337B_NEW_RAW_ROOT_AND_ORIGINAL_INIT_MATCH "$e/root-identity.txt"
python3 - "$e" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1])
m=json.loads((p/"pf337a-manifest.json").read_text())
assert m["build_run"]==50873659116 and m["build_commit"]=="c4758b7dea7d3ceb96b3a193ddf26c1b6664c57d"
assert m["raw_bytes"]==8589934592 and m["raw_sha256"]=="c61c431ac58d4a821e16e5a50e148a1c3c814fad501ddf24ebe5b19bfa6e7e64"
assert m["entries"]["wine-root.ext4.gz"]["sha256"]=="c5e08f22b496dc99a0f1f978726eb4f4f4450763cc15609ae123b0b0978ca310"
assert (p/"new-root.sha256").read_text().split()==[m["raw_sha256"],"wine-root.ext4"]
assert m["android_execution_verified"] is False
PY
test "$(git -C pf338-host-proof rev-parse HEAD)" = f198501c9d449f71811dcba4925d34f8536a65d9
mkdir "$RUNNER_TEMP/pf338-validation"
mv pf338-host-proof/research "$RUNNER_TEMP/pf338-validation/research"
rm -rf pf338-host-proof
(cd "$RUNNER_TEMP/pf338-validation"; python3 research/game-launch336a/verify.py "$e" "$RUNNER_TEMP/pf334a-reviewed")
mkdir "$RUNNER_TEMP/pf335-integrated"
cp android/app/src/main/kotlin/com/playforge/playforge/{FixedSession315,MainActivity,GameLibrary301}.kt android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt lib/features/runtime/presentation/runtime_tools_screen.dart "$RUNNER_TEMP/pf335-integrated/"
gh api "repos/$repo/contents/research/android-profile338/patch338.py?ref=$GITHUB_SHA" --jq .content | base64 -d > "$RUNNER_TEMP/patch338.py"
python3 "$RUNNER_TEMP/patch338.py" "$RUNNER_TEMP/pf335-integrated" "$e"
python3 "$RUNNER_TEMP/patch338.py" "$RUNNER_TEMP/pf335-integrated" "$e" --verify
git diff --check
echo PF338_RECONSTRUCTED_SERIALIZED_HOST_PROFILE_INTEGRATED
