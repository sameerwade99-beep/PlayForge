# PF395 – functional Home and About, research source only

This candidate does not change production source, workflows, runtime payloads, or an APK. No Flutter/Android compilation has been started. Use only after the independently reviewed native PF394 source replay succeeds.

## Provenance and preflight

- PF301-stream Home blob 0fe97188e8fbc1a5620cb6df7dad542b1a325a0b; exact deployed cover injection recorded in PF355 run 51688934205 job 159783373331, cover SHA-256 72a1c0afec17ae2862dfc1c45ad48fa45d10ec0b89e244d2a9cc054a054c3d9d.
- PF301-stream Settings blob b1d78cd48a9c70770251140ba693a19264e94932.
- Exact PF355 generated compiler source artifact 17811291750 SHA-256 1a5348168140ee8afca51904272555bdd3511b9e735314643ff40695744466ea; game_library_screen.dart SHA-256 0c33811f256e76bd0e169e0cf7ccd316c82ddda493b306983fa676c08be27079. The four library insertion anchors and existing MainActivity settings handler anchor were checked unique in this artifact.
- Later native-only PF393 retained the existing Flutter assets. Do not assume PF394 MainActivity hash: derive it independently from its exact generated-source proof. PF393 prior source is 969ebe7751a2086ccff09d8d95ae01aceeac5204703b1a63505bce0653a01589.
- Run prepare_home_about.py against the **generated** source tree with the same pinned Dart SDK used by the retained Flutter recipe, first without --apply. Review the before/after hash inventory. A mismatch is a review blocker: retrieve exact source and review finite differences, do not relax pins or overwrite unknown code. Home canonical equality is based on documented deterministic PF301 + cover overlay, not an independently retrieved deployed full Home source.
- If exact current source passes, run the same command with --apply. Run Dart format/analyze, all previous widget tests, additional pf395_home_about_test, all prior native/Kotlin and security tests, and DeveloperLinks395Test. Compiler/widget/device proof remains pending. Inspect actual landscape and portrait RTL/LTR, font scale and contrast; only then proceed with a consolidated Flutter update. Flutter changes require one actual Flutter rebuild; preserve signed package, all non-UI protected native/guest/runtime assets, previous update path and user data.

## Functional scope

Home displays up to three last-added records from the *same successful library list* (native insertion order, no timestamps or played-status claim). It shares only names through an internal widget callback, never SAF paths or duplicate list requests. Busy/error keeps last confirmed list and labels its state. Add opens the existing folder picker from the existing GameLibrary screen, with native validation/cancel unchanged. Existing Games/Engines/settings navigation retained. Real native Update Center action is invoked explicitly. No new engine selection, launcher/network, fake FPS, component/catalog, or runtime controls.

About renders installed package metadata (name/code) rather than hardcoded 301. Developer credit is Arabic أحمد القطيشات / English Ahmed Qteshat. Two accessible icon buttons invoke only fixed approved Instagram/Facebook destinations via external HTTPS ACTION_VIEW and reject arbitrary input; no social SDK, embedded browser, new permission or background traffic. Existing native busy/focus protections retained.

## Tests

New widget test cases cover landscape constrained header, last-added order and long name, reused folder selection cancellation, narrow Arabic RTL and BUSY, About version, explicit link and update actions. Native whitelist unit test rejects arbitrary URL, injections and invalid argument types. Existing tests must be retained; if responsive tests find a genuine UI issue correct only that source. Python source AST valid, exact authenticated anchors checked, no tests executed with Dart/Kotlin yet.


## Verified source-only results (2026-12-25)

Current scope: generated PF355 game-library source (unchanged Flutter payload retained through PF394), exact PF301 Home shell and Settings replay, original 61769 branded dashboard overlay, PF330 live Dart source, exact PF394 generated Android MainActivity from authenticated compiler artifact 17863322364 run 51824299346 SHA-256 3892e0fef344d94bf89297f08803aa2cee9326fd1f61063924f96c172ba93028. MainActivity input SHA-256 verified 969ebe7751a2086ccff09d8d95ae01aceeac5204703b1a63505bce0653a01589.

- Run 51829128477 / artifact 17865720676 SHA-256 88b024689941103588c3c41cf2eba55eb4ea30537368ed0a471237755f5a4aae: exact source preflight and application passed, Flutter analyzer **0 issues**, new Home/About widget tests **3/3**, existing Settings tests **3/3**, native whitelist JUnit **2/2**. Historical Home shell regression failed because its original PF305 mock was omitted from the reconstructed test fixture, leaving a 10-second list timeout pending (not a new production change).
- Retry only the failed historical test: run 51829400467 / artifact 17865687516 SHA-256 8e9b0cbf6d023f3e3248b0ff004f4b73708cfda56e10f524851877d17b509b60, original library-305.sh empty-library mock restored in fixture only. **1/1 PASS**, marker PF395_HISTORICAL_HOME_SHELL_REGRESSION_OK. All seven generated source/test output SHA-256 values exactly identical between the two runs.

Combined scoped proof: 7 passing Flutter widget tests plus 2 native whitelist tests. No source candidate modification between primary and successful retry, no native runtime or APK build/signing.

Output source SHA-256:
- home_screen.dart: f8111d302153cef9284bb0c4722e9eba16a375bf2e356f3bdc85df85165fd78f
- settings_screen.dart: f0e82ef4e4770a1a07d34c66b8b4d4fa4403f4ad4672f3766201742dd90405fb
- game_library_screen.dart: 53601f00919434cc10dcc416b764f884b3db00e4a297cee658b4e03edebe0725
- MainActivity.kt: fa89953a0de81eb1c6d36e5bd07d0e697c6d490c554ba1275d3fed34ac6dfde7
- DeveloperLinks395.kt: 467a880c017f8c5a8db65ea4eee23c4b01e5aa9ab92d7001a7a0c31bafe0e1af
- DeveloperLinks395Test.kt: a719166bed710795238ebaf9b06d47324435892e7e290a71475b1f10ddd32124
- pf395_home_about_test.dart: f617d8e8e784c7d677fccc1f6651533d37d02eb92e2ffccadbe4dd27e7cbfbb7

This is an isolated historical Flutter fixture using exact changed component inputs and authenticated PF394 native source, not full production Android MainActivity compiler/device proof. MainActivity inserted channel still needs full Android compilation, and full deployed Flutter source replay/gate before consolidated release. Existing real gameplay, runtime, per-game profiles and previous About/update path must be preserved.


## Truthful fixed execution profiles (validated separate patch)

Apply prepare_profiles.py *after* prepare_home_about.py, against exact game_library_screen.dart SHA-256 53601f00919434cc10dcc416b764f884b3db00e4a297cee658b4e03edebe0725. Run preflight with --dart and then --apply. Output SHA-256 f1ca4aa7a07ad6f15c397337e9dbb563f48976252e25663b593d578473e3e5bf.

The native PF394 compiler proof shows FixedSession315 CPU=8, RAM conditional on direct355 (DirectConfig355) vs prepared=3072, and GameLibrary301 prepared validation reads exact saved cpu/ram/resolution. Existing direct launch reads the selected folder independently of these preferences. Prepared launches explicitly request two or four render workers; that is not a measured performance claim.

The UI exposes fixed direct 8/4096/1280×720 and required prepared 8/3072/1280×720, distinguishes saved record values from actual launch profile, preserves arbitrary previously saved records without silently changing them, and removes misleading arbitrary runtime selectors. An explicit required-prepared-profile preset updates the pending fields only; Save uses the original native settings channel. Cancel makes no settings call. No engine change, game certification, or fake runtime toggle.

Source-only run 51830323916 job 160237402319 completed SUCCESS; exact source preflight, analyzer 0 issues, two widget tests passed (English cancel, Arabic explicit preset saving exact existing arguments, no launch request). Artifact 17866405312 SHA-256 d78ea4421e2044bf8ebbbba61967f2161306d61847c34dbff059ba07f1630238. This is additional scoped Dart validation, not a complete Android build.


## PF396 complete historical Flutter source recovery — verified, no APK

**Approved source artifact:** [run 51832439742 / artifact 17867205347](https://github.com/sameerwade99-beep/PlayForge/actions/runs/51832439742/artifacts/17867205347), 899810 bytes, SHA-256 `a9940843ec12ef973b3bff885c2e96084bb38ff5d8c5eb157ce66b357c73064e`. Contains complete original Flutter application and test source under `replayed-flutter/{lib,test,assets}`, original branding, `pubspec.yaml`, resolved `pubspec.lock`, `analysis_options.yaml`, full `replayed-flutter.sha256` inventory, and actual source/test logs.

- Independent original generation replay stages through 189, 190–223, 228–268, 269–301, 305, nested 308, 311–330, 338, 340 and 345→352 were recovered from exact pinned source producers. Run 51831996465 retained the source-only checkpoint artifact17866214617 SHA-256 04eae203e23efef2cbbfedd898c0f7b3e751c48698e631af4c3dda359dbf6d2d. Its final comparison surfaced the known historical source proof formatting mismatch, not a compiled package. The only RuntimeTools executable difference was one original native Vulkan Surface card from the independently pinned preview-223-vulkan-surface-reviewed.sh.
- Prior PF353 original validation workflow (run51616761849/job159542304240) used exact signed-source archive17780451622 SHA-256 8d2c3a344acb55ae103f1211c6d87c46679a521f3d42c8190cea40dadfb59d24 containing complete final heavy source (not compiled AOT reverse engineering). Exact original source-only producer `prepare_flutter_replay.py` blob81bf90e83bcdff42a0a7b4be0ec415d91a8723db reconstructs omitted base source and tests using pinned historical source fragments. `recover_flutter396.py` runs that exact previous producer, verifies all 13 old protected source hashes, checks exact historical formatter-only engine test normalization, and crosschecks every original lib Dart file against independent full replay (exact or formatter-equivalent). RuntimeTools final SHA-256 `0426743832dc6fea166980e454237fa47868dee01b26c23119e52c64b284e745` (281546 bytes), with the authentic Vulkan card restored, and all other historic functionality intact.
- Exact final PF355 game library and direct test overlays authenticated against original compile source and direct-test proof. 29 Dart source/test files. Actual Flutter analyzer **0 issues**, all **36/36 original widget tests passed** in source-only run51832439742. No native engine, guest compilation, Flutter APK, or signing performed.
- Future consolidated UI update must start from this exact retained source artifact (verify artifact metadata, ZIP SHA, and contained file checksum inventory), not a base checkout with incomplete RuntimeTools. Apply `prepare_home_about.py` against latest exact approved generated MainActivity and the verified retained Flutter source, then `prepare_profiles.py`. Revalidate all original/new tests and independent Android compilation and protection gates after integration. Do not claim tablet gameplay from widget tests.
