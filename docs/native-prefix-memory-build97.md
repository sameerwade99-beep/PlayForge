# Native Wine 11 prefix compatibility — build 97 checkpoint

Device report, 2026-12-05; Android ARM64, 4096-byte pages. The user verified 841 staged files and all three native component hashes.

| Probe | Result |
| --- | --- |
| Private unmodified file mapping R to RX | success |
| Private copy-on-write modified file mapping RW to RX | EACCES (13) |
| Diagnostic data digest | unchanged |
| WineBoot | not started |

The native Bionic diagnostic reproduces the earlier PRoot/Box64 mapping refusal. This isolates the issue beyond the choice of Linux library ABI or CPU translator. The result is consistent with Android SELinux execmod restrictions, but an actual device AVC denial record would be required to confirm the precise enforcement mechanism. The preflight block is an expected protective outcome, not a crash. Version-only success is not Windows execution success.

## Decision

Keep build 97 and the verified data intact. Do not lower target SDK, disable SELinux or Play Protect, root the device, or override a denied mapping. No automatic WineBoot retry. No new APK merely to repeat the same diagnostic.

## Next engineering gates

- Review upstream Wine Android compatibility and supported executable-memory architecture for modern Android, without weakening device security. Require evidence of supported operation before another prefix test.
- Evaluate official virtualization availability and permissions; do not assume third-party access to AVF or a Windows-compatible guest.
- A software CPU interpreter without native guest-code execution is a separate research option, not a demonstrated gaming solution. QEMU documents TCI as very slow.
- Remote play is a distinct optional mode requiring a capable external host; it does not meet the local-execution objective.
- Keep original engines, staging hashes, app ID and signing continuity. Only publish an update once a substantive change passes tests.

References:
- https://developer.android.com/about/versions/10/behavior-changes-10
- https://android.googlesource.com/platform/system/sepolicy/+/master/private/domain.te
- https://source.android.com/docs/core/virtualization/security
- https://www.qemu.org/docs/master/about/build-platforms.html
- https://gitlab.winehq.org/wine/wine/-/merge_requests/10569 (upstream proposal; not evidence of solving execmod)
