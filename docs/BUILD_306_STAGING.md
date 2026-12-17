# Preview 306 – external game staging

Parent: caff00a3a69fa7938bfd714c9541efb467a1f1e9 (successful preview 305).
The existing app ID, signing certificate, settings and library storage schema are unchanged.

## Scope
- Explicit Prepare game files action reads the retained Android SAF grant, enumerates regular document files, copies bytes into an app-private cache snapshot, hashes every staged file and validates the copied EXE header. No source write or host-folder share.
- Preserves relative file paths; rejects traversal, Windows-invalid names, case collisions, duplicate IDs and cyclic folders. Limits: 10,000 entries, 16 levels, 128 GiB streamed and at least 1 GiB free before each chunk. Failed snapshots are removed. Empty directories are not copied. Old snapshots can be cleared using the library action. Cache is disposable; Android may evict it.
- Records selected vCPU/RAM/resolution and requested QEMU resource arguments; this is a launch preparation manifest, not applied settings.
- No Wine process or arbitrary guest execution is initiated. Neither user-game control delivery nor Wine game compatibility is validated. The existing pinned fixture and security gates remain unchanged.

## Gates
Existing Flutter analysis, widget and native suites, frame transfer fixture and signed APK verification must pass. Added native staging copy/hash/limit/path/profile tests and widget channel preparation/clear tests. The APK is a preview artifact only. Device tests must separately establish real isolated guest transfer, Wine launch, applied profile, input acknowledgements and frame delivery before claiming game execution. PF335A SHELL32_MAP_RESTORE remains unresolved by this change.
