# PlayForge engineering quality gates

## Observed baseline — preview 121
- Android ARM64, fixed QEMU TCI Linux boot: 91.983 s including verification, guest exit 0.
- Wine VM with 5 GiB guest RAM: 1450.105 s including verification, Linux userspace/storage/Wine version passed, prefix/CMD/PE64 failed. Internal WineBoot wait timed out. The initial initramfs finished unpacking at guest timestamp 1079.08 s.
- GitHub ARM64 reference: Wine 8.0 console fixture completed (independently revalidated). This is not Android game compatibility.
- Prepared prefix / disk research is independent and must pass native x86_64 then ARM64 tests before Android integration. Keep base-image hashes unchanged and the network disconnected.

## Architecture decisions
- QEMU TCI is a diagnostic fallback, not an accepted production gaming engine. Upstream documents its poor performance: https://www.qemu.org/docs/master/about/build-platforms.html
- Evaluate faster, supported execution backends separately using pinned, fixed workloads. No weakening Android security, no unverified executable downloads, no automatic execution.
- Do not publish claims of DirectX/Vulkan compatibility based on a native Android triangle, a version probe, or a simulated PE test.
- The preview UI should present the current workflow and keep advanced diagnostics accessible without implying unavailable functionality is implemented.

## Measurement protocol
Record exact build, engine hash, device ABI/model, OS, RAM, thermal state and workload. Measure cold and warm runs separately, at least three runs under comparable conditions; retain median and slowest measured run. Separate host verification, guest boot, prefix setup and actual execution timing. Record real host peak memory and storage, and whether the run completed or was stopped. No fabricated FPS or inferred gaming performance.
Use a release/profileable variant for production UI benchmarks when available, not debug timing as a production claim: https://developer.android.com/topic/performance/measuring-performance

## Release gates
1. Flutter analysis/tests and Android build pass, signing certificate matches prior preview, versionCode increases. Preserve application ID, user data and settings.
2. Fixed offline diagnostics pass on the device; failed or cancelled results must remain visibly distinct. No concurrent heavy operations.
3. For the prepared-prefix path: disk boot, Xvfb, prefix, CMD and real PE64 exit 42 pass; compare with the same workload under the previous path. Target at least a 50% reduction in time to Linux userspace versus the large initramfs path and lower guest RAM, but do not claim achieved until measured on device.
4. Before enabling graphics or external games, validate actual Windows rendering and input/audio, sustained thermals and frame times on representative games. Treat Steam, Rockstar and Epic as future integration until each is independently demonstrated.
5. Review component licenses, source/provenance and redistribution rights, and ship a stable production signing configuration before public production distribution.

## Current scope
The runtime center UI refactor and widget tests do not change the emulator or Wine execution policy. Keep preview 121 as the last published build until the next release is independently verified. No production FPS targets are guaranteed.
