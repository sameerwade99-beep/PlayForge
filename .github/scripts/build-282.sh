#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-281.sh?ref=6c7221cbd8e4e5fb6bc33842173f308b0fb596c4" --jq .content | base64 -d > "$RUNNER_TEMP/build-281.sh"
bash "$RUNNER_TEMP/build-281.sh"
dir="$RUNNER_TEMP/src282"
mkdir "$dir"
for file in integrate282.py ReadAhead282.kt Test282.kt; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/triangle282/$file?ref=e197843c9b20b0776a22b7c1503400df38dc3257" --jq .content | base64 -d > "$dir/$file"
done
kotlinc "$RUNNER_TEMP/src281/ReadAhead281.kt" "$dir/"*.kt "$RUNNER_TEMP/src279/Binary279.kt" "$RUNNER_TEMP/src275/FrameTiming275.kt" -include-runtime -d "$RUNNER_TEMP/check282.jar"
timeout 60 java -jar "$RUNNER_TEMP/check282.jar" "$RUNNER_TEMP/proof280/control.rgba"
python3 -B "$dir/integrate282.py"
flutter test --no-pub test/virgl274_test.dart
