# Preview 127 — Android device result (2026-12-06)

## Observed
- Fixed Linux Disk: FAILED; exit 132, complete output, inputs unchanged, no stop reason.
- Elapsed 70,578 ms; Ubuntu Linux 6.8.0-155-generic discovers the 1 MiB ATA disk as sda, then output stops after PF_INET6 registration. No PID1/read/write success markers.
- Preview 126 had three Android crash records: SIGILL/ILL_ILLOPN, ESR 0x72000000 PAC exception, Bionic siglongjmp+428, QEMU qemu_coroutine_switch+104, thread_pool_submit_co and raw_co_prw. Exact build-126 source mapping: util/coroutine-sigaltstack.c:283 (run 47590332415).
- Preview 127 used QEMU 10.2.0 sigaltstack with coroutine pool disabled, reviewed SHA256 c7752cea87833cf9ce77b5d23f8d9b117827ee8f0f4928f3bc6324093d511859. Device test disproves no-pool mitigation as sufficient. New crash stack has not yet been collected; same cause is strongly suspected, not proven.
- Published APK 127 signed with same certificate and package as 126; no data migration needed.

## Decision
Do not republish a no-pool variant, change disk size, or weaken PAC, SELinux, Android execution policy, Bionic checks, or other platform protections. Do not use the historical Termux security-check-removal workaround. Keep 127 installed; no automatic runtime execution.

## Next research gate
- Review upstream QEMU coroutine implementation and Android Bionic PAC contract. A plain ucontext configuration is not sufficient evidence: upstream ucontext also uses sigsetjmp/siglongjmp for switching. Evaluate a supported, properly authenticated context backend or an alternative execution architecture with an independent bounded coroutine/async block test before another APK.
- If needed, obtain only latest crash excerpt via existing authorized wireless ADB, without rerunning the guest, to confirm crash location and correlate with 127 symbols.
- Preserve package identity, signing certificate, data, corresponding-source availability, and existing security hold. No 128 publication until a new actionable candidate is reviewed.

References:
- https://github.com/termux/termux-packages/issues/12261
- https://android.googlesource.com/platform/bionic/+/f5bdee7fdf15e0c3bf77b215aea073b1beee3c02
- https://github.com/sameerwade99-beep/PlayForge-Runtimes/actions/runs/47590332415
- https://github.com/sameerwade99-beep/PlayForge-Runtimes/actions/runs/47591136719
