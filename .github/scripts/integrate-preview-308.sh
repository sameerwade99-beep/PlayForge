#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
run=50076107992
artifact=17127343982
digest=e0e83abbd5daa9b6ee7a848c2ffd8db108bf8d2667033aae125c02d1fecd0967
gh api "repos/$repo/actions/runs/$run" | jq -e '.conclusion=="success" and .head_sha=="685d07e85902aa4c8cfc274e667e3ef95c0d7bb4"'
gh api "repos/$repo/actions/artifacts/$artifact" | jq -e --arg digest "sha256:$digest" '.workflow_run.id==50076107992 and .expired==false and .name=="playforge-308a-fixed-transport-payload" and .digest==$digest and .size_in_bytes==1349237'
p="$RUNNER_TEMP/pf308a-reviewed"
mkdir -p "$p"
curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 120 --max-filesize 1349237 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$artifact/zip" -o "$RUNNER_TEMP/pf308a.zip"
echo "$digest  $RUNNER_TEMP/pf308a.zip" | sha256sum -c -
unzip -q "$RUNNER_TEMP/pf308a.zip" -d "$p"
(cd "$p"; sha256sum --strict -c SHA256SUMS)
gh api "repos/$repo/contents/research/wine-transfer307b/verify.py?ref=685d07e85902aa4c8cfc274e667e3ef95c0d7bb4" --jq .content | base64 -d > "$RUNNER_TEMP/pf308-verify.py"
python3 "$RUNNER_TEMP/pf308-verify.py" "$p"
grep -q AArch64 "$p/qemu-host-elf.txt"
grep -E '^QEMU emulator version 11\.1\.4([[:space:]]|$)' "$p/qemu-version.txt"
python3 - "$p" <<'PY'
import hashlib,json,pathlib,sys
p=pathlib.Path(sys.argv[1])
m=json.loads((p/'manifest.json').read_text())
assert set(m['entries'])=={'boot.cpio.gz','game.raw','tampered.raw','expected.sha256'}
for n,pin in m['entries'].items():
    f=p/n
    assert f.is_file() and f.stat().st_size==pin['bytes']
    assert hashlib.sha256(f.read_bytes()).hexdigest()==pin['sha256']
assert m['entries']['game.raw']['sha256']!=m['entries']['tampered.raw']['sha256']
PY
src="$RUNNER_TEMP/pf308b-source"
mkdir -p "$src"
for n in FixedTransfer308.kt FixedTransferEvidence308Test.kt integrate.py; do
  gh api "repos/$repo/contents/research/android-transfer308b/$n?ref=$GITHUB_SHA" --jq .content | base64 -d > "$src/$n"
  test -s "$src/$n"
done
cp "$src/FixedTransfer308.kt" android/app/src/main/kotlin/com/playforge/playforge/
cp "$src/FixedTransferEvidence308Test.kt" android/app/src/test/java/com/playforge/playforge/
python3 "$src/integrate.py" "$p/manifest.json"
dest=android/app/src/main/assets/diagnostic/fixed308
mkdir -p "$dest"
install -m 644 "$p/boot.cpio.gz" "$dest/boot.bin"
install -m 644 "$p/game.raw" "$dest/game.bin"
python3 - <<'PY'
from pathlib import Path
p=Path('lib/features/library/presentation/game_library_screen.dart')
s=p.read_text()
anchor='  Future<void> _discard('
assert s.count(anchor)==1
s=s.replace(anchor,'''  Future<void> _testFixedTransfer() async {
    final report = await _channel.invokeMapMethod<String, dynamic>('testFixedTransfer308');
    if (!mounted) return;
    if (report == null ||
        report['userGameExecuted'] != false ||
        report['controlsVerified'] != false ||
        !['fixed_wine_disk_ok', 'fixed_wine_disk_failed'].contains(report['status'])) {
      throw StateError('Invalid fixed Wine test result');
    }
    final ok = report['status'] == 'fixed_wine_disk_ok';
    final scope = t('اختبار مستقل بملف ثابت. لم تشغل لعبتك ولم يختبر التحكم.', 'Independent fixed fixture. Your game was not run and controls were not tested.');
    final details = [report['phases'], report['reason'], report['log']].join('\\n');
    await showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(ok ? t('نجح اختبار ربط قرص Wine', 'Fixed Wine disk test passed') :
            t('فشل اختبار ربط قرص Wine', 'Fixed Wine disk test failed')),
        content: SizedBox(
          width: 560,
          child: SingleChildScrollView(
            child: SelectableText(
              '$scope\\n\\n$details',
            ),
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: Text(t('إغلاق', 'Close'))),
        ],
      ),
    );
  }

'''+anchor)
anchor='        ],\\n      );\\n}'
# Dart file may already be formatted; match its final list closure structurally.
i=s.rfind('        ],')
assert i>s.index('for (final game in _games)')
s=s[:i]+'''          Card(
            child: ListTile(
              title: Text(t('اختبار ربط قرص Wine 11', 'Test Wine 11 disk connection')),
              subtitle: Text(t('اختبار ملف ثابت فقط، لا يشغل ألعاب المكتبة.', 'Fixed fixture only; does not run library games.')),
              onTap: _busy ? null : () => _run(_testFixedTransfer),
            ),
          ),
'''+s[i:]
p.write_text(s)
p=Path('test/game_library301_test.dart')
s=p.read_text()
anchor="        case 'verify':"
assert s.count(anchor)==1
s=s.replace(anchor,"""        case 'testFixedTransfer308':
          expect(call.arguments, isNull);
          return {'status': 'fixed_wine_disk_ok', 'userGameExecuted': false,
            'controlsVerified': false, 'phases': 'PF308_ANDROID_FIXED_WINE_DISK_OK',
            'reason': '', 'log': 'fixed test'};
"""+anchor)
i=s.rfind('}')
s=s[:i]+"""
  testWidgets('fixed disk test calls native without game and reports scope', (tester) async {
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Test Wine 11 disk connection'));
    await tester.pumpAndSettle();
    expect(calls, contains('testFixedTransfer308'));
    expect(find.text('Fixed Wine disk test passed'), findsOneWidget);
    expect(find.textContaining('Your game was not run'), findsOneWidget);
  });
"""+s[i:]
p.write_text(s)
PY
dart format lib/features/library/presentation/game_library_screen.dart test/game_library301_test.dart
flutter analyze --no-pub
flutter test --no-pub
git diff --check
