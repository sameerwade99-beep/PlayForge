#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
mkdir -p "$RUNNER_TEMP/pf328-integrated"
cp android/app/src/main/kotlin/com/playforge/playforge/{FixedSession315,GameLibrary301,LibraryLive328}.kt android/app/src/test/java/com/playforge/playforge/LibraryLive328Test.kt lib/features/library/presentation/{game_library_screen,library_live_328}.dart "$RUNNER_TEMP/pf328-integrated/"
for item in LibraryLive328.kt LibraryLive328Test.kt library_live_328.dart library_live_329_test.dart patch329.py; do
    gh api "repos/$repo/contents/research/android-profile329/$item?ref=$GITHUB_SHA" --jq .content | base64 -d > "$RUNNER_TEMP/$item"
    test -s "$RUNNER_TEMP/$item"
done
cp "$RUNNER_TEMP/LibraryLive328.kt" android/app/src/main/kotlin/com/playforge/playforge/
cp "$RUNNER_TEMP/LibraryLive328Test.kt" android/app/src/test/java/com/playforge/playforge/
cp "$RUNNER_TEMP/library_live_328.dart" lib/features/library/presentation/
cp "$RUNNER_TEMP/library_live_329_test.dart" test/
python3 "$RUNNER_TEMP/patch329.py"
dart format lib/features/library/presentation/library_live_328.dart test/library_live_329_test.dart
flutter analyze --no-pub
flutter test --no-pub
git diff --check
echo PF329_FULLSCREEN_AND_TYPED_PREVIEW_TESTS_OK
