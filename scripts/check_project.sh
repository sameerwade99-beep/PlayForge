#!/usr/bin/env bash
set -euo pipefail
command -v flutter >/dev/null || { echo "Flutter SDK is required"; exit 2; }
flutter pub get
dart format --output=none --set-exit-if-changed lib test
flutter analyze
flutter test
