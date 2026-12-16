#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-299.sh?ref=09cc69051b0705dde0915df46ce6e553d7fb92c7" --jq .content | base64 -d > "$RUNNER_TEMP/build-299.sh"
bash "$RUNNER_TEMP/build-299.sh"
dir="$RUNNER_TEMP/src300"
mkdir "$dir"
for file in integrate300.py Trace300.kt ReadAhead300.kt Test300.kt; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/triangle300/$file?ref=68324e0b709c74984ae7accf7b7342575d2b2f99" --jq .content | base64 -d > "$dir/$file"
done
kotlinc "$RUNNER_TEMP/src281/ReadAhead281.kt" "$dir/"*.kt "$RUNNER_TEMP/src285/Binary285.kt" "$RUNNER_TEMP/src290/Binary290.kt" "$RUNNER_TEMP/src275/FrameTiming275.kt" -include-runtime -d "$RUNNER_TEMP/check300.jar"
timeout 60 java -jar "$RUNNER_TEMP/check300.jar" "$RUNNER_TEMP/proof296/control.rgba" "$RUNNER_TEMP/proof296/control.packed"
python3 -B "$dir/integrate300.py"
flutter test --no-pub test/virgl284_test.dart
