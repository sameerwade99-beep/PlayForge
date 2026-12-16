#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-289.sh?ref=9a622855c7f5b399a75ab30c8571d3c6d0e20c67" --jq .content | base64 -d > "$RUNNER_TEMP/build-289.sh"
bash "$RUNNER_TEMP/build-289.sh"
dir="$RUNNER_TEMP/src290"
mkdir "$dir"
for file in integrate290.py Binary290.kt Test290.kt; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/triangle290/$file?ref=adc592e4557721c30b9505f307459a87004a9745" --jq .content | base64 -d > "$dir/$file"
done
kotlinc "$RUNNER_TEMP/src281/ReadAhead281.kt" "$dir/"*.kt "$RUNNER_TEMP/src285/Binary285.kt" "$RUNNER_TEMP/src285/ReadAhead285.kt" "$RUNNER_TEMP/src283/Trace283.kt" "$RUNNER_TEMP/src275/FrameTiming275.kt" -include-runtime -d "$RUNNER_TEMP/check290.jar"
timeout 60 java -jar "$RUNNER_TEMP/check290.jar" "$RUNNER_TEMP/proof288/control.rgba" "$RUNNER_TEMP/proof288/control.packed"
python3 -B "$dir/integrate290.py"
flutter test --no-pub test/virgl284_test.dart
