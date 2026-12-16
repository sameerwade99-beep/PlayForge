#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-285.sh?ref=8245940839a89f74c9c22058fb4d5c9eb8999a9a" --jq .content | base64 -d > "$RUNNER_TEMP/build-285.sh"
bash "$RUNNER_TEMP/build-285.sh"
repo=sameerwade99-beep/PlayForge
run=49698347669
artifact=16953826960
gh api "repos/$repo/actions/runs/$run" | jq -e '.head_sha=="f41bd0e485e17ad213bea469983d288beb21d187" and .conclusion=="success"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e '.name=="triangle286" and .workflow_run.id==49698347669 and .expired==false and .size_in_bytes==13767 and .digest=="sha256:55891851efccffc10264d44bd4ca9b4f1384cc82910c083dd012670c81f04ca7"'
curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --max-filesize 13767 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/triangle286.zip"
dir="$RUNNER_TEMP/src286"
mkdir "$dir"
for file in integrate286.py triangle.c; do
  gh api "repos/$repo/contents/research/triangle286/$file?ref=79f0b41c779ad9a292a0360b2c9f50e017aa37f5" --jq .content | base64 -d > "$dir/$file"
done
python3 -B "$dir/integrate286.py"
bash -n "$RUNNER_TEMP/proof286/init-gui"
timeout 60 java -jar "$RUNNER_TEMP/check285.jar" "$RUNNER_TEMP/proof286/control.rgba" "$RUNNER_TEMP/proof286/control.packed"
flutter test --no-pub test/virgl284_test.dart
