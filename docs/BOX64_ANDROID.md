# Box64 Android ARM64 build

PlayForge builds its own pinned Box64 Android ARM64 package through
`.github/workflows/box64-android.yml`.

## Build target

The workflow follows the upstream Box64 Android build profile:

- Android NDK r26b
- target triple: `aarch64-linux-android31`
- CMake: `ANDROID=1`, `ARM_DYNAREC=1`, `BAD_SIGNAL=1`
- upstream source is pinned by a full 40-character commit SHA

The default source revision is `50da984f1445908a92de56e2bee93ef6148464d2`.
Change it only after reviewing upstream changes.

## Run

Open **Actions → PlayForge Box64 Android ARM64 → Run workflow**.
Keep the default upstream commit for the first build.

On success, the workflow publishes
`playforge-box64-android-arm64.zip` as a GitHub pre-release named
`runtime-box64-android-<short-sha>`.

## Important integration boundary

A successful cross-build proves only that the Android-targeted Box64 executable
was produced and packaged. It does **not** prove that it can be executed from
PlayForge's private app sandbox. Android linker namespaces, executable-memory
policy, system-library access, filesystem layout, and the required Linux
userspace still need device-side validation.

This package is not yet bundled into the APK and does not include Wine, a Linux
root filesystem, DXVK/Vulkan translation, or game dependencies. Do not expose
an "Install/Run Box64" action in the app until those checks pass on device.
