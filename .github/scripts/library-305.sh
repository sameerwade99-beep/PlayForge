#!/usr/bin/env bash
set -euo pipefail
for path in android/app/src/main/kotlin/com/playforge/playforge/GameLibrary301.kt android/app/src/test/java/com/playforge/playforge/GamePe301Test.kt lib/features/library/presentation/game_library_screen.dart test/game_library301_test.dart research/library301/integrate.py; do
  mkdir -p "$(dirname "$path")"
  gh api "repos/$GITHUB_REPOSITORY/contents/$path?ref=$GITHUB_SHA" --jq .content | base64 -d > "$path"
  test -s "$path"
done
python3 -B research/library301/integrate.py
# The pinned integration scripts generate these files before the library step.
# Correct the analyzer's actual findings; never suppress analyzer diagnostics.
python3 - <<'PY'
from pathlib import Path
p = Path('test/virgl284_test.dart')
text = p.read_text()
old = "package:flutter/material.dart"
new = "package:material_ui/material_ui.dart"
assert text.count(old) <= 1
if old in text:
    p.write_text(text.replace(old, new))
else:
    assert new in text
PY
dart fix --apply --code=curly_braces_in_flow_control_structures
dart format lib/features/library/presentation/game_library_screen.dart test/game_library301_test.dart lib/features/runtime/presentation/runtime_tools_screen.dart test/engine_options_test.dart test/virgl284_test.dart
flutter analyze --no-pub
flutter test --no-pub
git diff --check
