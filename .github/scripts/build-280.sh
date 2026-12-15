#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-279.sh?ref=4ee813ba5d8498d8ac6c486d9183a293ceba5833" --jq .content | base64 -d > "$RUNNER_TEMP/build-279.sh"
bash "$RUNNER_TEMP/build-279.sh"
repo=sameerwade99-beep/PlayForge
run=49666796126
artifact=16939742516
gh api "repos/$repo/actions/runs/$run" | jq -e '.head_sha=="d4d8618a5ac70b064e253df752832d0bf01f6e60" and .conclusion=="success"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e '.name=="triangle280" and .workflow_run.id==49666796126 and .expired==false and .size_in_bytes==12293 and .digest=="sha256:ba12d730cdc6f8faeed63875a80e9c0d266da9997255cbf800a0e0a58277cdec"'
curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --max-filesize 12293 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/triangle280.zip"
dir="$RUNNER_TEMP/src280"
mkdir "$dir"
for file in integrate280.py triangle.c; do
  gh api "repos/$repo/contents/research/triangle280/$file?ref=e63fa68ab7545921d726db3238b775b50c0e7290" --jq .content | base64 -d > "$dir/$file"
done
python3 -B "$dir/integrate280.py"
java -jar "$RUNNER_TEMP/check279.jar" "$RUNNER_TEMP/proof280/control.rgba"
flutter test --no-pub test/virgl274_test.dart
