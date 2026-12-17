#!/usr/bin/env bash
set -euo pipefail
work="$RUNNER_TEMP/pf307b"
payload="$RUNNER_TEMP/pf308a-payload"
test "$(uname -m)" = aarch64
readelf -h "$RUNNER_TEMP/pf307b-qemu-build/qemu-system-x86_64" | tee "$work/evidence/qemu-host-elf.txt"
grep -q AArch64 "$work/evidence/qemu-host-elf.txt"
python3 research/wine-transfer307b/verify.py "$work/evidence"
(cd "$work"; sha256sum -c "$work/evidence/input.sha256")
mkdir -p "$payload"
# Only these fixed synthetic diagnostic inputs, not the Windows root image or user data.
cp "$work/boot.cpio.gz" "$work/game.raw" "$work/tampered.raw" "$work/expected.sha256" "$payload/"
cp "$work/evidence/game.log" "$work/evidence/tampered.log" "$work/evidence/qemu-version.txt" \
   "$work/evidence/qemu-host-elf.txt" "$work/evidence/input.sha256" "$payload/"
cp research/wine-transfer307b/{fixture-exe.c,fixture-dll.c,pack.py,overlay.py,verify.py,proof.sh,build-qemu.sh} "$payload/"
cp research/game-transfer307/transfer307.py "$payload/"
python3 - "$payload" <<'PY'
import hashlib,json,pathlib,sys
p=pathlib.Path(sys.argv[1])
names=['boot.cpio.gz','game.raw','tampered.raw','expected.sha256']
manifest={'schema':1,'scope':'fixed_synthetic_diagnostic_only','host':'aarch64 Linux',
          'qemu':'11.1.4','wine':'11.0','cpu':8,'ramMiB':3072,'resolution':'1280x720',
          'androidExecutionVerified':False,'userGameExecutionAuthorized':False,'entries':{}}
for n in names:
    f=p/n
    with f.open('rb') as stream:
        manifest['entries'][n]={'bytes':f.stat().st_size,'sha256':hashlib.file_digest(stream,'sha256').hexdigest()}
assert manifest['entries']['game.raw']['sha256']!=manifest['entries']['tampered.raw']['sha256']
assert manifest['entries']['game.raw']['bytes']==manifest['entries']['tampered.raw']['bytes']
(p/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
print(json.dumps(manifest))
PY
(cd "$payload"; find . -maxdepth 1 -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS; sha256sum -c SHA256SUMS)
echo PF308A_ARM64_FIXED_DIAGNOSTIC_PINNED
