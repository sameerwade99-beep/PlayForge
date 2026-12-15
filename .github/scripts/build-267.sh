#!/usr/bin/env bash
set -euo pipefail
mkdir "$RUNNER_TEMP/src267"
for file in build_probe.py integrate267.py verify267.kt guest267.sh kernel32.def d3d11.def pf_d3d11_probe.c; do
  gh api "repos/$GITHUB_REPOSITORY/contents/research/d3d11-readback/$file?ref=44e5add8c2941de2f34cf1b1b6dc7e0a0dc5b242" --jq .content | base64 -d > "$RUNNER_TEMP/src267/$file"
done
export PATH="/usr/lib/llvm-18/bin:$PATH"
if ! command -v lld-link || ! command -v clang; then
  sudo apt-get update
  sudo apt-get install -y lld-18 clang-18
fi
python3 -B "$RUNNER_TEMP/src267/integrate267.py"
