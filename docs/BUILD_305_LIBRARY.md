# PlayForge 305 – SAF game library candidate

Build 305 had failed before application compilation because a bulk version replacement changed an immutable commit reference, RGB byte sizes, and HTTP redirect codes. Restore the reviewed bytes/hash check and the original protocol constants. Verify upgrade package and signing against the successful 304 artifact, not 302.

This candidate adds an Android Storage Access Framework picker (folder or EXE), bounded folder traversal and PE-header preflight, persistent read-only URI permissions, persistent library metadata and per-game preferences. It never copies, modifies or executes user game files. Preferences are explicitly not applied to the engine yet. Removing a library record does not revoke possibly shared URI grants or delete files. No arbitrary execution allowlist changes.

The existing 300/301 diagnostic build and frame gates remain intact. The new tests are a Flutter method-channel widget test and native PE-header unit tests; real SAF permission survival, actual update/data retention, 64/64 on-device performance and game launch/control still require target-device verification. Do not release as a game-capable APK without those gates.
