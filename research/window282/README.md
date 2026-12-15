# Windowed graphics milestone 282 (research source only)

Based on signed preview 281, commit 6c7221cbd8e4e5fb6bc33842173f308b0fb596c4. Device evidence: 64/64 matched frames, zero mismatches, 0 reader wait, 64 KiB ring peak 26,624 bytes, 2,528,707 us ACK span, exit 0. Compared with 280, reader wait disappeared but ACK span rose 7.3%. The current device report is a fixed offscreen FL9_3 workload, not a game or panel FPS measurement.

Next distinct test: a standalone conventional Win32 window, D3D11 FL9_3 swap chain, 640x480 client area, ordinary keyboard/mouse messages, two clear colors, 120 successful Present calls and at least one changed-color Present. It does not launch other executables or alter runtime policy. Optional --warp is a separate Windows control, not a hardware fallback. Run only through an existing authorized test environment. Timeout at runner/process level is still required because a graphics API can block.

Windows SDK x64 developer prompt:
    cl /nologo /W4 /O2 window282.c /link user32.lib d3d11.lib dxgi.lib dxguid.lib

Acceptance: compare Windows WARP control and supported Wine hardware-request runs separately. Verify visible window and color transition independently with captured pixels from the actual window; correlate real user input with the transition, renderer identity, exit status and complete logs. Present S_OK is not proof of scan-out, GPU acceleration or FPS. This source has not been compiled or executed here; no APK or workflow is created. Preserve all previous tests, pins, signatures, and security hold. No distribution or production integration until approved checks pass.
