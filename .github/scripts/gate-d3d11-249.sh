#!/usr/bin/env bash
set -euo pipefail
repo=sameerwade99-beep/PlayForge-Runtimes
run=49010750684
commit=e147bceca825be710447daee798e8760704955b6
artifact=16632721620
digest=51e2baeeb7248304ba83534a0b0cb4044de80161d4066f0befef6a38bc71bf9f
evidence="$RUNNER_TEMP/wine11-249-evidence"
mkdir -p "$evidence"
gh api "repos/$repo/actions/runs/$run" > "$RUNNER_TEMP/249-upstream-run.json"
jq -e --arg sha "$commit" '.head_sha==$sha and .id==49010750684 and .run_number==4 and .status=="completed" and .conclusion=="success"' "$RUNNER_TEMP/249-upstream-run.json"
gh api "repos/$repo/actions/runs/$run/jobs" > "$RUNNER_TEMP/249-upstream-jobs.json"
jq -e '[.jobs[]|select(.id==150749112760 and .conclusion=="success")]|length==1' "$RUNNER_TEMP/249-upstream-jobs.json"
gh api "repos/$repo/actions/artifacts/$artifact" > "$RUNNER_TEMP/249-upstream-artifacts.json"
jq -e --arg digest "sha256:$digest" '.id==16632721620 and .name=="wine11-d3d11-249-host-report" and .expired==false and .digest==$digest and .size_in_bytes==4253101 and .workflow_run.id==49010750684' "$RUNNER_TEMP/249-upstream-artifacts.json"
zip="$RUNNER_TEMP/249-evidence.zip"
curl --fail --location --proto '=https' --proto-redir '=https' --connect-timeout 20 --max-time 120 --retry 2 --retry-max-time 240 --speed-limit 1024 --speed-time 30 --max-filesize 4253101 --header "Authorization: Bearer $GH_TOKEN" --header 'Accept: application/vnd.github+json' --output "$zip" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip"
test "$(stat -c %s "$zip")" = 4253101
echo "$digest  $zip" | sha256sum -c -
unzip -q "$zip" -d "$evidence"
printf '%s\n' b337ad0616c7ad2c268c8f9f50b2d0b65cb14b8d97e31790e614405439b6486d > "$RUNNER_TEMP/249-bootstrap.sha256"
printf '%s\n' 3967755 > "$RUNNER_TEMP/249-bootstrap.bytes"
echo '1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634  249-d3d11-rgba.bin' | (cd "$evidence"; sha256sum -c -)
echo PLAYFORGE_249_UPSTREAM_SUCCESS_PIN_OK
