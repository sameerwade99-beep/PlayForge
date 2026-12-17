#!/usr/bin/env bash
set -euo pipefail
# Fail closed unless the exact offline Wine 11 secondary-disk proof succeeded.
repo="$GITHUB_REPOSITORY"
run=50069251972
artifact=17123453182
digest=101c0afebd0472f7bfd81ed44444242e942382f4c861f8f22fc3c6af436d8c81
gh api "repos/$repo/actions/runs/$run" | jq -e '.conclusion=="success" and .head_sha=="dda91e4f4575b0b93360a5f894449382b2143aab"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e --arg digest "sha256:$digest" '.workflow_run.id==50069251972 and .expired==false and .name=="playforge-307b-wine-external-disk-evidence" and .digest==$digest and .size_in_bytes==49991'
proof="$RUNNER_TEMP/pf307b-reviewed"
mkdir -p "$proof"
curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 120 --max-filesize 49991 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/pf307b-proof.zip"
echo "$digest  $RUNNER_TEMP/pf307b-proof.zip" | sha256sum -c -
unzip -q "$RUNNER_TEMP/pf307b-proof.zip" -d "$proof"
gh api "repos/$repo/contents/research/wine-transfer307b/verify.py?ref=dda91e4f4575b0b93360a5f894449382b2143aab" --jq .content | base64 -d > "$proof/verify.py"
python3 "$proof/verify.py" "$proof"
grep -E '^QEMU emulator version 11\.1\.4([[:space:]]|$)' "$proof/qemu-version.txt"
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
