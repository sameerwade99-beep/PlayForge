#!/usr/bin/env bash
set -euo pipefail
repo=sameerwade99-beep/PlayForge
run=49526707998
artifact=16871940767
gh api "repos/$repo/actions/runs/$run" | jq -e '.head_sha=="bb086535299004a4188cc032fb52df7a16268ede" and .conclusion=="success"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e '.name=="triangle268" and .workflow_run.id==49526707998 and .expired==false and .size_in_bytes==2691 and .digest=="sha256:3524edcceedb01a0a3c69d76bd4e14d2a269f5c0e453be73770d42cdf4856060"'
curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --max-filesize 2691 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/triangle268.zip"
mkdir "$RUNNER_TEMP/src268"
for file in build_probe.py integrate268.py verify268.kt guest268.sh; do
  gh api "repos/$repo/contents/research/d3d11-readback/$file?ref=2536a016e206a33a6822f3ad75e850f8aa6d4352" --jq .content | base64 -d > "$RUNNER_TEMP/src268/$file"
done
python3 -B "$RUNNER_TEMP/src268/integrate268.py"
