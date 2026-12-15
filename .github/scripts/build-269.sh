#!/usr/bin/env bash
set -euo pipefail
repo=sameerwade99-beep/PlayForge
run=49534241178
artifact=16877032437
gh api "repos/$repo/actions/runs/$run" | jq -e '.head_sha=="0f08af08f0bcd30dc7f1ee519fdf3163d7d3d14a" and .conclusion=="success"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e '.name=="triangle269" and .workflow_run.id==49534241178 and .expired==false and .size_in_bytes==4157 and .digest=="sha256:5bf4cd944b4ed4d335d9ba714818ffbb28a6e6d31fd563081436739d94bb1ab4"'
curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --max-filesize 4157 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/triangle269.zip"
mkdir "$RUNNER_TEMP/src269"
for file in build_probe.py integrate269.py verify269.kt motion269.kt guest269.sh; do
  gh api "repos/$repo/contents/research/d3d11-readback/$file?ref=f211fe9329a0335837a76604b6073031dd9b9c69" --jq .content | base64 -d > "$RUNNER_TEMP/src269/$file"
done
python3 -B "$RUNNER_TEMP/src269/integrate269.py"
