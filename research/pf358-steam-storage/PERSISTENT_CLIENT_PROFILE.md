# PF358 design for a legitimate Steam/Rockstar client profile (research only)

## Current verified boundaries
PF356 reads the user's selected game files in place over private, read-only FUSE and does not copy the game. The real GTA V executable requested the Rockstar Games Launcher. The installed app's experimental profile remains offline and disposable. PF357 proved the original exact guest kernel cannot mount kernel OverlayFS ("unknown filesystem type 'overlay'"); this is not permission to change the kernel or relax integrity checks. PF358 is testing the official Bookworm userspace alternative separately.

## Proposed isolated profile
- Leave existing offline direct launch and signed APK untouched.
- Separate app-private bounded profile volume for the official Windows Steam client, genuine Rockstar Launcher, and their user-managed state. Original trusted root still boots disposable; profile volume is a separate explicit choice. Use ordinary Android private storage and the platform's applicable filesystem protections. No credential migration, token inspection, account copying, or secrets in diagnostics. User signs in directly inside verified official software.
- Create an independently guarded writable library metadata directory within the profile, with official client responsible for its manifest/database and installation detection. Do not synthesize or modify Steam license, appmanifest, registry entitlement or anti-cheat data. Map only the selected existing game folder into the appropriate library game-directory mountpoint as read-only lower. A vetted writable bounded overlay may handle legitimate client-generated changes without directly altering lower source. Do not claim updating huge files is cheap: copy-up may consume the complete size of the changed file, so storage quotas and preflight estimates are essential. Never silently duplicate the user's full GTA data.
- Wine drive mapping must be internal to the isolated prefix, restricted to the selected mountpoints. Root user, game and all unrelated appliance files remain outside the client-visible allowlist. Test UID/GID, traversal, symlink, rename, deletion, cap, source loss and concurrent mount sessions before production.
- A persistent profile needs a deliberate create/resume/delete lifecycle, exclusive locking, mount cleanup, atomic safe metadata and abrupt-exit recovery, resource/thermal/foreground guards, explicit storage quota and clear user-visible size. Existing signed app's protected engine, runtime and input checks stay in force. No shared files or account state exposed outside user-owned profile.
- Independent future network profile, disabled by default and not added to existing offline mode. No listener or incoming port-forwarding, no LAN or private host-network access, no generic host filesystem access, no TLS interception. First prove synthetic network boundaries, then verify actual official endpoint dependence and permit only authorized scope. User has to explicitly enter credentials and complete any Steam/Rockstar account link or verification. Do not promise compatibility with official client's browser or anti-cheat.
- No official client install or game launch in a test until source, provenance, software licenses and user authorization are available. No external client/installer is bundled in an APK.

## Acceptance phases
1. PF358 read-only lower plus bounded userspace overlay, synthetic unprivileged writes and source-loss fail closed; no protected inputs changed.
2. Synthetic profile image proof: a tiny non-sensitive file created by uid1000 in boot A persists in boot B; old root and selected source hashes unchanged, all unrelated paths denied, quota and cancellation block correctly. No real client, network or credentials. Check mount recovery after an intentionally aborted synthetic write; user data not at risk.
3. Separate network isolation proof using synthetic endpoints, then authorized read-only official installer provenance and actual official client startup in isolated profile.
4. User-controlled genuine Steam/Rockstar sign-in and library recognition. Only official client performs activation or updates. If official client fails, record precise failure; never bypass it. 
5. Successful graphics precondition on actual Adreno tablet and gameplay test, distinct from client startup or host llvmpipe. The graphics host matrix is not the device outcome.

Sources:
- Official account linking: https://support.rockstargames.com/articles/5WMfPm1EskH6ZSzI9rF3Jq/linking-a-steam-account-to-a-rockstar-games-account
- Steam existing library detection: https://help.steampowered.com/en/faqs/view/4578-18A7-C819-8620
- Steam writable library/update requirement: https://help.steampowered.com/en/faqs/view/21f5-8d5d-0141-7a5e
- Debian Bookworm official userspace overlay package: https://packages.debian.org/bookworm/fuse-overlayfs
