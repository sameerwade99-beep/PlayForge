#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-270.sh?ref=54c00bc5ea158451c5fd7ba1677262e0c0e39498" --jq .content | base64 -d > "$RUNNER_TEMP/build-270.sh"
bash "$RUNNER_TEMP/build-270.sh"
mkdir "$RUNNER_TEMP/src271"
for file in integrate271.py canvas271.dart paint271.dart test271.txt; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/d3d11-readback/$file?ref=5a10aaf96e079e25ebc1ee4b6dca8fc53f3a7691" --jq .content | base64 -d > "$RUNNER_TEMP/src271/$file"
done
python3 -B "$RUNNER_TEMP/src271/integrate271.py"
cat "$RUNNER_TEMP/src271/"{test271.txt,canvas271.dart} > test/virgl271_test.dart
flutter test --no-pub test/virgl271_test.dart
