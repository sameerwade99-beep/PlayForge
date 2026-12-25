# PlayForge future modular distribution — user-requested product constraint

The user wants the final core application to be lightweight, with an approximate target of 80–100 MB, and to download only verified runtime modules needed for the chosen game or feature. This is an engineering target, not a demonstrated final APK size: the previously retained unsigned Android-only shell was about 87.6 MB, but was incomplete and not an installable product. Current signed research baseline is not to be altered or migrated just to reduce size.

## Required invariants
- Preserve current application ID, original signer, user data, saved library entries and existing authorized game-source grants. Migration must be separately reviewed, explicitly tested for upgrade/rollback and not destructive.
- Keep signed core update independent from optional immutable versioned runtime modules. Each runtime has a manifest pinned by digest, clear provenance, compatible ABI/API/schema, explicit size, dependency list and independently verified bytes. Do not load arbitrary remote code or bypass Android platform security.
- Runtime retrieval is on demand after user chooses feature; reuse already verified unchanged modules and download only missing or updated content. Use staged private files, exact lengths and SHA-256 checks, atomic completion, bounded storage and resume/cancellation. Fail closed on mismatch, partial files, insufficient resources or missing dependencies.
- Separate diagnostic/test artifacts from production core and production runtime modules. Research previews don't become production merely because they passed hosted tests.
- Track measured APK/module download sizes and on-device disk usage honestly. Do not promise 80–100 MB until final measured signed APK and upgrade tests verify it.
- No disruptive repackaging, release migration or deletion until current Steam/storage capability proof is complete and modular architecture is reviewed as its own change. Existing protected PF356 artifacts remain immutable.

Current priority is genuine Steam/Rockstar launcher compatibility, safely isolated persistence and writable overlay while preserving direct read-only game source, then actual device graphics proof.
