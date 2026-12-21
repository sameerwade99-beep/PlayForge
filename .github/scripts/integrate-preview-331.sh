#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
a="$RUNNER_TEMP/pf331a-reviewed"
e="$RUNNER_TEMP/pf331b-reviewed"
old="$RUNNER_TEMP/pf330a-reviewed"
refa=24a237bd5b7fb3e7cfa0e652c0c1618057d37a98
refb=9b0000cdfdcfa8942c895bc99fb786dec526096e
fetch_proof() {
    local run="$1" ref="$2" id="$3" size="$4" sha="$5" dest="$6"
    gh api "repos/$repo/actions/runs/$run" | jq -e --arg ref "$ref" '.conclusion=="success" and .head_sha==$ref'
    gh api "repos/$repo/actions/artifacts/$id" | jq -e --argjson run "$run" --argjson size "$size" --arg digest "sha256:$sha" '.workflow_run.id==$run and .expired==false and .size_in_bytes==$size and .digest==$digest'
    gh api "repos/$repo/actions/artifacts/$id/zip" > "$dest.zip"
    echo "$sha  $dest.zip" | sha256sum -c -
    test "$(stat -c %s "$dest.zip")" = "$size"
    unzip -q "$dest.zip" -d "$dest"
    rm "$dest.zip"
}
fetch_proof 50761831704 "$refa" 17423246861 44062941 f514b5213eeeef4e4824d24c0cf51eecc630f5add6493721d32176afcc361942 "$a"
fetch_proof 50768833175 "$refb" 17425167903 44036629 0663e52ecb9581df0be78d4f6baa75434c549caafb310186e6d0f02eb5bb3dd9 "$e"
gh api "repos/$repo/contents/research/game-launch331a/verify.py?ref=$refa" --jq .content | base64 -d > "$RUNNER_TEMP/pf331a-verify.py"
cp "$a/comparison.json" "$RUNNER_TEMP/pf331a-comparison-original.json"
cp "$a/performance.json" "$RUNNER_TEMP/pf331a-performance-original.json"
python3 "$RUNNER_TEMP/pf331a-verify.py" "$a"
cmp "$a/comparison.json" "$RUNNER_TEMP/pf331a-comparison-original.json"
cmp "$a/performance.json" "$RUNNER_TEMP/pf331a-performance-original.json"
jq -e '.recommendation=="REVIEW_MULTI" and .benchmark_us.speedup>=1.15 and .wall_us.speedup>=1.10 and .host_launch_to_sampled_green_us.speedup>=0.90' "$a/comparison.json"
cmp "$old/trusted.cpio.gz" "$e/trusted.cpio.gz"
echo "beea7b8a661e2ffc9d17ec06202a7a9b0aa814104f91d94e3504fe0640d1b860  $e/trusted.cpio.gz" | sha256sum -c -
echo "0fb88c338ffe7c3413f7195f8e11972bddf2841ecd6c8f7ce6b0bcce7914c7c3  $e/trusted-supplement/pf326-live-probe" | sha256sum -c -
diff -r "$old/trusted-scripts" "$e/trusted-scripts"
diff -r "$old/trusted-supplement" "$e/trusted-supplement"
cmp "$old/packages.tsv" "$e/packages.tsv"
cmp "$old/plan.tsv" "$e/plan.tsv"
diff -r "$old/package-copyright" "$e/package-copyright"
python3 "$RUNNER_TEMP/pf326b-verify-bundle.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify315.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify318.py" "$e"
for label in root nested; do
    python3 "$RUNNER_TEMP/pf320-verify319.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf320-verify.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf321-verify.py" "$e/$label.log"
done
(cd "$RUNNER_TEMP/pf326b-validation"; python3 "$RUNNER_TEMP/pf330a-verify.py" "$e")
grep -Fx PF331B_MTTCG_EXACT_330_GENERIC_NEGATIVE_AND_SERIAL_OK "$e/result.txt"
grep -Fx PF330A_ACTUAL_GODOT_POST_512_CLICK_AND_4096_BOUND_OK "$e/result.txt"
grep -Fx PF326_GODOT_LEFT_CLICK_RECEIVED "$e/godot-click-readback.txt"
for label in root nested tampered godot; do
    grep -F -- '-accel tcg\,thread=multi ' "$e/$label.log.command.txt" >/dev/null || grep -F -- '-accel tcg,thread=multi ' "$e/$label.log.command.txt" >/dev/null
done
mkdir -p "$RUNNER_TEMP/pf330-integrated"
cp android/app/src/main/kotlin/com/playforge/playforge/FixedSession315.kt android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt "$RUNNER_TEMP/pf330-integrated/"
gh api "repos/$repo/contents/research/android-profile331/patch331.py?ref=$GITHUB_SHA" --jq .content | base64 -d > "$RUNNER_TEMP/patch331.py"
test -s "$RUNNER_TEMP/patch331.py"
python3 "$RUNNER_TEMP/patch331.py" "$RUNNER_TEMP/pf330-integrated"
python3 "$RUNNER_TEMP/patch331.py" "$RUNNER_TEMP/pf330-integrated" --verify
git diff --check
echo PF331_REVIEWED_MTTCG_LIBRARY_REQUEST_INTEGRATED
