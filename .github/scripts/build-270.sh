#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-269.sh?ref=e106c64e0345563c812808b3900f11c50cd20320" --jq .content | base64 -d > "$RUNNER_TEMP/build-269.sh"
bash "$RUNNER_TEMP/build-269.sh"
mkdir "$RUNNER_TEMP/src270"
for file in integrate270.py guest270.sh stream270.kt dispatch270.kt live270.dart; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/d3d11-readback/$file?ref=c22eb1c627a8e25756a2b6cbb186f5f26f149d0b" --jq .content | base64 -d > "$RUNNER_TEMP/src270/$file"
done
python3 -B "$RUNNER_TEMP/src270/integrate270.py"
