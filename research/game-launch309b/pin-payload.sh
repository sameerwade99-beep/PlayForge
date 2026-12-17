#!/usr/bin/env bash
set -euo pipefail
work="$RUNNER_TEMP/pf309b"
out="$RUNNER_TEMP/pf309b-payload"
python3 research/game-launch309b/verify.py "$work/evidence"
mkdir -p "$out"
for cpu in 4 8; do
  (cd "$work/profile$cpu"; sha256sum -c "$work/evidence/profile$cpu.sha256")
  mkdir -p "$out/profile$cpu"
  cp "$work/profile$cpu/"{boot.cpio.gz,game.raw,tampered.raw,expected.sha256} "$out/profile$cpu/"
  cp "$work/profile$cpu/overlay/"{init,init-guest,init-original,entry,cpu,ram,disk.sha256,disk.bytes,scratch.bytes} "$out/profile$cpu/"
done
python3 - "$out" <<'PY'
import hashlib,json,pathlib,sys
out=pathlib.Path(sys.argv[1])
m={'schema':1,'scope':'fixed_synthetic_diagnostics_only','host':'aarch64 Linux','qemu':'11.1.4','wine':'11.0','androidVerified':False,'userGameExecutionAuthorized':False,'profiles':{}}
for cpu,ram,res,scratch in ((4,2048,'960x540',536870912),(8,3072,'1280x720',3221225472)):
    root=out/f'profile{cpu}'
    entries={}
    for p in sorted(root.iterdir()):
        assert p.is_file()
        entries[p.name]={'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    assert entries['game.raw']['sha256']!=entries['tampered.raw']['sha256']
    m['profiles'][str(cpu)]={'cpu':cpu,'ramMiB':ram,'resolution':res,'scratchBytes':scratch,'entries':entries}
(out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
PY
(cd "$out"; find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS; sha256sum -c SHA256SUMS)
echo PF309B_FIXED_PROFILE_PAYLOAD_PINNED
