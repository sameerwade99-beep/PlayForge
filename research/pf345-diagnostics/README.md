# PF345 staged diagnostic candidate (not an APK)

Base: PF344 commit 0870d0e5a84bf2d935d9191ee555522737547bd7.
OnePlus Pad 3 device report: Wine 11, VirGL Adreno 830, Mesa 22.3.6 GL 2.1,
feature level 9300 returned with S_OK; Wine-compiled VS and PS creation
both E_INVALIDARG; pinned FXC path reached readback with exit 0.
Both 16,384-byte files failed their original hashes (clear=0, rgba=0).
The final proof boundary was intentionally not emitted. The empty Android
proof digest is not the guest file digest. No actual raw pixel values are
available in the provided report.

PF341 host CI identified a missing Aon9 chunk in Wine-produced FL9.x DXBC;
the tested Windows SDK FXC input includes Aon9. The Android FXC path reaches
draw/readback, but the failed clear precedes shader creation: therefore
changing shader bytecode alone cannot explain or fix both mismatches.
Do not infer a channel swap, vertical inversion, zero readback or GPU bug
without actual bytes. The reference hashes are independently reproduced
by local tests, and must not be adjusted to fit a faulty frame.

PF344 emits bare sha256sum lines and raw diagnostic base64, whereas the
Android summary selects PF341/PF342/PF344-prefixed records. This candidate
adds two compact prefixed diagnostics with actual hash, expected mismatch
count, BGRA and vertical-flip comparison counts, blue/green/zero/alpha
counts, and three samples. These alternatives are diagnostic only; they
cannot grant a PASS. The original clear/draw SHA gates and proof markers
remain byte-for-byte unchanged. The Android generator explicitly selects
the new prefixed lines. It is not a new Android security permission.

Local checks: python3 -m unittest discover -s research/pf345-diagnostics -v
(9 tests: exact reference, zero, BGRA, flip, clear-only, one-byte corruption,
invalid length, unchanged original gate, Android source transform and
fail-closed source anchors; related checks grouped in individual tests).
Stage candidate sources in a new directory:
python3 research/pf345-diagnostics/prepare.py /tmp/pf345-staged
The generated integration file is a source transform only: its existing
PF344 archive pins remain unchanged. It must not be used to publish an APK.
Future guest assembly must verify the new archive and replace the pins
with new verified values, retain the exact original reference, then
verify all Android regression and signed-package gates.

No historical source, workflow, signing, app data, engine, security hold
or frame regression code changed. No APK or guest build requested. Await
remaining unified/manual device results; if available, retain the raw
PF344 diagnostic block and actual sha256sum output from the device.
The new shell diagnostics were exercised on synthetic binary fixtures on
a host, not on the Android guest. No renderer fix or game certification.

## Guest-only continuation

The research-345-guest workflow reuses the exact non-expired PF344
guest archive (artifact 17606029035, run 51199835709), with the original
ZIP, guest and RGBA digests verified. It changes only the embedded init-gui
diagnostic script and verifies every other archive entry remains identical.
The guest is never started in this workflow. Its manifest explicitly labels
the result build-only, diagnostic-only and Android-unverified. This workflow
does not assemble/sign/publish an APK. Keep the existing Android release
unchanged until the remaining device report is collected.
