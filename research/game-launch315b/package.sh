#!/usr/bin/env bash
set -euo pipefail
work="$RUNNER_TEMP/pf315a"
prior="$RUNNER_TEMP/pf315a-reviewed"
dest="$RUNNER_TEMP/pf315b-payload"
python3 research/game-launch315a/verify.py "$work/evidence"
grep -Fx PF315A_GENERIC_PROCESS_EXIT_AND_DISPOSABLE_WRITES_HOST_OK "$work/evidence/result.txt"
diff -r "$prior/trusted-scripts" "$work/evidence/trusted-scripts"
mkdir -p "$dest"
cat "$RUNNER_TEMP/wine-fixture/root-bootstrap.cpio.gz" "$work/trusted.cpio.gz" > "$dest/trusted.bin"
for label in root nested; do
  d="$work/$label"
  (cd "$d"; sha256sum -c "$work/evidence/$label.sha256")
  mkdir "$dest/$label"
  gzip -1 -n -c "$d/game.raw" > "$dest/$label/game.bin"
  cp "$d/config.cpio.gz" "$dest/$label/config.bin"
  cp "$d/config/"* "$dest/$label/"
  cmp "$d/config.cpio.gz" "$work/evidence/$label/config.cpio.gz"
  cmp "$dest/$label/expected.sha256" "$work/evidence/$label/expected.sha256"
  cat "$dest/trusted.bin" "$dest/$label/config.bin" | cmp - "$d/boot.cpio.gz"
done
python3 - "$dest" <<'PY'
from pathlib import Path
import gzip, hashlib, json, os, sys
p=Path(sys.argv[1])
def pin(f):
    with f.open("rb") as s:
        return {"bytes":f.stat().st_size,"sha256":hashlib.file_digest(s,"sha256").hexdigest()}
for label, code in (("root",0),("nested",23)):
    d=p/label
    total=0; h=hashlib.sha256()
    with gzip.open(d/"game.bin","rb") as s:
        while chunk:=s.read(1048576):
            total+=len(chunk); h.update(chunk)
    assert total==int((d/"disk.bytes").read_text())
    assert (64<<20)<total<=(2560<<20) and total%512==0
    assert h.hexdigest()==(d/"disk.sha256").read_text().split()[0]
assets={str(f.relative_to(p)):pin(f) for f in sorted(p.rglob("*")) if f.is_file()}
manifest={"sourceCommit":os.environ["GITHUB_SHA"],"runId":os.environ["GITHUB_RUN_ID"],"fixedFixturesOnly":True,"androidRuntimeValidated":False,"expectedExit":{"root":0,"nested":23},"assets":assets}
(p/"manifest.json").write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n")
PY
(cd "$dest"; find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS; sha256sum --strict -c SHA256SUMS)
echo PF315B_TESTED_GENERIC_SESSION_PAYLOAD_OK | tee -a "$work/evidence/result.txt"
