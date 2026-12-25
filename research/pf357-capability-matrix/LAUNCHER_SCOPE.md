# PF357: official launcher and graphics capability are separate blockers

## Direct-source result from PF356 (OnePlus Adreno 830)
The actual device report shows verified peer, 538 complete direct source request headers, CLEAN_EOF, successful source mount/unmount, 60 root frames and eight tap acknowledgements. The launched GTA5.exe returned 5 after an explicit request to run the game through Rockstar Games Launcher. This is a real Windows-process startup, not gameplay certification. Guest renderer virgl (Adreno 830), Mesa 22.3.6 OpenGL 2.1. An OpenGL 4.4 and 3.2 context failed with WGL/EGL_BAD_MATCH; the diagnostics must not convert the host OpenGL ES 3.2 string into a claim of guest OpenGL 3.2 or Direct3D level support.

## Official Steam path
- User has a genuine Steam edition, so the relevant entry point is the official Steam client, then the purchased title, official Rockstar Games Launcher, user's genuine account sign-in and any email/account verification. Do not run an alternate executable as a substitute for required authorization.
- Rockstar's official process: https://support.rockstargames.com/articles/5WMfPm1EskH6ZSzI9rF3Jq/linking-a-steam-account-to-a-rockstar-games-account
- Entitlement verification and minimum graphics/OS/storage requirements: https://support.rockstargames.com/articles/lMQXeP2Z1mN3g9oZiBZFR/grand-theft-auto-v-pc-system-requirements
- Steam's existing-library process: https://help.steampowered.com/en/faqs/view/4578-18A7-C819-8620 ; its writable-library/update requirement: https://help.steampowered.com/en/faqs/view/21f5-8d5d-0141-7a5e .
- Official offline Story Mode still starts from the authenticated official launcher, with periodic online entitlement checks: https://support.rockstargames.com/articles/25mTxnG63MfCGZua50IhjH/launching-grand-theft-auto-v-on-pc-in-offline-mode

## Proposed separate opt-in profile; not implemented or approved
The current profile is offline, disposable, and the external source is read-only. It must remain that way. A separate, independently reviewed launcher profile would need:
1. Isolated user-owned writable Wine profile for official client installation, login and client-managed local state. No clone of a desktop account, session tokens, credential extraction/transmission or credential logging; user enters credentials only in genuine launcher.
2. A bounded, separately consented writable Steam library/overlay for metadata and legitimate client updates, never modifying the original USB source by default. Measure quota/allocation and stop on insufficient space; do not silently copy the complete game.
3. Separate reviewed networking capability, disabled by default and not added to the existing offline profile. Opt-in outbound official-service traffic only, no incoming port forwarding, no LAN/home-network access, no exposed host filesystem, no interception of TLS or secrets. Test routing and isolation with synthetic endpoints first. Official service dependencies/CDNs must be verified; do not claim a static domain list suffices before measurement.
4. User-authorized official installers only; no redistribution in PlayForge APK, no Rockstar/Steam service impersonation, no authentication or anti-cheat bypass. Before asking for a game test, establish legitimate client startup, genuine login flow, explicitly linked account, recognized library and official activation. Verify game-source hashes before/after all tests.
5. Retain app foreground/cancellation, thermal/RAM guards, original package/signing/asset gates and protected prior APK. Run a synthetic capability matrix without account or game data first.

If Steam does not recognize the read-only external installation or cannot perform a required update within an isolated overlay, stop and report the blocker rather than bypass account/license checks or modifying the source. User account sign-in and any agreement/verification are user actions. No claim this path is supported by Steam/Rockstar on Android Wine until tested.

## Capability matrix
The standalone synthetic Win64 matrix requests exactly 11_0, 10_1, 10_0 and 9_3. It records actual HRESULT/feature level and 16-pixel clear readback, with existing direct-source random-read and denied-write proof. The existing reviewed guest/native payload is not rebuilt. The initial hosted backend is llvmpipe + VirGL, not the user's Adreno; results cannot establish tablet GPU acceleration, game compatibility or FPS.
