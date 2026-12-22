# PF341: feature-level draw isolation

Device evidence from the user (PF340 revision 7200d1f, OnePlus Pad 3):
14 pass, 3 fail, 1 security-blocked, 9 manual pending. QEMU guest VirGL
pixel readback matched (1352 green, 0 mismatches). WineD3D rejected
FL11_0, 10_1 and 10_0 with E_FAIL; 9_3, 9_2 and 9_1 returned success
from device creation only. The software baseline drew but the hardware
path provided no RGBA data. Root cause is not yet established.

This narrowly scoped host CI job first validates an independent FL9.x
vertex-buffer and shader-model path (no SV_VertexID dependency), using
a new Win64 process per requested feature level. It records device
HRESULT, exact returned level, adapter, shader model, exit and actual
RGBA bytes. The reference is computed independently from the geometry
and matches the existing PF255 64x64 blue-background reference digest.
The synthetic GL3.0/GLSL130 software profile is a differential experiment,
not a replica of Android VirGL. Record rejected/incomplete/draw-failure
states separately. Require 11_0 and 9_3 software controls to pass.
No registration override, forced high GL capabilities, security-gate
change, APK change or engine replacement. No game certification.

If host controls pass, the next step is an isolated Android fixture
using a reviewed guest bootstrap with real GL inventory and the same
per-level readback. It must preserve the existing PF255 FL10_1 proof
and cannot mark it successful based on a FL9.x result.

## PF341 CI startup correction

The first run (51165281480) was cancelled at its 25-minute job limit.
Its log confirmed Wine 11.0 and eight passing classification tests, but
only the Wine version file was uploaded; no compile log or draw evidence
was produced. This is consistent with a hang before Python's main
fixture runner (the xvfb-run wrapper), not a proven D3D failure.
Use PF339's direct Xvfb startup, bounded readiness checks and stage
reports written before each external command. Split the normal and
restricted profiles into independent non-fail-fast jobs with isolated
prefixes and per-command deadlines. The job retains failure evidence and
never treats a missing device or a timed-out process as a pass.
