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
