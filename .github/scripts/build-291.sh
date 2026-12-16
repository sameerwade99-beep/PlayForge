#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-290.sh?ref=1044963b4e79f1f7dcfc6876b96d8969f287c3cf" --jq .content | base64 -d > "$RUNNER_TEMP/build-290.sh"
bash "$RUNNER_TEMP/build-290.sh"
dir="$RUNNER_TEMP/src291"
mkdir "$dir"
for file in integrate291.py Trace291.kt ReadAhead291.kt Test291.kt; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/triangle291/$file?ref=50b122be169680415a138b6376e2fd137640026d" --jq .content | base64 -d > "$dir/$file"
done
kotlinc "$RUNNER_TEMP/src281/ReadAhead281.kt" "$dir/"*.kt "$RUNNER_TEMP/src285/Binary285.kt" "$RUNNER_TEMP/src290/Binary290.kt" "$RUNNER_TEMP/src275/FrameTiming275.kt" -include-runtime -d "$RUNNER_TEMP/check291.jar"
timeout 60 java -jar "$RUNNER_TEMP/check291.jar" "$RUNNER_TEMP/proof288/control.rgba" "$RUNNER_TEMP/proof288/control.packed"
python3 -B "$dir/integrate291.py"
flutter test --no-pub test/virgl284_test.dart
