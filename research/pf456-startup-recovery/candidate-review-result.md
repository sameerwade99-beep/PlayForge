# PF456 — candidate assembly and isolated test status

User authorized the deterministic alternative for testing after the original archive was confirmed unavailable on the device. This is not a release approval before all requested gates.

## Completed evidence

- [Runtimes inert candidate review run 53051493394](https://github.com/sameerwade99-beep/PlayForge-Runtimes/actions/runs/53051493394) completed successfully; job 164274729491 records two matching fixture inputs and all five expected candidate kernel/ramdisk/firmware member hashes.
- Evidence artifact 18364219719, outer ZIP SHA-256 1d725816a14b488b940ef3b46846dbc3831f2d57ba4980dd5b5c8a8d12dcb023.
- Inner deterministic candidate archive: 15345325 bytes; SHA-256 4b51ceec6f12165640a20ac2a924c1c0fc9a0263fd01f00d400fef0f4481478b.
- Exact five staged member bytes: 15731174. Independent local download and verification: 5/5 match candidate pins. Kernel and all three firmware pins match PF454's original pins; initramfs differs as documented.
- Firmware derived from the historically pinned QEMU 10.2.0 source archive whose SHA-256 was verified. The review artifact retains QEMU COPYING, source metadata, original init.c, package metadata, and the manifest. Full redistribution/license approval remains unproven.

## Current fresh test

[Linux candidate offline ARM64 host boot run 53051670665](https://github.com/sameerwade99-beep/PlayForge-Runtimes/actions/runs/53051670665), commit 7a36630f1893a6fedbecdb7d8b82a0705245b123, in progress at the time of recording. It uses the exact review archive and checks every fixed component before executing a bounded offline Linux guest diagnostic on a Linux ARM64 host. It is not Android execution, Wine certification or a PF456 APK.

## Remaining gates

- Verify the completed new Linux run; do not promote historical results to new PF456 tests.
- Obtain genuine Wine and 64/64 regression evidence on the relevant runtime/device. No ADB-connected Android device or local SDK/Flutter/Wine/QEMU executable was available in this session.
- No candidate pin promotion, APK compilation/signing, installation, or publication until the explicit trusted-artifact/release gates are met. Existing PF454 data and original signing workflow remain unchanged.
