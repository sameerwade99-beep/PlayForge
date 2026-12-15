#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-275.sh?ref=3fd190b46c181da332ce661b14903beb161ae2bc" --jq .content | base64 -d > "$RUNNER_TEMP/build-275.sh"
bash "$RUNNER_TEMP/build-275.sh"
repo=sameerwade99-beep/PlayForge
run=49618480096
artifact=16917632413
gh api "repos/$repo/actions/runs/$run" | jq -e '.head_sha=="4c6ca4f846a42b7425586bdd4db9b3f047e90433" and .conclusion=="success"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e '.name=="triangle276" and .workflow_run.id==49618480096 and .expired==false and .size_in_bytes==7735 and .digest=="sha256:e0f8734c4177ae8756d28571e0c2220f371283d80cad5d42027b0ead12d5bb16"'
curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --max-filesize 7735 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/triangle276.zip"
dir="$RUNNER_TEMP/src276"
mkdir "$dir"
for file in integrate276.py ReadAhead276.kt Test276.kt; do
  gh api "repos/$repo/contents/research/triangle276/$file?ref=816f2385622082fd7a2a069ce9391e38712fd1d7" --jq .content | base64 -d > "$dir/$file"
done
kotlinc "$dir/"*.kt -include-runtime -d "$RUNNER_TEMP/check276.jar"
java -jar "$RUNNER_TEMP/check276.jar"
python3 -B "$dir/integrate276.py"
flutter test --no-pub test/virgl274_test.dart
