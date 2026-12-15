#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-280.sh?ref=db2267fabb256d77096ce29295d6d395871bc9cf" --jq .content | base64 -d > "$RUNNER_TEMP/build-280.sh"
bash "$RUNNER_TEMP/build-280.sh"
dir="$RUNNER_TEMP/src281"
mkdir "$dir"
for file in integrate281.py ReadAhead281.kt Test281.kt; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/triangle281/$file?ref=e3094cf14562cda5f4af864ed6ed07fa125b55c4" --jq .content | base64 -d > "$dir/$file"
done
kotlinc "$dir/"*.kt "$RUNNER_TEMP/src279/Binary279.kt" "$RUNNER_TEMP/src275/FrameTiming275.kt" -include-runtime -d "$RUNNER_TEMP/check281.jar"
timeout 60 java -jar "$RUNNER_TEMP/check281.jar" "$RUNNER_TEMP/proof280/control.rgba"
python3 -B "$dir/integrate281.py"
flutter test --no-pub test/virgl274_test.dart
