# PlayForge

PlayForge is an independent Android project exploring Windows-game compatibility on Android.

## Current stage

This repository starts with the Flutter application foundation and cloud-build workflows. It is **not yet a Windows game runner**. Box64, Wine, graphics translation, game-store handoff, container management, and controller/input integration are future engineering milestones.

## Build

The project is configured for GitHub Actions:

- Push to `main` or `develop` runs formatting, analysis, tests, and a debug APK build.
- `workflow_dispatch` in **PlayForge Android Release** produces an unsigned release APK artifact.

See [Cloud Build](docs/CLOUD_BUILD.md) and [Architecture](ARCHITECTURE.md).

## Project principles

- Keep PlayForge independent from previous projects.
- Preserve one Android application identity and signing certificate across updates.
- Increase `versionCode` for every update.
- Never delete user game data or settings during an update.
- Test upgrade installation on a real Android device.
- Do not promise compatibility with every Windows game.

## License

No license has been selected yet. Do not assume the project is open source until a license is added.
