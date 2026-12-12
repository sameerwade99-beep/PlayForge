#!/usr/bin/env bash
set -euo pipefail
# The upstream workflow is immutable for this build. A failed, cancelled or
# differently sourced run is a hard stop, not authorization to use old artifacts.
repo=sameerwade99-beep/PlayForge-Runtimes
run=49004789466
commit=4dcd1ccdd54b8bcca5df3f446b8b481c9be92047
evidence="$RUNNER_TEMP/wine11-249-evidence"
mkdir -p "$evidence"
for attempt in $(seq 1 100); do
  gh api "repos/$repo/actions/runs/$run" > "$RUNNER_TEMP/249-upstream-run.json"
  jq -e --arg sha "$commit" '.head_sha == $sha and .id == 49004789466 and .run_number == 3' "$RUNNER_TEMP/249-upstream-run.json"
  status=$(jq -r .status "$RUNNER_TEMP/249-upstream-run.json")
  if [ "$status" = completed ]; then
    jq -e '.conclusion == "success"' "$RUNNER_TEMP/249-upstream-run.json"
    break
  fi
  test "$attempt" -lt 100
  sleep 12
done
gh api "repos/$repo/actions/runs/$run/artifacts" > "$RUNNER_TEMP/249-upstream-artifacts.json"
jq -e '[.artifacts[] | select(.name=="wine11-d3d11-249-host-report" and .expired==false)] | length==1' "$RUNNER_TEMP/249-upstream-artifacts.json"
gh run download "$run" --repo "$repo" --name wine11-d3d11-249-host-report --dir "$evidence"
# Require the exact successful job and the final bootstrap hash emitted in its
# log, independently of the downloaded manifest.
gh api "repos/$repo/actions/runs/$run/jobs" > "$RUNNER_TEMP/249-upstream-jobs.json"
jq -e '[.jobs[]|select(.id==150729703121 and .conclusion=="success")]|length==1' "$RUNNER_TEMP/249-upstream-jobs.json"
gh api "repos/$repo/actions/jobs/150729703121/logs" > "$RUNNER_TEMP/249-upstream-job.log"
python3 - "$evidence" "$RUNNER_TEMP" <<'PY'
from pathlib import Path
import re,sys
e,t=map(Path,sys.argv[1:])
log=(t/"249-upstream-job.log").read_text(errors="replace")
lines=log.splitlines()
sha=[m.group(1) for line in lines if (m:=re.fullmatch(r"\S+\s+([0-9a-f]{64})  gui187-bootstrap\.cpio\.gz",line.strip()))]
size=[m.group(1) for line in lines if (m:=re.fullmatch(r"\S+\s+GUI187_BOOTSTRAP_BYTES=(\d+)",line.strip()))]
assert len(sha)==len(size)==1,(sha,size)
assert any("PLAYFORGE_249_D3D11_HOST_READBACK_OK" in line and "\x1b" not in line for line in lines)
assert (e/"GUI187_BOOTSTRAP_SHA256").read_text().split()==[sha[0],"gui187-bootstrap.cpio.gz"]
(t/"249-bootstrap.sha256").write_text(sha[0]+"\n")
(t/"249-bootstrap.bytes").write_text(size[0]+"\n")
PY
echo PLAYFORGE_249_UPSTREAM_SUCCESS_PIN_OK
