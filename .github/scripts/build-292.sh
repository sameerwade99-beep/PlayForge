#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-291.sh?ref=da681b5cdb09be1762b3d18a38c68f9ca0ab7854" --jq .content | base64 -d > "$RUNNER_TEMP/build-291.sh"
bash "$RUNNER_TEMP/build-291.sh"
repo=sameerwade99-beep/PlayForge
run=49837906460
artifact=17019226191
gh api "repos/$repo/actions/runs/$run" | jq -e '.head_sha=="aa598e693258d0220f3bd5caa0e826abf99c1b38" and .conclusion=="success"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e '.name=="triangle292" and .workflow_run.id==49837906460 and .expired==false and .size_in_bytes==13982 and .digest=="sha256:e3705301671a1097bc9709b22dfa4092a26b470accc6e15ea75910559272db99"'
curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --max-filesize 13982 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/triangle292.zip"
dir="$RUNNER_TEMP/src292"
mkdir "$dir"
for file in integrate292.py triangle.c; do
  gh api "repos/$repo/contents/research/triangle292/$file?ref=ffbf6a15a119c9ee8534c964c71f4197b1e225e7" --jq .content | base64 -d > "$dir/$file"
done
python3 -B "$dir/integrate292.py"
bash -n "$RUNNER_TEMP/proof292/init-gui"
timeout 60 java -jar "$RUNNER_TEMP/check291.jar" "$RUNNER_TEMP/proof292/control.rgba" "$RUNNER_TEMP/proof292/control.packed"
flutter test --no-pub test/virgl284_test.dart
