#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-297.sh?ref=0c85322d7807df7263cf888971e0d91fcf2fcff8" --jq .content | base64 -d > "$RUNNER_TEMP/build-297.sh"
bash "$RUNNER_TEMP/build-297.sh"
repo=sameerwade99-beep/PlayForge
run=49890471030
artifact=17043400855
gh api "repos/$repo/actions/runs/$run" | jq -e '.head_sha=="a095fad94f8795ea036b901bc89ad979cb23e1b2" and .conclusion=="success"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e '.name=="triangle298" and .workflow_run.id==49890471030 and .expired==false and .size_in_bytes==14060 and .digest=="sha256:e86521aefde271d0ff0f27e829d37ae21d7b6f4475039f3ca43315b9b999efd8"'
curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --max-filesize 14060 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/triangle298.zip"
dir="$RUNNER_TEMP/src298"
mkdir "$dir"
for file in integrate298.py triangle.c; do
  gh api "repos/$repo/contents/research/triangle298/$file?ref=4de43c4e5eea32d1a14ed0065f41be4402b0de23" --jq .content | base64 -d > "$dir/$file"
done
python3 -B "$dir/integrate298.py"
bash -n "$RUNNER_TEMP/proof298/init-gui"
timeout 60 java -jar "$RUNNER_TEMP/check296.jar" "$RUNNER_TEMP/proof298/control.rgba" "$RUNNER_TEMP/proof298/control.packed"
flutter test --no-pub test/virgl284_test.dart
