#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-272.sh?ref=5512648c9396a0f84d77a38ded78c66fae169235" --jq .content | base64 -d > "$RUNNER_TEMP/build-272.sh"
bash "$RUNNER_TEMP/build-272.sh"
mkdir "$RUNNER_TEMP/src273"
for file in integrate273.py stream273.kt check273.sh; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/d3d11-readback/$file?ref=e0a99c59a66e0ba4a303cab4c3b3e8a824ebbf63" --jq .content | base64 -d > "$RUNNER_TEMP/src273/$file"
done
python3 -B "$RUNNER_TEMP/src273/integrate273.py"
