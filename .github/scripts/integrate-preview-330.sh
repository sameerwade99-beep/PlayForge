#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
e="$RUNNER_TEMP/pf330a-reviewed"
old="$RUNNER_TEMP/pf326b-reviewed"
ref=5d9df404f4ee8231cf3d3430076be9f6ebdbd07b
mkdir -p "$RUNNER_TEMP/pf329-integrated"
cp android/app/src/main/kotlin/com/playforge/playforge/{FixedSession315,GameLibrary301,LibraryLive328}.kt android/app/src/test/java/com/playforge/playforge/LibraryLive328Test.kt lib/features/library/presentation/library_live_328.dart test/library_live_329_test.dart "$RUNNER_TEMP/pf329-integrated/"
gh api "repos/$repo/actions/runs/50711060568" | jq -e --arg ref "$ref" '.conclusion=="success" and .head_sha==$ref'
gh api "repos/$repo/actions/artifacts/17401395432" | jq -e '.workflow_run.id==50711060568 and .expired==false and .size_in_bytes==44036698 and .digest=="sha256:9566cf26b096ac2997a0ee36c53f4ae4d53adf775d584b464a0da5c2409f357a"'
gh api "repos/$repo/actions/artifacts/17401395432/zip" > "$e.zip"
echo "9566cf26b096ac2997a0ee36c53f4ae4d53adf775d584b464a0da5c2409f357a  $e.zip" | sha256sum -c -
test "$(stat -c %s "$e.zip")" = 44036698
unzip -q "$e.zip" -d "$e"
rm "$e.zip"
echo "beea7b8a661e2ffc9d17ec06202a7a9b0aa814104f91d94e3504fe0640d1b860  $e/trusted.cpio.gz" | sha256sum -c -
echo "0fb88c338ffe7c3413f7195f8e11972bddf2841ecd6c8f7ce6b0bcce7914c7c3  $e/trusted-supplement/pf326-live-probe" | sha256sum -c -
for item in verify.py live.c drive.py proof.sh probe.gd; do
    gh api "repos/$repo/contents/research/game-launch330a/$item?ref=$ref" --jq .content | base64 -d > "$RUNNER_TEMP/pf330a-$item"
    test -s "$RUNNER_TEMP/pf330a-$item"
done
python3 "$RUNNER_TEMP/pf326b-verify-bundle.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify315.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify318.py" "$e"
for name in init init-guest init-original; do cmp "$old/trusted-scripts/$name" "$e/trusted-scripts/$name"; done
for name in pf320-supplement.tar.gz pf320-egl-probe pf324-x11-probe pf326-libXtst.so.6; do cmp "$old/trusted-supplement/$name" "$e/trusted-supplement/$name"; done
! cmp -s "$old/trusted-supplement/pf326-live-probe" "$e/trusted-supplement/pf326-live-probe"
cmp "$old/packages.tsv" "$e/packages.tsv"
cmp "$old/plan.tsv" "$e/plan.tsv"
cmp "$old/pf326b-xtst-copyright.txt" "$e/pf326b-xtst-copyright.txt"
diff -r "$old/package-copyright" "$e/package-copyright"
for label in root nested; do
    python3 "$RUNNER_TEMP/pf320-verify319.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf320-verify.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf321-verify.py" "$e/$label.log"
done
(cd "$RUNNER_TEMP/pf326b-validation"; python3 "$RUNNER_TEMP/pf330a-verify.py" "$e")
grep -Fx PF330A_ACTUAL_GODOT_POST_512_CLICK_AND_4096_BOUND_OK "$e/result.txt"
grep -Fx PF330A_ONLY_LIVE_HELPER_CHANGED "$e/payload-delta.txt"
grep -Fx PF326_GODOT_LEFT_CLICK_RECEIVED "$e/godot-click-readback.txt"
for item in LibraryLive328.kt LibraryLive328Test.kt library_live_328.dart patch330.py; do
    gh api "repos/$repo/contents/research/android-profile330/$item?ref=$GITHUB_SHA" --jq .content | base64 -d > "$RUNNER_TEMP/$item"
    test -s "$RUNNER_TEMP/$item"
done
cp "$RUNNER_TEMP/LibraryLive328.kt" android/app/src/main/kotlin/com/playforge/playforge/
cp "$RUNNER_TEMP/LibraryLive328Test.kt" android/app/src/test/java/com/playforge/playforge/
cp "$RUNNER_TEMP/library_live_328.dart" lib/features/library/presentation/
python3 "$RUNNER_TEMP/patch330.py" "$e" "$old"
dart format lib/features/library/presentation/library_live_328.dart
flutter analyze --no-pub
flutter test --no-pub
git diff --check
echo PF330_SERIAL_ENDURANCE_AND_TYPED_PREVIEW_TESTS_OK
