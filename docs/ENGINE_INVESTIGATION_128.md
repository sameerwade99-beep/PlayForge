# Preview 128 — device diagnostic (2026-12-06)

## Observations
- Published 0.1.0 (128), QEMU 11.1.4 TCI, Android API 34, sigaltstack, coroutine pool disabled.
- Engine SHA256: c1d3477fb5e095aba0c8717e9c16084a7867f534805ded4af4604323a9e1ac26.
- Native statx compile/link and independent ELF/source review passed; these are not device execution tests.
- User device fixed Linux disk report: FAILED, exit 132, 84,895 ms, output complete, input unchanged, no stop reason. Guest identifies sda as 2048 sectors (1 MiB). Last serial line: NET: Registered PF_INET6 protocol family. No PID1 or disk verification success.
- Same observed failure pattern in 126, 127, 128. Updating QEMU and API was insufficient. Preview 128 native stack subsequently confirmed PAC exception, ESR 0x72000000, Bionic siglongjmp+428 and same function offsets as 126.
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

## Device comparison follow-up (2026-12-06)
- Independently reviewed upstream coroutine test passed eight selected basic and locking cases in Termux. Upstream thread pool submit-co case also passed with exit 0; test binary SHA256 6403c45a580ef94d58e1e4407b0be165ef9006e5e8c7aab11d3a9f510e95ad6f.
- The exact preview 128 engine, extracted from the APK and matched to the pinned SHA256, was run in Termux with the same verified kernel, firmware, fixed 1 MiB snapshot and initramfs, one guest CPU, 512 MiB RAM, no network. First run (terminal stdin and redirected log) timed out with exit 124 and empty log. Second run (stdin /dev/null and output pipe) booted through sda detection and stopped after NET: Registered PF_INET6 protocol family, guest time 50.054098 s, with exit 132; disk and initramfs hashes remained unchanged. The Termux native crash stack is not yet captured, so matching PAC ESR is a hypothesis, not a confirmed observation for this run.
- This excludes Flutter or the PlayForge launch context as the sole necessary condition. Simple coroutine and worker pool unit tests do not reproduce the full block-path failure. No fix demonstrated.
- Next: compare the installed Termux QEMU version and package provenance (read-only), capture the most recent existing native crash stack if available, then design a minimal block-layer reproducer; avoid more identical full-guest tests. Do not weaken PAC/BTI or substitute a security-check bypass. No APK 129 publication until evidence warrants a change.

## Successful reference engine comparison (2026-12-06)
- Device reports Termux qemu-common and qemu-system-x86-64-headless 1:10.2.1 (aarch64).
- With the same verified guest kernel, BIOS, 512 MiB RAM, one guest CPU, fixed 1 MiB RAW snapshot and initramfs used in the failing preview 128 comparison, the installed Termux QEMU completed all five PLAYFORGE_LINUX_DISK markers, powered down normally, and exited 0. Guest clock at power down was 4.224807 seconds (not a host stopwatch measurement). Both fixture.raw and probe.cpio.gz retained their original checksums.
- This provides a positive device reference: the guest and fixture can work on this device. It does not prove that changing QEMU versions alone or copying the Termux binary into the APK will fix the crash.
- Current upstream Termux packaging includes a local ARM64 setjmp compatibility implementation and uses normal TCG rather than the interpreter. The exact historical recipe and installed binary still need provenance comparison; preserve platform PAC/BTI protections and do not adopt a workaround that weakens them without a security-compatible design. Compare the executable and symbol metadata read-only first. No APK 129 publication or change to installed user data.
- Reference: https://github.com/termux/termux-packages/blob/master/packages/qemu-system-x86-64-headless/build.sh

## Native TCG comparison result (2026-12-06)
- QEMU 11.1.4 API34 native TCG research candidate built in runtime workflow 47600139830 at commit b31423336ccd2403c7cb68eb7894da511ad0896b; independent static review 47600805706 passed. Engine SHA256 aa3bfe2548a6f21e005207b118fff009a6cb48ba8da000037043e332c3a42ffa. Device verified the same digest before execution.
- With the previously verified fixed Linux guest and 1 MiB snapshot, the candidate advanced beyond IPv6 registration and disk enumeration to EVM initialization, guest timestamp approximately 2.667 seconds, then exited 132 before /init or any success marker. fixture.raw and probe.cpio.gz checksums remained unchanged. Guest timestamps are not wall-clock benchmarks.
- Changing TCI to native TCG alone did not resolve exit 132. Exact signal cause and native stack for this run remain unverified; do not assert matching PAC exception until crash buffer is inspected. Reference Termux QEMU 10.2.1 still passed the same guest and disk test.
- Next evidence: read existing Android crash buffer for qemu-native-tcg-research (no guest rerun) and compare installed reference ELF/dependencies. Do not change PAC/BTI or platform policies, publish APK 129, or repeat full guest tests before inspecting evidence.

## Native crash confirmation (2026-12-06)
- Device crash buffer confirms both extracted preview 128 TCI (05:42:36) and native TCG research (06:00:19) terminate in Bionic libc.so siglongjmp+428, relative PC 0xd046c, ESR 0x72000000 (PAC exception 0x1c), SIGILL code 2. Native TCG process uptime 5 s, reported frame #01 PC 0x525a8c; only two frames available, so exact caller not yet symbolicated. PAC keys are enabled in the reported native TCG process.
- Native TCG improves boot progress but does not eliminate this host failure. Reference Termux package 10.2.1 remains the positive control. Termux issue #12261 documents a similar failure and local setjmp compatibility workaround, not a proven root-cause fix for our build. Do not adopt a replacement that removes authentication or weaken platform security.
- Next: read-only reference binary dependency and symbol inventory and compare coroutine build provenance; pursue a security-compatible context implementation or thread ownership fix only after evidence. No APK 129 release or engine replacement at this stage.

## Reference ELF inventory (2026-12-06)
- User's readelf output for installed Termux QEMU 10.2.1 shows dynamic dependencies including GLib, libc, libpixman, libgnutls and others. No matching setjmp/longjmp/coroutine_switch symbols were printed; absence in this inventory is not proof of exact implementation, especially for stripped binaries. Android ident note present; no conclusion about runtime PAC/BTI enforcement can be drawn from it alone.
- Public Termux issue #12261 and current packaging identify a historical compatibility workaround that replaces security-checked context functions. Do not copy or link that workaround as a fix. Exact installed package recipe is still unverified.
- Next: symbolize candidate #01 using the existing binary and corresponding build evidence, inspect coroutine ownership and context lifetime, and evaluate a context implementation compatible with Android security guarantees. No more full guest reruns required for this stage; no APK 129 publication.

## Symbolization follow-up (2026-12-06)
- On-device llvm-addr2line for native TCG reported PC 0x525a8c as nvme_process_db, hw/nvme/ctrl.c:8563. The test attaches IDE, not NVMe. The two-frame tombstone also reports mapping offset 0x348000, so direct symbolization is not sufficient evidence of the actual caller. Compare ELF LOAD offsets/virtual addresses and coroutine symbol ranges, and examine candidate call-site instructions before attributing the crash to any device.
- Bionic siglongjmp PAC exception remains confirmed. No fix, new APK, or runtime security change.

## ELF mapping follow-up (2026-12-06)
- Device readelf reports executable PT_LOAD p_offset 0x348ae0, p_vaddr 0x34cae0 (delta 0x4000); qemu_coroutine_switch symbol 0x871a24, coroutine_trampoline 0x871968, thread_pool_submit_co 0x871d40, undefined siglongjmp. Mapping-relative interpretation of tombstone #01 PC 0x525a8c and offset 0x348000 gives candidate ELF VA 0x871a8c, exactly qemu_coroutine_switch+104, matching prior named PlayForge frame. This remains a candidate until disassembly confirms call site and frame mapping semantics; direct lookup of 0x86da8c instead produced uffd_query_features.
- Next: verify candidate address using addr2line and disassembly of qemu_coroutine_switch; keep security protections and existing APK unchanged. No full guest rerun or release needed.

## Confirmed coroutine symbolization (2026-12-06)
- Device llvm-addr2line resolves corrected candidate VA 0x871a8c to qemu_coroutine_switch, util/coroutine-sigaltstack.c:283. Disassembly confirms BL sigsetjmp@plt at 0x871a8c and BL siglongjmp@plt at 0x871ab8. The reconstructed frame corresponds to a saved/resumed context location, not necessarily the instruction that directly invoked the failing siglongjmp.
- Android native report identifies the actual fault in Bionic siglongjmp+428 with ESR 0x72000000. AOSP ARM64 setjmp implementation authenticates the restored return address; exact vendor libc instruction and reason for invalid authentication remain unverified. Candidate causes include invalid context lifetime, cross-thread ownership, or corrupted saved state; none established by this symbolization alone.
- Next design: instrument coroutine context save/restore ownership and lifetime with bounded diagnostics; check supported context alternatives and test full block path with fixed offline inputs. Keep Bionic authentication, PAC/BTI, existing APK and input data intact. Do not replace security-checked setjmp implementation. No APK 129 publication.
- AOSP reference: https://android.googlesource.com/platform/bionic/+/17d017b676f27ac4c87644756f19dc5ba7adcd57/libc/arch-arm64/bionic/setjmp.S

## Coroutine ownership audit device result (2026-12-06 11:46 +0300)
- Reviewed native TCG owner-audit artifact (build 47601864973, review 47618713218, engine SHA256 67619fe3aac7a731d85e52e6a2d6aa85f4fbb2924a48b9d24c8793881599e621) on OnePlus Pad 3 terminated with PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED saved=1 same_thread=0 and EXIT_CODE=134. Both fixture.raw and probe.cpio.gz checksums remained OK. This is the intended diagnostic abort, not a new observed PAC exception. It proves the attempted restoration of a previously saved context on a different Linux thread in this run, and strongly supports the cross-thread compatibility hypothesis for earlier PAC crashes; does not prove every previous crash had that cause.
- Pinned upstream v11.1.4 util/async.c explicitly implements aio_co_reschedule_self for moving coroutines between AioContexts; util/qemu-coroutine.c sets to->ctx on entry. A generic owner rejection is a diagnostic guard, not a functional solution. Do not force a coroutine back onto its initial thread without preserving QEMU's event-loop semantics; may deadlock or violate locking.
- Next engineering gate: identify first-entry versus resumed-context migration and its initiating AioContext path, then design a platform-supported context backend or an audited scheduling approach compatible with Bionic. Preserve PAC/BTI and native library protections. No additional full guest rerun needed to establish cross-thread restoration, no APK 129 publication.
- Sources: https://github.com/qemu/qemu/blob/v11.1.4/util/async.c ; https://github.com/qemu/qemu/blob/v11.1.4/util/qemu-coroutine.c ; https://www.qemu.org/docs/master/devel/multiple-iothreads.html

## Windows ADB crash-buffer confirmation (2026-12-06)
- User-supplied crash buffer contains eight SIGILL/PAC failures in the PlayForge and standalone comparison engines, all with Bionic siglongjmp+428, ESR 0x72000000. The ownership-audit run at 11:45:56 +0300 instead reports SIGABRT and libc abort+160, followed by audit executable PC 0x525c1c (mapping offset 0x348000). Only two frames are available; the initiating migration path remains unknown. The terminal's saved=1 same_thread=0 marker is independent corroboration of the guard trigger, not evidence of a completed fix.
- Termux package recipe and issue 12261 document an Android-specific context implementation difference. This is a useful explanation to investigate for the successful Termux comparison; it is not proof of the exact installed binary's build recipe. Do not adopt a security-check-removal workaround. Compare supported context/scheduling designs instead.
- Next gate: symbolization against the exact audit ELF, then bounded pre-abort context provenance (first entry versus resumed context, source and destination thread IDs and scheduling call sites), preserving existing security checks. No APK release or device policy changes.
- References: https://github.com/termux/termux-packages/issues/12261 ; https://github.com/termux/termux-packages/blob/master/x11-packages/qemu-system-x86-64/build.sh

## Independent Android context harness (2026-12-06 12:24 +0300)
- User device Termux/Clang standalone harness exited 0: PLAYFORGE_ALTSTACK_CAPTURED, PLAYFORGE_BOOTSTRAP_OK, PLAYFORGE_SAME_THREAD_1000_OK, PLAYFORGE_OWNER_CHECK same_thread=0 restore_attempted=0, PLAYFORGE_CONTEXT_PROBE_OK. Same-thread Bionic sigsetjmp/siglongjmp switching works for this fixture. No cross-thread restoration was attempted; the test cannot establish cross-thread compatibility.
- Device reports HWCAP=0xffbfffff, HWCAP2=0x3b6181. Linux upstream HWCAP_GCS is bit 32 of AT_HWCAP, not advertised in this result; the header-based hardware and thread-state probes reported unknown_header. This is not a direct query of QEMU thread GCS state. See https://docs.kernel.org/6.15/arch/arm64/gcs.html and https://github.com/torvalds/linux/blob/master/arch/arm64/include/uapi/asm/hwcap.h .
- Next gate: use already-created manual provenance audit (PlayForge-Runtimes commit bf67e66cef8a07d4ae0cad1cd80fe7ae16f736a4) to distinguish first entry, yield, termination, and resumed migration. Preserve existing Bionic authentication and current APK. No new release or build dispatch in this step.

## Fixed synchronous I/O comparison — Android device PASS (2026-12-06 13:29 +0300)
- Provenance candidate build 47633133881, SHA256 2cbe85cd872760f23541613ffdae304441ab2e30e56d3a054b03697f7978af79, reported saved_tid=25258 current_tid=25255 phase=switch action=enter target=coroutine; exit 134 and fixture checksums OK. Confirms resumed coroutine migration in this test, not initial bootstrap.
- Opt-in bounded synchronous regular-file read/write/flush research candidate, runtime commit d980029ea86b30e1745b8ec5cf6ada4b21f72552, build 47637418392, compact artifact 15983270026, engine SHA256 1af28d8f9c3ab2916b9ddbab6a505cc3f600c6a02ab658ba13e3cd93627467f7. Device terminal screenshot shows PLAYFORGE_FIXED_SYNC_IO_ACTIVE, PLAYFORGE_LINUX_DISK_PID1_OK, PLAYFORGE_LINUX_DISK_DEVICE_OK, PLAYFORGE_LINUX_DISK_READ_OK, PLAYFORGE_LINUX_DISK_WRITE_READBACK_OK, PLAYFORGE_LINUX_DISK_FIXED_TEST_OK, reboot: Power down, fixture.raw: OK, probe.cpio.gz: OK, EXIT_CODE=0. Guest elapsed approximately 3.35 s (not host wall time).
- This passes the exact offline small-disk guest test with existing Bionic calls and provenance/ownership guard retained. It supports the hypothesis that avoiding the asynchronous file I/O yield/wake path avoids the observed migration. Does not establish general migration support, Windows compatibility, or larger disk performance. Sync path is opt-in, bounded to regular files <=64 MiB and ordinary read/write requests <=1 MiB; larger requests and other paths retain original behavior. Blocking may stall the event loop. Do not remove the bound or ship as general disk backend.
- Next gate: independent static review and restricted in-app diagnostic integration (same package, signing and data; no general runtime activation). Preserve source provenance and license material. Continue general backend research separately. No APK 129 published at this point.
