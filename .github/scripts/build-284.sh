#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-283.sh?ref=34efc8c0934c91c7afb687c842fbdba949b4c2d5" --jq .content | base64 -d > "$RUNNER_TEMP/build-283.sh"
bash "$RUNNER_TEMP/build-283.sh"
dir="$RUNNER_TEMP/src284"
mkdir "$dir"
for file in integrate284.py preview284.dart test284.txt; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/triangle284/$file?ref=5381e29536810b39c006e77a85938023db429268" --jq .content | base64 -d > "$dir/$file"
done
python3 -B "$dir/integrate284.py"
flutter test --no-pub test/virgl271_test.dart test/virgl274_test.dart test/virgl284_test.dart
