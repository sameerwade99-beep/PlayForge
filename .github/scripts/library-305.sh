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
# Keep unrelated app-shell tests deterministic with an empty native library.
# The dedicated library test still verifies all picker, add, reload and verify calls.
python3 - <<'PYTEST'
from pathlib import Path
for name in ('test/widget_test.dart', 'test/app_settings_store_test.dart'):
    p = Path(name)
    text = p.read_text()
    if "import 'package:flutter/services.dart';" not in text:
        text = "import 'package:flutter/services.dart';\n" + text
    anchor = 'void main() {'
    assert text.count(anchor) == 1, name
    text = text.replace(anchor, anchor + """
  TestWidgetsFlutterBinding.ensureInitialized();
  const libraryChannel = MethodChannel('com.playforge/library301');
  setUp(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(libraryChannel, (call) async {
      if (call.method == 'list') {
        return <Map<String, dynamic>>[];
      }
      throw PlatformException(code: 'UNEXPECTED_LIBRARY_CALL', message: call.method);
    });
  });
  tearDown(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(libraryChannel, null);
  });
""")
    p.write_text(text)
p = Path('test/runtime_tools_screen_test.dart')
text = p.read_text()
anchor = "    final mainScroll ="
assert text.count(anchor) == 1
start = text.index(anchor)
end = text.index(';', start) + 1
text = text[:end] + """
    Future<void> reveal(Finder target) async {
      if (target.evaluate().isEmpty) {
        final position = tester.state<ScrollableState>(mainScroll).position;
        position.jumpTo(position.minScrollExtent);
        await tester.pump();
        await tester.scrollUntilVisible(
          target, 160, scrollable: mainScroll, maxScrolls: 300,
        );
      }
      expect(target, findsOneWidget);
      await tester.ensureVisible(target);
      await tester.pumpAndSettle();
      expect(target.hitTestable(), findsOneWidget);
    }
""" + text[end:]
import re
for name in ('target', 'advanced', 'box64'):
    pattern = r'await\s+tester\.scrollUntilVisible\(\s*' + name + r'\.hitTestable\(\),\s*150,\s*scrollable:\s*mainScroll,?\s*\);'
    text, count = re.subn(pattern, f'await reveal({name});', text)
    assert count == 1, (name, count)
p.write_text(text)
PYTEST
# Formatting may expand single-line if bodies, revealing further brace lints.
# Repeat the scoped real fix after formatting; keep the final strict analysis.
for pass in 1 2 3; do
  echo "Dart formatting and scoped brace correction pass $pass"
  dart format lib/features/library/presentation/game_library_screen.dart test/game_library301_test.dart lib/features/runtime/presentation/runtime_tools_screen.dart test/engine_options_test.dart test/virgl284_test.dart test/widget_test.dart test/app_settings_store_test.dart test/runtime_tools_screen_test.dart
  dart fix --apply --code=curly_braces_in_flow_control_structures
done
flutter analyze --no-pub
flutter test --no-pub
git diff --check
