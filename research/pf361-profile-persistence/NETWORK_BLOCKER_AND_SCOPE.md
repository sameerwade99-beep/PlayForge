# PF361 Steam networking blocker and scoped proof plan (no network enabled)

## Verified blocker in actual protected engine
PF353 Android ARM64 engine build run51606258154, job159506998021, step "Configure Android Bionic emulator with explicit GLES and VirGL" logs:
- configure `--disable-slirp`
- Meson: `Dependency slirp skipped: feature slirp disabled`, `slirp support : NO`, `slirp : disabled`.
- Current PlayForge offline session explicitly uses `-nic none`. Thus changing only the session argument to standard QEMU user-mode NAT does not supply the missing backend. No protected engine alteration is authorized as a shortcut.

Primary QEMU docs:
- https://www.qemu.org/docs/master/system/devices/net.html
- https://www.qemu.org/docs/master/system/invocation.html
- https://www.qemu.org/docs/master/system/security.html

QEMU user networking does not need host root, and a stream UNIX socket backend can connect a separate user-mode service (QEMU docs discuss passt). Availability of that backend in the exact Android engine is **not** established by the build flag or generic QEMU documentation. Static strings alone do not prove a backend is functional. A separately approved fixed `-netdev help` query could identify compiled backend inventory without opening sockets, but current app provides no arbitrary shell; do not circumvent its gates.

## Preferred architecture to evaluate
1. Preserve existing signed offline engine/process profile and `-nic none` as default. Existing PF355 read-only source vport remains strictly separate; never reuse that connection for general network traffic.
2. Prefer a separately verified, app-private socket-connected network broker with current QEMU *if* its compiled stream backend or a similarly approved isolated transport is proven to work. A broker gives a separate enforcement boundary and lifecycle rather than giving all guest code unrestricted Android Internet sockets. QEMU UNIX stream mode and passt are documented designs, **not** yet verified Android/Bionic compatibility. Avoid privileged TAP/bridge, VPN-wide access, hostfwd, inbound listener, private LAN or host services.
3. If the existing engine cannot support a suitable backend, investigate a separately versioned network-capable runtime using an exact officially reviewed libslirp source/package, ABI provenance, static/dynamic ELF audit, changed-engine whitelist, and independent isolated tests. Never replace or rebuild the old protected engine merely because this option is contemplated. Libslirp ordinary unrestricted NAT alone is not a sufficient final official-service policy. Use restrict/isolation tests and a separately reviewed egress boundary; no broad network by toggling `restrict=off`.
4. First test entirely synthetic, in a hosted isolated network namespace/container without external routing or DNS. Verify allowed synthetic loopback-or-private endpoint **only inside the isolated test namespace**, and explicit denials of host-LAN, real loopback services, public destinations, DNS leakage, inbound connections, alternate address families, invalid protocol requests, and source-loss/timeout. Host and original source/root hashes unchanged; test no secrets, credentials or actual official services. Require bounded network bytes/connections/time and cancellation with no process left behind.
5. Only after those gates and user-authorized official client scope, design exact outbound official-service access. Steam/Rockstar use dynamic service/CDN dependencies and may require more than a simple HTTP proxy; measure legitimate client needs without logging credentials, interception or token copying. If safe endpoint controls cannot support the official client, report incompatibility instead of silently exposing unrestricted access.
6. User enters credentials in genuine Steam/Rockstar software, chooses account verification and approves any required official updates. No launcher/game distribution or auth bypass. First client-startup and library recognition proof is separate from actual login, activation, graphics and gameplay.

No native QEMU/renderer/APK build, network activation, official launcher fetch, or account access was performed for this analysis. Host synthetic storage overlay passed PF358; private profile persistence is being independently validated PF361.
