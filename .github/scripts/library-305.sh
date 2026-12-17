#!/usr/bin/env bash
set -euo pipefail
for path in android/app/src/main/kotlin/com/playforge/playforge/GameLibrary301.kt android/app/src/test/java/com/playforge/playforge/GamePe301Test.kt lib/features/library/presentation/game_library_screen.dart test/game_library301_test.dart research/library301/integrate.py; do
  mkdir -p "$(dirname "$path")"
  gh api "repos/$GITHUB_REPOSITORY/contents/$path?ref=$GITHUB_SHA" --jq .content | base64 -d > "$path"
  test -s "$path"
done
python3 -B research/library301/integrate.py
dart format lib/features/library/presentation/game_library_screen.dart test/game_library301_test.dart
flutter analyze --no-pub
flutter test --no-pub
git diff --check
