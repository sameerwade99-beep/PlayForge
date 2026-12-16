#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-284.sh?ref=56d8c12d0cb3be64ca7d4b10f82e3c2a0d1a0ca5" --jq .content | base64 -d > "$RUNNER_TEMP/build-284.sh"
bash "$RUNNER_TEMP/build-284.sh"
repo=sameerwade99-beep/PlayForge
run=49693236948
artifact=16950449690
gh api "repos/$repo/actions/runs/$run" | jq -e '.head_sha=="ff38ea0bdf7839470e40c00d851c924d4dd77966" and .conclusion=="success"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e '.name=="triangle285" and .workflow_run.id==49693236948 and .expired==false and .size_in_bytes==13712 and .digest=="sha256:3665a6439242786533b0ff1fbec6c06946e0f0cdd57e8cc5e427e0df907d7efb"'
curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --max-filesize 13712 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/triangle285.zip"
dir="$RUNNER_TEMP/src285"
mkdir "$dir"
for file in integrate285.py triangle.c Binary285.kt ReadAhead285.kt Test285.kt; do
  gh api "repos/$repo/contents/research/triangle285/$file?ref=85afa3b5ec60292a61efb229311893cd50dea982" --jq .content | base64 -d > "$dir/$file"
done
python3 -B "$dir/integrate285.py"
bash -n "$RUNNER_TEMP/proof285/init-gui"
kotlinc "$RUNNER_TEMP/src281/ReadAhead281.kt" "$dir/"*.kt "$RUNNER_TEMP/src283/Trace283.kt" "$RUNNER_TEMP/src275/FrameTiming275.kt" -include-runtime -d "$RUNNER_TEMP/check285.jar"
timeout 60 java -jar "$RUNNER_TEMP/check285.jar" "$RUNNER_TEMP/proof285/control.rgba" "$RUNNER_TEMP/proof285/control.packed"
flutter test --no-pub test/virgl284_test.dart
