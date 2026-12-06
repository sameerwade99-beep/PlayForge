# Preview 128 — device diagnostic (2026-12-06)

## Observations
- Published 0.1.0 (128), QEMU 11.1.4 TCI, Android API 34, sigaltstack, coroutine pool disabled.
- Engine SHA256: c1d3477fb5e095aba0c8717e9c16084a7867f534805ded4af4604323a9e1ac26.
- Native statx compile/link and independent ELF/source review passed; these are not device execution tests.
- User device fixed Linux disk report: FAILED, exit 132, 84,895 ms, output complete, input unchanged, no stop reason. Guest identifies sda as 2048 sectors (1 MiB). Last serial line: NET: Registered PF_INET6 protocol family. No PID1 or disk verification success.
- Same observed failure pattern in 126, 127, 128. Updating QEMU and API was insufficient. New 128 native stack is not yet available; do not claim identical PAC exception until confirmed.
- Preview 126 crash records: PAC exception ESR 0x72000000, Bionic siglongjmp+428, qemu_coroutine_switch, thread_pool_submit_co, raw_co_prw. Exact old source line util/coroutine-sigaltstack.c:283.

## Next gate
- No new guest boot required to read existing crash buffer using authorized wireless ADB. Capture latest PlayForge native crash signal/ESR and first relevant frames; redact unrelated data. Compare to 128 exact reviewed ELF with addr2line.
- Upstream ucontext also uses sigsetjmp/siglongjmp; a configure-only switch is not a demonstrated fix. Current Termux packaging still references issue 12261; do not import patches that weaken pointer authentication or platform protections. Research a supported authenticated coroutine context mechanism and a focused coroutine / asynchronous block test. Do not assume TCG JIT fixes host context switches.
- Preserve user data, package identity, signing, offline manual diagnostic scope and source availability. No speculative APK 129 publication.

References:
- https://github.com/termux/termux-packages/issues/12261
- https://github.com/termux/termux-packages/blob/master/packages/qemu-system-x86-64-headless/build.sh
- https://github.com/sameerwade99-beep/PlayForge-Runtimes/actions/runs/47593177596
- https://github.com/sameerwade99-beep/PlayForge-Runtimes/actions/runs/47594127082
- https://github.com/sameerwade99-beep/PlayForge/actions/runs/47594302454
