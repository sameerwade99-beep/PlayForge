#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-288.sh?ref=fc926caad4691d902fbcc4c24e185cf971e96cee" --jq .content | base64 -d > "$RUNNER_TEMP/build-288.sh"
bash "$RUNNER_TEMP/build-288.sh"
dir="$RUNNER_TEMP/src289"
mkdir "$dir"
for file in integrate289.py Binary289.kt Test289.kt; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/triangle289/$file?ref=b06bdc7f699856a5eafb9ff08fecb808010ebf6a" --jq .content | base64 -d > "$dir/$file"
done
kotlinc "$RUNNER_TEMP/src281/ReadAhead281.kt" "$dir/"*.kt "$RUNNER_TEMP/src285/Binary285.kt" "$RUNNER_TEMP/src285/ReadAhead285.kt" "$RUNNER_TEMP/src283/Trace283.kt" "$RUNNER_TEMP/src275/FrameTiming275.kt" -include-runtime -d "$RUNNER_TEMP/check289.jar"
timeout 60 java -jar "$RUNNER_TEMP/check289.jar" "$RUNNER_TEMP/proof288/control.rgba" "$RUNNER_TEMP/proof288/control.packed"
python3 -B "$dir/integrate289.py"
flutter test --no-pub test/virgl284_test.dart
