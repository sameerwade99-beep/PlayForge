# PlayForge

PlayForge is an independent Android project exploring Windows-game compatibility on Android.

## Current stage

This repository contains the Flutter application foundation and cloud-build workflows. It is **not yet a Windows game runner**. Box64, Wine, graphics translation, game-store integration, container management, and controller/input integration remain future engineering milestones.

## Build and preview

- Push to `main` or `develop` runs formatting checks, analysis, tests, and Android debug APK build validation.
- Run **PlayForge Android Preview** manually from GitHub Actions to build an installable debug-preview APK and publish it as a GitHub pre-release asset.
- Preview APKs are for testing only. They are debug-signed and must not be treated as production releases or used to validate seamless upgrades.
- GitHub Release assets are used for preview delivery instead of Actions Artifacts, avoiding the Actions artifact-storage quota.

See [Cloud Build](docs/CLOUD_BUILD.md) and [Architecture](ARCHITECTURE.md).

## Project principles

- Keep PlayForge independent from previous projects.
- Finalize one Android application ID and retain it across releases.
- Protect one production signing key and use it for every production update.
- Increase `versionCode` for every production update.
- Never delete user game data or settings during an update.
- Test upgrade installation on a real Android device.
- Do not promise compatibility with every Windows game.

## License

No license has been selected yet. Do not assume the project is open source until a license is added.
