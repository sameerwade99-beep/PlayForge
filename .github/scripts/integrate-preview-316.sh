#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
p="$RUNNER_TEMP/pf316a-reviewed"
gh api "repos/$repo/actions/runs/50201782898" | jq -e '.conclusion=="success" and .head_sha=="99bd35d2ac4693b59e7b4fcb6d14aa98e586c4cc"'
gh api "repos/$repo/actions/artifacts/17184976839" | jq -e '.workflow_run.id==50201782898 and .expired==false and .name=="playforge-316a-prepared-session-evidence" and .size_in_bytes==46047 and .digest=="sha256:bea732f5d43742070745d8fd1c92552734377812ee561ddc772790b39447bcff"'
gh api "repos/$repo/actions/artifacts/17184976839/zip" > "$p.zip"
echo "bea732f5d43742070745d8fd1c92552734377812ee561ddc772790b39447bcff  $p.zip" | sha256sum -c -
unzip -q "$p.zip" -d "$p"
gh api "repos/$repo/contents/research/game-launch315a/verify.py?ref=99bd35d2ac4693b59e7b4fcb6d14aa98e586c4cc" --jq .content | base64 -d > "$RUNNER_TEMP/pf316-verify.py"
python3 "$RUNNER_TEMP/pf316-verify.py" "$p"
grep -Fx PF316A_PREPARED_DISK_SESSION_EXECUTION_HOST_OK "$p/result.txt"
for label in root nested; do
  grep -Fx PF316_PREPARED_DISK_STAGED_OK "$p/$label-writer.txt"
  for reason in profile entry config-pin sums-pin disk-pin config-content disk-tamper; do
    grep -Fx "PF316_REJECTED $reason" "$p/$label-writer.txt"
  done
done
base=android/app/src/main/kotlin/com/playforge/playforge
gh api "repos/$repo/contents/research/android-profile316/PreparedSession316.kt?ref=99bd35d2ac4693b59e7b4fcb6d14aa98e586c4cc" --jq .content | base64 -d > "$base/PreparedSession316.kt"
python3 - <<'PY'
from pathlib import Path
base=Path("android/app/src/main/kotlin/com/playforge/playforge")
def edit(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
f=base/"FixedSession315.kt"
s=f.read_text()
s=edit(s,'val data = File(dir, "game.raw")','''val preparedDir = File(dir, "prepared316")
            check(preparedDir.mkdir())
            val preparedData = File(preparedDir, "game.raw")''')
s=edit(s,'val sums = File(dir, "expected.sha256")','val sums = File(preparedDir, "expected.sha256")')
s=edit(s,'check(data.createNewFile())\n            data.outputStream().use { out ->','check(preparedData.createNewFile())\n            preparedData.outputStream().use { out ->')
s=edit(s,'''            verifyFile(data, dataPin, deadline)
            val generated = ByteArrayOutputStream()
            SessionConfig313.write(generated, session.entry, dataPin.bytes, dataPin.sha256, sums.readText(Charsets.UTF_8))
            val actual = generated.toByteArray()''','''            verifyFile(preparedData, dataPin, deadline)
            val diskProof = GameDisk307.Proof(dataPin.bytes, dataPin.sha256, session.sums.sha256)
            val configSha = SessionPreparation314.write(preparedDir, session.entry, diskProof, cpu, ram, "1280x720")
            val meta = PreparedSession316.Meta(session.entry, dataPin.bytes, dataPin.sha256,
                session.sums.sha256, configSha, cpu, ram, "1280x720")
            val staged = PreparedSession316.stage(preparedDir, File(dir, "launch316"), meta) {
                checkDeadline(deadline)
                check(dir.usableSpace >= 1073741824L)
            }
            val data = staged.disk
            val actual = staged.config.readBytes()
            phases.add("PF316_ANDROID_PREPARED_DISK_STAGED_OK " + session.label)''')
s=edit(s,'+ dataPin.bytes + scratchPin.bytes','+ 2 * dataPin.bytes + scratchPin.bytes')
s=edit(s,'            verifyFile(data, dataPin, finalDeadline)','            verifyFile(data, dataPin, finalDeadline)\n            verifyFile(preparedData, dataPin, finalDeadline)')
s=edit(s,'            ok = true','            phases.add("PF316_ANDROID_PREPARED_SESSION_WINE_OK " + session.label + " exit=" + session.expectedExit)\n            ok = true')
f.write_text(s)
f=base/"GameLibrary301.kt"
s=f.read_text()
s=edit(s,'                "verify" -> {','''                "validatePreparedSession" -> {
                    val row = find(rows(), checkNotNull(call.argument<String>("id")))
                    work(result) { validatePreparedSession(row) }
                }
                "verify" -> {''')
anchor='    private fun stageCandidates(tree: Uri): List<Candidate> {'
s=edit(s,anchor,'''    /** Validates a private prepared disk through the reviewed staging bridge, without executing it. */
    private fun validatePreparedSession(row: JSONObject): Map<String, Any> {
        val id = UUID.fromString(row.getString("id")).toString()
        check(checkGrant(Uri.parse(row.getString("grant")))) { "Folder or file permission expired" }
        val root = File(activity.cacheDir.canonicalFile, "external-game-306")
        val snapshots = root.listFiles()?.filter { it.isDirectory && it.name.startsWith("$id-") &&
            File(it, "manifest.json").isFile } ?: emptyList()
        check(snapshots.size == 1) { "Prepare game files first" }
        val snapshot = snapshots.single()
        check(snapshot.canonicalFile == snapshot.absoluteFile)
        val disks = snapshot.listFiles()?.filter { it.isDirectory && it.name.startsWith("disk307-") &&
            File(it, "manifest307.json").isFile } ?: emptyList()
        check(disks.size == 1) { "Create game disk first" }
        val source = disks.single()
        check(source.canonicalFile == source.absoluteFile)
        val manifest = File(source, "manifest307.json")
        check(manifest.canonicalFile == manifest.absoluteFile && manifest.length() in 1L..65536L)
        val m = JSONObject(manifest.readText())
        check(m.getInt("schema") == 1 && !m.getBoolean("executed") && !m.getBoolean("executionAuthorized"))
        check(m.getString("sessionStatus") == "config_ready_not_executed") { "Recreate a compatible game disk" }
        val cpu = row.optInt("cpu", 8)
        val ram = row.optInt("ram", 3072)
        val resolution = row.optString("resolution", "1280x720")
        check(m.getString("entry") == row.getString("path") && m.getInt("cpu") == cpu &&
            m.getInt("ramMiB") == ram && m.getString("resolution") == resolution) { "Game profile changed; recreate disk" }
        val meta = PreparedSession316.Meta(m.getString("entry"), m.getLong("diskBytes"), m.getString("diskSha256"),
            m.getString("checksumsSha256"), m.getString("sessionConfigSha256"), cpu, ram, resolution)
        check(meta.diskBytes <= snapshot.usableSpace - 1073741824L) { "Insufficient free space for verified launch copy" }
        val dest = File(snapshot, "verify316-${UUID.randomUUID()}")
        try {
            val staged = PreparedSession316.stage(source, dest, meta) {
                check(snapshot.usableSpace >= 1073741824L) { "Insufficient free space" }
            }
            return mapOf("status" to "prepared_session_verified_not_executed", "bytes" to staged.bytes,
                "sha256" to staged.sha256, "userGameExecuted" to false)
        } finally {
            check(!dest.exists() || dest.deleteRecursively()) { "Cannot clear validation copy" }
        }
    }

'''+anchor)
f.write_text(s)
f=Path("lib/features/library/presentation/game_library_screen.dart")
s=f.read_text()
anchor='  Future<void> _discard(Map<String, dynamic> game) async {'
s=edit(s,anchor,'''  Future<void> _validatePreparedSession(Map<String, dynamic> game) async {
    final report = await _channel.invokeMapMethod<String, dynamic>(
        'validatePreparedSession', {'id': game['id']});
    if (!mounted) return;
    if (report?['status'] != 'prepared_session_verified_not_executed') {
      throw StateError('Prepared session verification failed');
    }
    await showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(t('تم التحقق من جلسة اللعبة', 'Prepared session verified')),
        content: Text(t('تم التحقق من القرص وإعدادات الجلسة والنسخة المعزولة. لم تبدأ اللعبة.',
            'Disk, session configuration and isolated copy verified. Game not started.')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: Text(t('إغلاق', 'Close'))),
        ],
      ),
    );
  }

'''+anchor)
import re
pattern=r'(label: Text\(t\([\s\S]*?\x27Create game disk\x27\)\),\s*\),)'
# Anchor only the specific English label to avoid consuming unrelated UI.
pattern=r"(label:\s*Text\(t\(\s*'إنشاء قرص اللعبة',\s*'Create game disk'\)\),\s*\),)"
s,n=re.subn(pattern,r"""\1
                      OutlinedButton.icon(
                        onPressed: _busy ? null : () => _run(() => _validatePreparedSession(game)),
                        icon: const Icon(Icons.check_circle_outline),
                        label: Text(t('فحص جلسة اللعبة', 'Verify prepared session')),
                      ),""",s)
assert n==1
f.write_text(s)
f=Path("test/game_library301_test.dart")
s=f.read_text()
s=edit(s,"        case 'discardPrepared':","""        case 'validatePreparedSession':
          expect(call.arguments, {'id': '1'});
          return {'status': 'prepared_session_verified_not_executed', 'bytes': 1048576, 'userGameExecuted': false};
        case 'discardPrepared':""")
i=s.rfind('}')
s=s[:i]+"""
  testWidgets('verify prepared session remains non executing', (tester) async {
    records.add({'id': '1', 'name': 'game', 'path': 'bin/game.exe',
      'architecture': 'x86_64', 'folder': true, 'cpu': 8, 'ram': 3072, 'resolution': '1280x720'});
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    final target = find.text('Verify prepared session');
    await tester.ensureVisible(target);
    await tester.tap(target);
    await tester.pumpAndSettle();
    expect(calls, contains('validatePreparedSession'));
    expect(find.text('Prepared session verified'), findsOneWidget);
    expect(find.textContaining('Game not started'), findsOneWidget);
  });
"""+s[i:]
f.write_text(s)
PY
dart format lib/features/library/presentation/game_library_screen.dart test/game_library301_test.dart
flutter analyze --no-pub
flutter test --no-pub
git diff --check
