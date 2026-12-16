#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-282.sh?ref=0c79a27382f216682da26560798a1192404a9774" --jq .content | base64 -d > "$RUNNER_TEMP/build-282.sh"
bash "$RUNNER_TEMP/build-282.sh"
dir="$RUNNER_TEMP/src283"
mkdir "$dir"
for file in integrate283.py ReadAhead283.kt Test283.kt Trace283.kt; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/triangle283/$file?ref=b51a63727d5fc302cb5bc8272312e71f94eabfc6" --jq .content | base64 -d > "$dir/$file"
done
kotlinc "$RUNNER_TEMP/src281/ReadAhead281.kt" "$dir/"*.kt "$RUNNER_TEMP/src279/Binary279.kt" "$RUNNER_TEMP/src275/FrameTiming275.kt" -include-runtime -d "$RUNNER_TEMP/check283.jar"
timeout 60 java -jar "$RUNNER_TEMP/check283.jar" "$RUNNER_TEMP/proof280/control.rgba"
python3 -B "$dir/integrate283.py"
flutter test --no-pub test/virgl274_test.dart
