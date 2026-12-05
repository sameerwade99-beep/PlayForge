# GameNative integration review (not an imported or runnable fork)

Requested baseline: GameNative v1.3.0-prerelease, upstream commit 231d1365cf1a09b7f1763cfaebd3906628ec1381, published 2026-10-04.
https://github.com/utkarshdalal/GameNative/tree/231d1365cf1a09b7f1763cfaebd3906628ec1381

Upstream release notes report Rockstar support via headless Steam tested with RDR2, GTA V Legacy, GTA IV and LA Noire. No claim of GTA V Enhanced or GTA Online compatibility. Stable v1.3.0 followed on 2026-10-14. v1.4.2-prerelease (2026-12-03) reports Android 17 crash fixes, Rockstar support for Epic and removal of libredirect for performance; review exact code and rights before importing anything.

## License gate
Upstream Kotlin/Java application is GPL-3.0; third-party notices at the pinned commit identify proprietary libredirect.so and libsteambootstrap.so. The latter has intentionally withheld source and is relevant to real Steam. Do not copy or redistribute proprietary binaries without permission. Do not reconstruct hidden Steam interfaces or bypass Android security, DRM or ownership checks. Review all bundled runtime archives and licenses, including source correspondence, before distribution. 
https://github.com/utkarshdalal/GameNative/blob/231d1365cf1a09b7f1763cfaebd3906628ec1381/THIRD_PARTY_NOTICES

## Planned integration
- Preserve existing PlayForge main branch and APK. The review branch is not yet a GameNative fork.
- Retain upstream permitted open-source engine and store integration rather than rebuilding it. Obtain permission or supported alternatives for proprietary dependencies before promising feature parity.
- Keep PlayForge branding, Arabic/English, top settings, tablet layout, manual runtime execution. Remove upstream automatic AI execution and review telemetry and privacy before release.
- Existing package com.playforge.playforge differs from app.gamenative. Audit hard-coded authorities, data schemas and migration, signing continuity, versionCode > installed build, and APK upgrade tests before any release.
- Validate Android 17 using modern supported flavor, no lowered security settings. Use legal game ownership and official login flows only.
- Reproduce clean build and license gates in isolated CI, then validate limited on-device game tests before publishing. No claim of successful import, build or game compatibility yet.
