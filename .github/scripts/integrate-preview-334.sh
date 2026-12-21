#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
e="$RUNNER_TEMP/pf334a-reviewed"
old="$RUNNER_TEMP/pf331b-reviewed"
ref=c6db3ec3602fe9c7fd4542aab1abdb376a4d31fb
gh api "repos/$repo/actions/runs/50806825342" | jq -e --arg ref "$ref" '.conclusion=="success" and .head_sha==$ref'
gh api "repos/$repo/actions/artifacts/17439624638" | jq -e '.workflow_run.id==50806825342 and .expired==false and .size_in_bytes==44035708 and .digest=="sha256:8953ac3d824fd1d08ead9e19814e9eb757d773aebe2e0e5335e068ccb9598dea"'
gh api "repos/$repo/actions/artifacts/17439624638/zip" > "$e.zip"
echo "8953ac3d824fd1d08ead9e19814e9eb757d773aebe2e0e5335e068ccb9598dea  $e.zip" | sha256sum -c -
test "$(stat -c %s "$e.zip")" = 44035708
unzip -q "$e.zip" -d "$e"
rm "$e.zip"
echo "5238111f54ca5afb3d15c34dec3809fd9404e70d6f90a180ca268ca6e89c8e36  $e/trusted.cpio.gz" | sha256sum -c -
python3 "$RUNNER_TEMP/pf326b-verify-bundle.py" "$e"
python3 - "$old" "$e" <<'PY'
from pathlib import Path
import sys
old,e=map(Path,sys.argv[1:])
a=(old/"trusted-scripts/init-guest").read_bytes()
for x,y in ((b"LP_NUM_THREADS=2",b"LP_NUM_THREADS=4"),(b"llvmpipe,threads=2,resolution=640x360,audio=Dummy",b"llvmpipe,threads=4,resolution=640x360,audio=Dummy")):
    assert a.count(x)==1
    a=a.replace(x,y)
assert a==(e/"trusted-scripts/init-guest").read_bytes()
for name in ("init","init-original"):
    assert (old/"trusted-scripts"/name).read_bytes()==(e/"trusted-scripts"/name).read_bytes()
PY
diff -r "$old/trusted-supplement" "$e/trusted-supplement"
diff -r "$old/package-copyright" "$e/package-copyright"
for name in packages.tsv plan.tsv supplement.sha256 pf324-probe.sha256 pf326-probe.sha256 pf326b-xtst.sha256 pf326b-xtst-package.tsv pf326b-xtst-metadata.txt pf326b-xtst-copyright.txt; do cmp "$old/$name" "$e/$name"; done
python3 "$RUNNER_TEMP/pf320-verify315.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify318.py" "$e"
for label in root nested; do
    python3 "$RUNNER_TEMP/pf320-verify319.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf320-verify.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf321-verify.py" "$e/$label.log"
done
cp -a "$RUNNER_TEMP/pf326b-validation" "$RUNNER_TEMP/pf334a-validation"
python3 - "$RUNNER_TEMP/pf334a-validation/research/game-launch323a/verify.py" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1]); b=p.read_bytes()
a=b"llvmpipe,threads=2,resolution=640x360,audio=Dummy"
assert b.count(a)==1
p.write_bytes(b.replace(a,b"llvmpipe,threads=4,resolution=640x360,audio=Dummy"))
PY
(cd "$RUNNER_TEMP/pf334a-validation"; python3 "$RUNNER_TEMP/pf330a-verify.py" "$e")
grep -Fx PF334A_MTTCG_WORKER4_GENERIC_NEGATIVE_AND_SERIAL_OK "$e/result.txt"
grep -Fx PF334A_ONLY_GODOT_RENDER_WORKER_POLICY_CHANGED "$e/result.txt"
grep -Fx PF330A_ACTUAL_GODOT_POST_512_CLICK_AND_4096_BOUND_OK "$e/result.txt"
grep -Fx PF326_GODOT_LEFT_CLICK_RECEIVED "$e/godot-click-readback.txt"
for label in root nested tampered godot; do
    grep -F -- '-accel tcg\,thread=multi ' "$e/$label.log.command.txt" >/dev/null || grep -F -- '-accel tcg,thread=multi ' "$e/$label.log.command.txt" >/dev/null
done
mkdir "$RUNNER_TEMP/pf331-integrated"
cp android/app/src/main/kotlin/com/playforge/playforge/{FixedSession315,MainActivity,GameLibrary301}.kt android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt "$RUNNER_TEMP/pf331-integrated/"
gh api "repos/$repo/contents/research/android-profile334/patch334.py?ref=$GITHUB_SHA" --jq .content | base64 -d > "$RUNNER_TEMP/patch334.py"
python3 "$RUNNER_TEMP/patch334.py" "$RUNNER_TEMP/pf331-integrated" "$e"
python3 "$RUNNER_TEMP/patch334.py" "$RUNNER_TEMP/pf331-integrated" "$e" --verify
git diff --check
echo PF334_REVIEWED_OPTIONAL_WORKER4_PROFILE_INTEGRATED
