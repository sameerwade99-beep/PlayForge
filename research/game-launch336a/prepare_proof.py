"""Derive the PF336A regression from the pinned, passing PF334A proof.
No change to its run commands or existing fixture/tamper checks.
"""
from pathlib import Path
import sys
from adapt import once

s=Path("research/game-launch334a/proof.sh").read_text()
s=once(s,'work="$RUNNER_TEMP/pf334a"','work="$RUNNER_TEMP/pf336a"')
s=once(s,'sh -n "$candidate/init-guest"',r'''# Confirm all inputs including worker4 policy against the exact successful 334A artifact.
python3 research/game-launch326b/verify-bundle.py "$RUNNER_TEMP/pf334a-reviewed"
for name in init init-original init-guest; do cmp "$candidate/$name" "$RUNNER_TEMP/pf334a-reviewed/trusted-scripts/$name"; done
for name in pf320-supplement.tar.gz pf320-egl-probe pf324-x11-probe pf326-live-probe pf326-libXtst.so.6; do
  cmp "$candidate/$name" "$RUNNER_TEMP/pf334a-reviewed/trusted-supplement/$name"
done
python3 research/game-launch336a/adapt.py guest "$candidate/init-guest" "$candidate/init-guest"
python3 research/game-launch336a/adapt.py live research/game-launch330a/live.c "$work/live336.c"
mkdir -p "$work/x11-headers"
cp -a /usr/include/X11 "$work/x11-headers/"
x86_64-linux-gnu-gcc -std=gnu17 -O2 -Wall -Wextra -Werror -I"$work/x11-headers" "$work/live336.c" -o "$candidate/pf326-live-probe" -ldl
readelf -h -V "$candidate/pf326-live-probe" > "$work/evidence/pf326-probe-elf.txt"
python3 - "$work/evidence/pf326-probe-elf.txt" <<'ELF336'
from pathlib import Path
import re,sys
s=Path(sys.argv[1]).read_text()
assert "Advanced Micro Devices X86-64" in s
v=[tuple(map(int,x.split("."))) for x in re.findall(r"GLIBC_(\d+\.\d+)",s)]
assert v and max(v)<=(2,36),v
ELF336
sha256sum "$candidate/pf326-live-probe" | tee "$work/evidence/pf326-probe.sha256"
! cmp -s "$candidate/pf326-live-probe" "$RUNNER_TEMP/pf334a-reviewed/trusted-supplement/pf326-live-probe"
cp "$work/live336.c" "$work/evidence/"
sh -n "$candidate/init-guest"''')
s=once(s,'python3 research/game-launch334a/verify.py "$work/evidence" "$review"','python3 research/game-launch336a/verify.py "$work/evidence" "$RUNNER_TEMP/pf334a-reviewed"')
s=s.replace('PF334A_WORKER4_CANDIDATE_PACKED','PF336A_SERIAL_LOCK_CANDIDATE_PACKED')
s=s.replace('PF334A_MTTCG_WORKER4_GENERIC_NEGATIVE_AND_SERIAL_OK','PF336A_MTTCG_WORKER4_GENERIC_NEGATIVE_AND_SERIAL_OK')
Path(sys.argv[1]).write_text(s)
