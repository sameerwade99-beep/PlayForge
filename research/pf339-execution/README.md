# PF339 isolated Wine 11 execution experiment

This is a Linux-host verification harness, not an Android game-launch implementation. A passing run does not authorize or enable the app's library execution path, remove `SECURITY_HOLD_ENTRY`, or verify Snapdragon/Adreno rendering, touchscreen controls, persistence, or Android device behavior.

The GitHub Actions job in `.github/workflows/preview-339-live-gaming.yml` is the canonical runner. It builds Wine 11 from the signed WineHQ repository, then runs the fixture in a networkless, read-only-root container with bounded resources. The verifier checks the Wine runtime inventory, runs a controlled AMD64 PE32+ executable, collects bounded stdout/stderr and its exit code, captures X11 root frames, injects XTest click/key input, and confirms the fixture's pixel transition and acknowledgements.

The nine Python tests cover positive evidence validation and negative cases. The end-to-end run is required as well; unit-test success alone is not a runtime pass. Evidence is written to the supplied results directory as `execution-report.json`, frame captures, logs, and the runtime inventory.
