#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-293.sh?ref=b143c44debaacce56ea6f0ed51457c2236d13c7a" --jq .content | base64 -d > "$RUNNER_TEMP/build-293.sh"
bash "$RUNNER_TEMP/build-293.sh"
repo=sameerwade99-beep/PlayForge
run=49854791589
artifact=17026908651
gh api "repos/$repo/actions/runs/$run" | jq -e '.head_sha=="9da6c9e7df40f70e78835ad83c20c74cb168c848" and .conclusion=="success"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e '.name=="triangle294" and .workflow_run.id==49854791589 and .expired==false and .size_in_bytes==13989 and .digest=="sha256:9bc53300b2c57165a554e4c7816c5b6b7fb37ca4cd37e2c502cc94dc52f5ec0c"'
curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --max-filesize 13989 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/triangle294.zip"
dir="$RUNNER_TEMP/src294"
mkdir "$dir"
for file in integrate294.py triangle.c; do
  gh api "repos/$repo/contents/research/triangle294/$file?ref=780afe15f2ab372f9a76a894264f228e2ecc803c" --jq .content | base64 -d > "$dir/$file"
done
python3 -B "$dir/integrate294.py"
bash -n "$RUNNER_TEMP/proof294/init-gui"
timeout 60 java -jar "$RUNNER_TEMP/check293.jar" "$RUNNER_TEMP/proof294/control.rgba" "$RUNNER_TEMP/proof294/control.packed"
flutter test --no-pub test/virgl284_test.dart
