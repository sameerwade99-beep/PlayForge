#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-277.sh?ref=6eee4619bdaa11762edd6f473efd6ebcb1334f46" --jq .content | base64 -d > "$RUNNER_TEMP/build-277.sh"
bash "$RUNNER_TEMP/build-277.sh"
dir="$RUNNER_TEMP/src278"
mkdir "$dir"
for file in integrate278.py Binary278.kt Test278.kt; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/triangle278/$file?ref=98ed934a23947706f209a611e165676926c3f45c" --jq .content | base64 -d > "$dir/$file"
done
kotlinc "$dir/"*.kt "$RUNNER_TEMP/src275/FrameTiming275.kt" -include-runtime -d "$RUNNER_TEMP/check278.jar"
java -jar "$RUNNER_TEMP/check278.jar" "$RUNNER_TEMP/proof272/control.rgba"
python3 -B "$dir/integrate278.py"
flutter test --no-pub test/virgl274_test.dart
