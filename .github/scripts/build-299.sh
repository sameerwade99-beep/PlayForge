#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-298.sh?ref=342aa6e3d356c8698e6b63617708f990dd82eb39" --jq .content | base64 -d > "$RUNNER_TEMP/build-298.sh"
bash "$RUNNER_TEMP/build-298.sh"
dir="$RUNNER_TEMP/src299"
mkdir "$dir"
for file in integrate299.py Trace299.kt ReadAhead299.kt Test299.kt; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/triangle299/$file?ref=e825bcb8718b16384b10fcc6c4d9c527d74758a7" --jq .content | base64 -d > "$dir/$file"
done
kotlinc "$RUNNER_TEMP/src281/ReadAhead281.kt" "$dir/"*.kt "$RUNNER_TEMP/src285/Binary285.kt" "$RUNNER_TEMP/src290/Binary290.kt" "$RUNNER_TEMP/src275/FrameTiming275.kt" -include-runtime -d "$RUNNER_TEMP/check299.jar"
timeout 60 java -jar "$RUNNER_TEMP/check299.jar" "$RUNNER_TEMP/proof296/control.rgba" "$RUNNER_TEMP/proof296/control.packed"
python3 -B "$dir/integrate299.py"
flutter test --no-pub test/virgl284_test.dart
