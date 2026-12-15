#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-276.sh?ref=b3e4026af12092a998f063b97f178f5e1129ba5d" --jq .content | base64 -d > "$RUNNER_TEMP/build-276.sh"
bash "$RUNNER_TEMP/build-276.sh"
repo=sameerwade99-beep/PlayForge
run=49640509246
artifact=16926133160
gh api "repos/$repo/actions/runs/$run" | jq -e '.head_sha=="9d181286bc0bddc3a5160a3e5c34f69b8c1f9ebc" and .conclusion=="success"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e '.name=="triangle277" and .workflow_run.id==49640509246 and .expired==false and .size_in_bytes==7809 and .digest=="sha256:09817344011708b7b6c188a76e0b0f419183c0464c46fb7e07e9943be7eab317"'
curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --max-filesize 7809 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/triangle277.zip"
dir="$RUNNER_TEMP/src277"
mkdir "$dir"
for file in integrate277.py check277.py triangle.c; do
  gh api "repos/$repo/contents/research/triangle277/$file?ref=20a5be14d27ab0acc573f96fcaa1334c8e06f64d" --jq .content | base64 -d > "$dir/$file"
done
python3 -B "$dir/check277.py" "$RUNNER_TEMP/proof272/control.rgba"
python3 -B "$dir/integrate277.py"
flutter test --no-pub test/virgl274_test.dart
