# PlayForge architecture roadmap

## Current starter
- Flutter UI shell
- Arabic / English language toggle
- Home, game library, tools, and settings screens

## Planned modules (not implemented yet)
- `game_library`: local game entries, metadata, artwork
- `runtime`: runtime capability detection and launch abstraction
- `containers`: per-game prefixes, environment variables, mounts
- `performance`: per-game profiles and safe device capability reporting
- `platform_integrations`: Steam / Rockstar / Epic launch hand-off where supported
- `downloads`: verified runtime packages and SHA-256 validation
- `diagnostics`: logs, crash reports, exportable support bundle

## Runtime safety principles
- Do not download or execute arbitrary binaries without integrity verification.
- Keep each game's files and configuration isolated.
- Explain compatibility limitations; Windows game compatibility on Android varies by title, driver, and device.
- Do not collect account passwords for third-party game stores. Prefer official sign-in flows and supported launch hand-offs.
- Never promise that every Steam, Rockstar, or Epic title will work.
