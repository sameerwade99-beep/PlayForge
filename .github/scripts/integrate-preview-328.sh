#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
e="$RUNNER_TEMP/pf326b-reviewed"
old="$RUNNER_TEMP/pf325a-reviewed"
ref=87d7a329343de4cbcee88e6cfd9ddd2c0b5538ae
gh api "repos/$repo/actions/runs/50685448238" | jq -e --arg ref "$ref" '.conclusion=="success" and .head_sha==$ref'
gh api "repos/$repo/actions/runs/50678681713" | jq -e '.conclusion=="success" and .head_sha=="b4dbbac503d3d3614f268a777b93e69458cfde10"'
gh api "repos/$repo/actions/artifacts/17391021700" | jq -e '.workflow_run.id==50685448238 and .expired==false and .size_in_bytes==44033278 and .digest=="sha256:b8336fcc99a6c2a6b7a014d5f319afb4791855ea9119b5815dba5114b1d3d0d0"'
gh api "repos/$repo/actions/artifacts/17391021700/zip" > "$e.zip"
echo "b8336fcc99a6c2a6b7a014d5f319afb4791855ea9119b5815dba5114b1d3d0d0  $e.zip" | sha256sum -c -
test "$(stat -c %s "$e.zip")" = 44033278
unzip -q "$e.zip" -d "$e"
rm "$e.zip"
echo "b36dfa2ed8bb7f9a4e1a9402b9a597d693d63ec3735989a5f5a74fbdab241824  $e/trusted.cpio.gz" | sha256sum -c -
echo "4fc0f6636f72f9937e39b39dc41be5cc19014fc2622e7fc895f4ef26fe9ba3a2  $e/trusted-supplement/pf326-libXtst.so.6" | sha256sum -c -
for item in adapt.py verify.py verify-bundle.py live.c drive.py prepare-xtst.sh proof.sh probe.gd; do
    gh api "repos/$repo/contents/research/game-launch326b/$item?ref=$ref" --jq .content | base64 -d > "$RUNNER_TEMP/pf326b-$item"
    test -s "$RUNNER_TEMP/pf326b-$item"
done
python3 "$RUNNER_TEMP/pf326b-verify-bundle.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify315.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify318.py" "$e"
cmp "$old/trusted-scripts/init-original" "$e/trusted-scripts/init-original"
for name in pf320-supplement.tar.gz pf320-egl-probe pf324-x11-probe; do cmp "$old/trusted-supplement/$name" "$e/trusted-supplement/$name"; done
cmp "$old/packages.tsv" "$e/packages.tsv"
cmp "$old/plan.tsv" "$e/plan.tsv"
diff -r "$old/package-copyright" "$e/package-copyright"
cp "$old/trusted-scripts/init" "$RUNNER_TEMP/pf326b-reproduced-init"
cp "$old/trusted-scripts/init-guest" "$RUNNER_TEMP/pf326b-reproduced-init-guest"
python3 "$RUNNER_TEMP/pf326b-adapt.py" "$RUNNER_TEMP/pf326b-reproduced-init" "$RUNNER_TEMP/pf326b-reproduced-init-guest"
cmp "$RUNNER_TEMP/pf326b-reproduced-init" "$e/trusted-scripts/init"
cmp "$RUNNER_TEMP/pf326b-reproduced-init-guest" "$e/trusted-scripts/init-guest"
sh -n "$e/trusted-scripts/init"
sh -n "$e/trusted-scripts/init-guest"
grep -Fx 'Nehalem,-vmx' "$e/cpu-model.txt"
for label in root nested; do
    python3 "$RUNNER_TEMP/pf320-verify319.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf320-verify.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf321-verify.py" "$e/$label.log"
done
validation="$RUNNER_TEMP/pf326b-validation"
for n in 322 323 324 325; do
    mkdir -p "$validation/research/game-launch${n}a"
    cp "$RUNNER_TEMP/pf$n-verify.py" "$validation/research/game-launch${n}a/verify.py"
done
(cd "$validation"; python3 "$RUNNER_TEMP/pf326b-verify.py" "$e")
grep -Fx PF326B_ACTUAL_GODOT_LIVE_X11_CLICK_AND_PIXEL_CHANGE_OK "$e/result.txt"
grep -Fx PF326_GODOT_LEFT_CLICK_RECEIVED "$e/godot-click-readback.txt"
for item in LibraryLive328.kt LibraryLive328Test.kt library_live_328.dart patch.py; do
    gh api "repos/$repo/contents/research/android-profile328/$item?ref=$GITHUB_SHA" --jq .content | base64 -d > "$RUNNER_TEMP/$item"
    test -s "$RUNNER_TEMP/$item"
done
cp "$RUNNER_TEMP/LibraryLive328.kt" android/app/src/main/kotlin/com/playforge/playforge/
cp "$RUNNER_TEMP/LibraryLive328Test.kt" android/app/src/test/java/com/playforge/playforge/
cp "$RUNNER_TEMP/library_live_328.dart" lib/features/library/presentation/
python3 "$RUNNER_TEMP/patch.py" "$e" "$old"
dart format lib/features/library/presentation/{game_library_screen,library_live_328}.dart
flutter analyze --no-pub
flutter test --no-pub
git diff --check
