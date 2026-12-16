#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-286.sh?ref=fdc4bec3d54c85223664c589ab34800e51a1150a" --jq .content | base64 -d > "$RUNNER_TEMP/build-286.sh"
bash "$RUNNER_TEMP/build-286.sh"
repo=sameerwade99-beep/PlayForge
run=49797710678
artifact=16997369368
gh api "repos/$repo/actions/runs/$run" | jq -e '.head_sha=="db8e96329ff4d59429f1858d59940917871ccded" and .conclusion=="success"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e '.name=="triangle287" and .workflow_run.id==49797710678 and .expired==false and .size_in_bytes==13811 and .digest=="sha256:d9f73f57d19b4c85e2867e90a7d5a7673424c70c915d47a125b634855dc13be8"'
curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --max-filesize 13811 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/triangle287.zip"
dir="$RUNNER_TEMP/src287"
mkdir "$dir"
for file in integrate287.py triangle.c; do
  gh api "repos/$repo/contents/research/triangle287/$file?ref=1a402da26d6348b219fe5f5683406ed21d2cd52a" --jq .content | base64 -d > "$dir/$file"
done
python3 -B "$dir/integrate287.py"
bash -n "$RUNNER_TEMP/proof287/init-gui"
timeout 60 java -jar "$RUNNER_TEMP/check285.jar" "$RUNNER_TEMP/proof287/control.rgba" "$RUNNER_TEMP/proof287/control.packed"
flutter test --no-pub test/virgl284_test.dart
