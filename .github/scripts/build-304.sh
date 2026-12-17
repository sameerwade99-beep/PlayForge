#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-301.sh?ref=4758a41" --jq .content | base64 -d > "$RUNNER_TEMP/build-301.sh"
bash "$RUNNER_TEMP/build-301.sh"
