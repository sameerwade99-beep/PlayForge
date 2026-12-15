#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-278.sh?ref=a257f2df7d76cf367f53f1d87e4a6da3273ccdaa" --jq .content | base64 -d > "$RUNNER_TEMP/build-278.sh"
bash "$RUNNER_TEMP/build-278.sh"
repo=sameerwade99-beep/PlayForge
run=49659356367
artifact=16937100829
gh api "repos/$repo/actions/runs/$run" | jq -e '.head_sha=="5b0f8c97da1b16818460f244edf75f4d52eb7263" and .conclusion=="success"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e '.name=="triangle279" and .workflow_run.id==49659356367 and .expired==false and .size_in_bytes==12332 and .digest=="sha256:81f5413e99c2354e72bf75ea22371716e8d9710954e6172ffc40582e8aa52942"'
curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --max-filesize 12332 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/triangle279.zip"
dir="$RUNNER_TEMP/src279"
mkdir "$dir"
for file in integrate279.py Binary279.kt Test279.kt; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/triangle279/$file?ref=61d721eaacddb4f8f2fd1d725fb155385bac18a6" --jq .content | base64 -d > "$dir/$file"
done
kotlinc "$dir/"*.kt "$RUNNER_TEMP/src275/FrameTiming275.kt" -include-runtime -d "$RUNNER_TEMP/check279.jar"
python3 -B "$dir/integrate279.py"
java -jar "$RUNNER_TEMP/check279.jar" "$RUNNER_TEMP/proof279/control.rgba"
flutter test --no-pub test/virgl274_test.dart
