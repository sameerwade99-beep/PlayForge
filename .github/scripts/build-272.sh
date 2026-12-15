#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-271.sh?ref=296a49c0674127b0d3a23acaa0ec3610711fb3a3" --jq .content | base64 -d > "$RUNNER_TEMP/build-271.sh"
bash "$RUNNER_TEMP/build-271.sh"
repo=sameerwade99-beep/PlayForge
run=49574672937
artifact=16898295528
gh api "repos/$repo/actions/runs/$run" | jq -e '.head_sha=="12c33e21230f383e3b6e7f51eb5070a2648686e6" and .conclusion=="success"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e '.name=="triangle272" and .workflow_run.id==49574672937 and .expired==false and .size_in_bytes==7522 and .digest=="sha256:6d1fe25d7ce19cdc646bec0529ec64afb00354e90b031ab602933afbbae038e4"'
curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --max-filesize 7522 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/triangle272.zip"
mkdir "$RUNNER_TEMP/src272"
for file in integrate272.py stream272.kt check272.sh; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/d3d11-readback/$file?ref=c8b000f9809ffd99d38a2ebf0132092392cb0ca1" --jq .content | base64 -d > "$RUNNER_TEMP/src272/$file"
done
python3 -B "$RUNNER_TEMP/src272/integrate272.py"
