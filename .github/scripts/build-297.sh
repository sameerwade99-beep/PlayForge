#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-296.sh?ref=eb0a475070e918dca4e3d4ee68c8ae208a17d8ee" --jq .content | base64 -d > "$RUNNER_TEMP/build-296.sh"
bash "$RUNNER_TEMP/build-296.sh"
repo=sameerwade99-beep/PlayForge
run=49876921260
artifact=17037675128
gh api "repos/$repo/actions/runs/$run" | jq -e '.head_sha=="ac6fe583118a897fb7bc7e38a6cfcb9796806049" and .conclusion=="success"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e '.name=="triangle297" and .workflow_run.id==49876921260 and .expired==false and .size_in_bytes==14058 and .digest=="sha256:6ee0af33f0d2f6835e4429bdead54125d54d03dd6909c69c78331625eaf0fb50"'
curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --max-filesize 14058 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/triangle297.zip"
dir="$RUNNER_TEMP/src297"
mkdir "$dir"
for file in integrate297.py triangle.c; do
  gh api "repos/$repo/contents/research/triangle297/$file?ref=9e5767ab3f8695c2bc8a5239e693cd9457c217a0" --jq .content | base64 -d > "$dir/$file"
done
python3 -B "$dir/integrate297.py"
bash -n "$RUNNER_TEMP/proof297/init-gui"
timeout 60 java -jar "$RUNNER_TEMP/check296.jar" "$RUNNER_TEMP/proof297/control.rgba" "$RUNNER_TEMP/proof297/control.packed"
flutter test --no-pub test/virgl284_test.dart
