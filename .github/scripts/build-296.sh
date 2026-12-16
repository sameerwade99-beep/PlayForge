#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-295.sh?ref=0dd94cb46e75b7b59cf005720fdce5c9bf8fe31f" --jq .content | base64 -d > "$RUNNER_TEMP/build-295.sh"
bash "$RUNNER_TEMP/build-295.sh"
repo=sameerwade99-beep/PlayForge
run=49869412043
artifact=17031933989
gh api "repos/$repo/actions/runs/$run" | jq -e '.head_sha=="a54a3f466d8198d1db558f9e6d01a3237aa97ce7" and .conclusion=="success"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e '.name=="triangle296" and .workflow_run.id==49869412043 and .expired==false and .size_in_bytes==14061 and .digest=="sha256:f535cb7d2602df4c7e4bf99cdbad403a99535acbacf7a0c4f7811ecd5ff22d31"'
curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --max-filesize 14061 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/triangle296.zip"
dir="$RUNNER_TEMP/src296"
mkdir "$dir"
for file in integrate296.py triangle.c ReadAhead296.kt Trace296.kt Test296.kt; do
  gh api "repos/$repo/contents/research/triangle296/$file?ref=dd3f11db97f80c4add0b14dba2e2d2c40162b4aa" --jq .content | base64 -d > "$dir/$file"
done
python3 -B "$dir/integrate296.py"
bash -n "$RUNNER_TEMP/proof296/init-gui"
kotlinc "$RUNNER_TEMP/src281/ReadAhead281.kt" "$dir/"*.kt "$RUNNER_TEMP/src285/Binary285.kt" "$RUNNER_TEMP/src290/Binary290.kt" "$RUNNER_TEMP/src275/FrameTiming275.kt" -include-runtime -d "$RUNNER_TEMP/check296.jar"
timeout 60 java -jar "$RUNNER_TEMP/check296.jar" "$RUNNER_TEMP/proof296/control.rgba" "$RUNNER_TEMP/proof296/control.packed"
flutter test --no-pub test/virgl284_test.dart
