# PF351 actual tablet renderer result and PF352 integration scope

User-supplied actual OnePlus Pad 3 report on 2026-12-24 (isolated PF351 VirGL diagnostic) recorded `PF351_ISOLATED_RESULT PASS`. This is a summary of the report, not a generated or reconstructed raw device log.

- Android renderer Adreno 830, EGL/GLES 3.2 driver V@0800.80.1. Actual QEMU/virtio-gpu 3D_FEATURE=1, guest renderer VirGL Mesa 25.2.8.
- All 13 raw GLES/dual-transition cases passed: original fixed triangle 1352 green pixels, ordinary MRT both exact, target1-only exact direct and alias, no out-of-range dual-source acceptance, and dual blend off/on/off.
- Verified renderer source: PF351 host QEMU/VirGL run 51573202161, evidence artifact 17762778158; Android isolated run 51573860830, APK artifact 17763990831, evidence artifact 17762563554.
- Device-tested standalone unisolated libvirglrenderer.so SHA256 35047189d279990c1282c8bd91f8fa35e4f5ea2651c0e28a2bf22f239082a4fa. PF352 stages the exact isolated counterpart (only SONAME substitution), SHA256 d5b633bf423e7307d546d6491b65e5bc7cb4b9f4ad63d2c304d624ec78dcdcb9.
- Original PF349 Wine guest uses Debian12 Mesa22.3.6; the standalone PF351 guest is not that Wine disk. Wine FL9.3 FXC, independent RGBA, CPU/GPU transfer, 64-frame and all old security gates remain unchanged or strengthened.
- Original external imported Wine disk remains required by same hash, unchanged. Archived recovery disk has different compressed and raw hashes; it was rejected for exact original host reproduction, never substituted.
- The PF352 main signed preview has not been certified for Android Wine acceleration, games, gameplay or performance before actual device test. Its success markers remain dependent on actual Wine and independent pixel proof.
