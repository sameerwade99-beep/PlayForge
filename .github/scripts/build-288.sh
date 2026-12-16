#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-287.sh?ref=4635a30e51e6a94c3a58a8f1c16211681eb49176" --jq .content | base64 -d > "$RUNNER_TEMP/build-287.sh"
bash "$RUNNER_TEMP/build-287.sh"
repo=sameerwade99-beep/PlayForge
run=49804606701
artifact=17001603315
gh api "repos/$repo/actions/runs/$run" | jq -e '.head_sha=="a730eb148277f3772598399276bd47c166c7cf48" and .conclusion=="success"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e '.name=="triangle288" and .workflow_run.id==49804606701 and .expired==false and .size_in_bytes==13977 and .digest=="sha256:86bd90ac786bc9146a752fdd10b1ba01f016c5acb9586df44f73b22fb171ed29"'
curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --max-filesize 13977 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/triangle288.zip"
dir="$RUNNER_TEMP/src288"
mkdir "$dir"
for file in integrate288.py triangle.c; do
  gh api "repos/$repo/contents/research/triangle288/$file?ref=435c1a623ae7a9a642ef050abf2d3dbc7c679e67" --jq .content | base64 -d > "$dir/$file"
done
python3 -B "$dir/integrate288.py"
bash -n "$RUNNER_TEMP/proof288/init-gui"
timeout 60 java -jar "$RUNNER_TEMP/check285.jar" "$RUNNER_TEMP/proof288/control.rgba" "$RUNNER_TEMP/proof288/control.packed"
flutter test --no-pub test/virgl284_test.dart
