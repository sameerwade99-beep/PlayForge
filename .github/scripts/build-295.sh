#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-294.sh?ref=2b6e862e546fd9b6e49da7e59eae2042c35adff2" --jq .content | base64 -d > "$RUNNER_TEMP/build-294.sh"
bash "$RUNNER_TEMP/build-294.sh"
dir="$RUNNER_TEMP/src295"
mkdir "$dir"
for file in integrate295.py Trace295.kt ReadAhead295.kt Test295.kt; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/triangle295/$file?ref=029c5a148e154411cd36d91b2ee368d4426ab039" --jq .content | base64 -d > "$dir/$file"
done
kotlinc "$RUNNER_TEMP/src281/ReadAhead281.kt" "$dir/"*.kt "$RUNNER_TEMP/src285/Binary285.kt" "$RUNNER_TEMP/src290/Binary290.kt" "$RUNNER_TEMP/src275/FrameTiming275.kt" -include-runtime -d "$RUNNER_TEMP/check295.jar"
timeout 60 java -jar "$RUNNER_TEMP/check295.jar" "$RUNNER_TEMP/proof294/control.rgba" "$RUNNER_TEMP/proof294/control.packed"
python3 -B "$dir/integrate295.py"
flutter test --no-pub test/virgl284_test.dart
