# Engine investigation — 2026-12-06

## Observations on Android preview 125
CONTROL_NO_DISK, RAW_READ_ONLY, SNAPSHOT_PAUSED and ROM_WITH_SNAPSHOT passed. BIOS_RAW_READ exited 132 without the boot-sector entry marker. Base fixtures remained unchanged. The crash is not established to be a particular instruction or firmware bug.

## Upstream evidence and decision
- Termux issue #12261 (https://github.com/termux/termux-packages/issues/12261) documents a closely matching ARMv9 disk-boot SIGILL. A reported native crash frame is in Bionic siglongjmp. This is a hypothesis, not a diagnosis of PlayForge. Do not import workarounds that remove security checks.
- Android NDK https://developer.android.com/ndk/guides/ndk-stack documents symbolization of native crash traces. Obtain the signal code and top native stack frames using ordinary authorized developer diagnostics before modifying the emulator.
- QEMU https://www.qemu.org/docs/master/system/linuxboot.html documents direct kernel/initramfs boot. Validate a small fixed Linux disk read/write fixture in CI before proposing Android integration. This is an independent experiment, not a bypass of platform policy and not evidence that disk I/O works on Android.
- QEMU https://qemu-project.gitlab.io/qemu/about/build-platforms.html warns that TCI is very slow and not recommended for ordinary use. Treat it as research/diagnostic fallback, not the production gaming engine.
- Winlator https://github.com/brunodev85/winlator and Box64 https://github.com/ptitSeb/box64 show established user-mode compatibility architecture, while DXVK https://github.com/doitsujin/dxvk/wiki/Driver-support documents version-specific graphics requirements. Research supported device-compatible paths and licenses; prior Android memory protection failures remain unresolved. No weakening security checks.

## Release policy
Keep signed preview 125 as current. Do not publish a new APK solely to test a speculative cause. First run independent reference tests, inspect native crash evidence if available, and select a supported approach. Combine verified changes in a single manually initiated on-device validation; no automated runtime launch or device policy changes. Preserve package ID, signing and data. Games, FPS and GPU compatibility are not established.
