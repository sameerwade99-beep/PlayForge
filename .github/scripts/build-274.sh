#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-273.sh?ref=261af89c49dda9f68dcfb222fd12795da1c6a2db" --jq .content | base64 -d > "$RUNNER_TEMP/build-273.sh"
bash "$RUNNER_TEMP/build-273.sh"
mkdir "$RUNNER_TEMP/src274"
for file in integrate274.py raw274.dart test274.txt; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/d3d11-readback/$file?ref=9b42060172845489c6fd950c3258f6c55e7deb9f" --jq .content | base64 -d > "$RUNNER_TEMP/src274/$file"
done
python3 -B "$RUNNER_TEMP/src274/integrate274.py"
cat "$RUNNER_TEMP/src274/"{test274.txt,raw274.dart} > test/virgl274_test.dart
flutter test --no-pub test/virgl274_test.dart
