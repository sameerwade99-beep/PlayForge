#!/usr/bin/env bash
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/contents/.github/scripts/build-300.sh?ref=a30d67ec05c7712137a63771808c504367064617" --jq .content | base64 -d > "$RUNNER_TEMP/build-300.sh"
bash "$RUNNER_TEMP/build-300.sh"
dir="$RUNNER_TEMP/src301"
mkdir "$dir"
for file in research/options301/integrate301.py lib/features/home/presentation/home_screen.dart lib/features/settings/presentation/settings_screen.dart android/app/src/main/kotlin/com/playforge/playforge/EngineOptions.kt test/engine_options_test.dart; do
  gh api "repos/$GITHUB_REPOSITORY/contents/$file?ref=71adc64aba6d09ec5a036cd2482d51340eb3a26b" --jq .content | base64 -d > "$dir/$(basename "$file")"
done
python3 -B "$dir/integrate301.py"
flutter test --no-pub test/engine_options_test.dart test/virgl284_test.dart
