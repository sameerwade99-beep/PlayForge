# PF339 OnePlus Pad 3 user-reported regression baseline (2026-12-22)

This record preserves the user's pasted session report and screenshot summary, not a CI/device-attested fixture.

- Sushiamo Windows/Godot experimental library session: exit 0; private workspace and disk identity gates reported OK.
- New reconstructed serialized root, Nehalem,-vmx, multi-thread TCG, 4 llvmpipe workers.
- 157 verified guest-root captures, 127 XTest tap acknowledgements, 290 of 4096 live commands used, 3806 remaining.
- Two post-test root snapshots; the supplied screenshot visibly shows two different guest surfaces, including a language/menu-like screen.
- Godot GL compatibility, llvmpipe 640x360, audio Dummy. No game FPS, hardware graphics acceleration, actual audio, game-side control response, persistent saves or GTA V compatibility established.
- Wine Windows.Gaming.Input COM semi-stub/ensure_mta warnings and Godot object leaks at exit are observed, not proof of a session crash.

For PF340: preserve all PF339 native and guest bytes and exact signing gate; add a sequential, bounded, user-invoked UI regression suite and per-case reports. Keep the original specialized diagnostics for cases requiring interactive confirmation or separate fixtures. Report blocked/not tested explicitly instead of treating host tests or guest root samples as successful gameplay.
