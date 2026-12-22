# PF342 isolated FL9.3 guest

Build-only diagnostic for the disposable PF255 guest with PF256 VirGL.
No APK, game, root disk, Android execution, security policy change or acceleration claim.
Inputs are pinned to PF341 run 51174684301 (restricted-profile PE and
Windows FXC outputs) and PF255C run 49119101516. The original software
baseline is preserved. A separate FL9.3 pass must never satisfy PF255 FL10.1.
The program reports Wine shader creation separately from its actual FXC draw.
The guest checks the clear and triangle, then emits a bounded base64 image.
Run verify.py with the serial transcript and reference.rgba to check guest proof.
The host must separately validate engine, assets, foreground, memory and thermal gates,
Adreno EGL, DRM, GLX, policy, unchanged original disk and clean process exit.
Only use the reviewed disposable disk with explicit user action. No guest boot in CI.
