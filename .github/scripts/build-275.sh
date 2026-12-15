#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-274.sh?ref=33c5fd2afce15ddb12abb84a8e5e3496f8b0a538" --jq .content | base64 -d > "$RUNNER_TEMP/build-274.sh"
bash "$RUNNER_TEMP/build-274.sh"
timing="$RUNNER_TEMP/src275"
mkdir "$timing"
for file in FrameTiming275.kt Test275.kt integrate275.py; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/frame-timing-275/$file?ref=066f56c7158c0f5b5562f98c091166307f5d7c58" --jq .content | base64 -d > "$timing/$file"
done
kotlinc "$timing/FrameTiming275.kt" "$timing/Test275.kt" -include-runtime -d "$RUNNER_TEMP/timing275.jar"
java -jar "$RUNNER_TEMP/timing275.jar"
python3 -B "$timing/integrate275.py"
test -s android/app/src/main/kotlin/com/playforge/playforge/FrameTiming275.kt
bash "$timing/check275.sh"
