#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-292.sh?ref=3965b41448216d521c12080c0c16e2cc24fe9db8" --jq .content | base64 -d > "$RUNNER_TEMP/build-292.sh"
bash "$RUNNER_TEMP/build-292.sh"
dir="$RUNNER_TEMP/src293"
mkdir "$dir"
for file in integrate293.py Trace293.kt ReadAhead293.kt Test293.kt; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/triangle293/$file?ref=126975942d5b44c613630002b8618b6254569498" --jq .content | base64 -d > "$dir/$file"
done
kotlinc "$RUNNER_TEMP/src281/ReadAhead281.kt" "$dir/"*.kt "$RUNNER_TEMP/src285/Binary285.kt" "$RUNNER_TEMP/src290/Binary290.kt" "$RUNNER_TEMP/src275/FrameTiming275.kt" -include-runtime -d "$RUNNER_TEMP/check293.jar"
timeout 60 java -jar "$RUNNER_TEMP/check293.jar" "$RUNNER_TEMP/proof292/control.rgba" "$RUNNER_TEMP/proof292/control.packed"
python3 -B "$dir/integrate293.py"
flutter test --no-pub test/virgl284_test.dart
