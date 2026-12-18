#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
gh api "repos/$repo/actions/runs/50206043381" | jq -e '.conclusion=="success" and .head_sha=="9f3c372f5af69884493d067d6582de586f3ea1bc"'
gh api "repos/$repo/actions/artifacts/17187259501" | jq -e '.workflow_run.id==50206043381 and .expired==false and .name=="PlayForge-preview-316.apk" and .size_in_bytes==982955181 and .digest=="sha256:d202d91bf99a8b9097d81ecbe0665f1281d17769ac52a93c48c447b3c6f59a4e"'
python3 - <<'PY'
from pathlib import Path
import re
base=Path("android/app/src/main/kotlin/com/playforge/playforge")
def edit(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
# Retain the exact 316 transport and lifecycle; vary only the validated data/config input.
f=base/"FixedSession315.kt"
s=f.read_text()
s=edit(s,'/** Fixed synthetic PF315B fixtures only. Never consumes game-library files, URI or user args.','/** Reviewed fixed fixtures or explicitly confirmed offline prepared-library process session.')
s=edit(s,'private val release: (Process) -> Unit\n)', '''private val release: (Process) -> Unit,
    private val imported: Pair<File, PreparedSession316.Meta>? = null
)''')
s=edit(s,'private val dataPin = session.data','''private val dataPin = imported?.second?.let { FixedProfile309.Pin(it.diskBytes, it.diskSha256) } ?: session.data
    private val label = if (imported == null) session.label else "library"''')
s=edit(s,'var reason = ""','var reason = ""\n        var guestExit: Int? = null')
s=edit(s,'+ 2 * dataPin.bytes + scratchPin.bytes + session.compressed.bytes','+ (if (imported == null) 2 * dataPin.bytes + session.compressed.bytes else dataPin.bytes) + scratchPin.bytes')
a=s.index('            val preparedDir = File(dir, "prepared316")')
b=s.index('            check(boot.createNewFile())',a)
s=s[:a]+'''            val trusted = File(dir, "trusted.bin")
            val prefix = "diagnostic/fixed315/"
            stageAsset(prefix + "trusted.bin", trusted, session.trusted, deadline)
            val preparedDir: File
            val staged: PreparedSession316.Staged
            if (imported == null) {
                preparedDir = File(dir, "prepared316")
                check(preparedDir.mkdir())
                val preparedData = File(preparedDir, "game.raw")
                val sums = File(preparedDir, "expected.sha256")
                val reference = File(dir, "reference.bin")
                val compressed = File(dir, "game.raw.gz")
                stageAsset(prefix + session.label + "/expected.sha256", sums, session.sums, deadline)
                stageAsset(prefix + session.label + "/config.bin", reference, session.config, deadline)
                stageAsset(prefix + session.label + "/game.bin", compressed, session.compressed, deadline)
                check(preparedData.createNewFile())
                preparedData.outputStream().use { out ->
                    GZIPInputStream(compressed.inputStream().buffered(), 1024 * 1024).use { verify(it, dataPin, deadline, out) }
                    out.fd.sync()
                }
                verifyFile(preparedData, dataPin, deadline)
                val proof = GameDisk307.Proof(dataPin.bytes, dataPin.sha256, session.sums.sha256)
                val configSha = SessionPreparation314.write(preparedDir, session.entry, proof, cpu, ram, "1280x720")
                val meta = PreparedSession316.Meta(session.entry, dataPin.bytes, dataPin.sha256,
                    session.sums.sha256, configSha, cpu, ram, "1280x720")
                staged = PreparedSession316.stage(preparedDir, File(dir, "launch316"), meta) {
                    checkDeadline(deadline)
                    check(dir.usableSpace >= 1073741824L)
                }
                val decoded = GZIPInputStream(staged.config.inputStream()).use { it.readBytes() }
                val expectedConfig = GZIPInputStream(reference.inputStream()).use { it.readBytes() }
                check(decoded.contentEquals(expectedConfig)) { "Generated session differs from reviewed config" }
            } else {
                preparedDir = imported.first
                staged = PreparedSession316.stage(preparedDir, File(dir, "launch316"), imported.second) {
                    checkDeadline(deadline)
                    check(dir.usableSpace >= 1073741824L)
                }
                phases.add("PF317_ANDROID_LIBRARY_DISK_STAGED_OK")
            }
            val data = staged.disk
            val preparedData = File(preparedDir, "game.raw")
            val actual = staged.config.readBytes()
            phases.add("PF316_ANDROID_PREPARED_DISK_STAGED_OK " + label)
'''+s[b:]
s=edit(s,'phases.add("PF315_ANDROID_JAVA_SESSION_CONFIG_OK " + session.label)','phases.add("PF315_ANDROID_JAVA_SESSION_CONFIG_OK " + label)')
s=edit(s,'FixedSessionEvidence315.requireSuccess(output.toString("UTF-8"), session.expectedExit, dataPin.bytes)','guestExit = FixedSessionEvidence315.requireSuccess(output.toString("UTF-8"), if (imported == null) session.expectedExit else null, dataPin.bytes)')
s=edit(s,'phases.add("PF315_ANDROID_GENERIC_PROCESS_OK " + session.label + " exit=" + session.expectedExit)','phases.add("PF315_ANDROID_GENERIC_PROCESS_OK " + label + " exit=" + guestExit)')
s=edit(s,'phases.add("PF316_ANDROID_PREPARED_SESSION_WINE_OK " + session.label + " exit=" + session.expectedExit)','''phases.add("PF316_ANDROID_PREPARED_SESSION_WINE_OK " + label + " exit=" + guestExit)
            if (imported != null) phases.add("PF317_ANDROID_LIBRARY_PROCESS_COMPLETE exit=" + guestExit)''')
s=edit(s,'return mapOf("status" to if (ok) "fixed_profile_ok" else "fixed_profile_failed",','''if (imported != null) return mapOf(
            "status" to if (ok) "library_session_complete" else "library_session_incomplete",
            "phases" to phases.joinToString("\\n"), "reason" to reason, "log" to log,
            "exitCode" to (guestExit ?: -1), "controlsVerified" to false, "graphicsVerified" to false)
        return mapOf("status" to if (ok) "fixed_profile_ok" else "fixed_profile_failed",''')
s=edit(s,'fun requireSuccess(raw: String, expectedExit: Int, dataBytes: Long? = null) {','fun requireSuccess(raw: String, expectedExit: Int?, dataBytes: Long? = null): Int {')
s=edit(s,'''        require(expectedExit == 0 || expectedExit == 23)
        val status = "PF315_GUEST_PROCESS_EXIT=$expectedExit"
        check(lines.filter { it.startsWith("PF315_GUEST_PROCESS_EXIT=") } == listOf(status)) { "Unexpected Windows process exit" }''','''        check(expectedExit == null || expectedExit == 0 || expectedExit == 23)
        val status = lines.filter { it.startsWith("PF315_GUEST_PROCESS_EXIT=") }.singleOrNull()
            ?: error("Missing or duplicate Windows process exit")
        val value = Regex("PF315_GUEST_PROCESS_EXIT=(0|[1-9][0-9]{0,2})").matchEntire(status)
            ?.groupValues?.get(1)?.toInt() ?: error("Invalid Windows process exit")
        check(value in 0..255 && (expectedExit == null || value == expectedExit)) { "Unexpected Windows process exit" }''')
s=edit(s,'check(lines.indexOf("PF315_GUEST_EXEC_BEGIN") < lines.indexOf(status) && lines.indexOf(status) < lines.indexOf("PF315_GUEST_WINESERVER_DRAINED"))','check(lines.indexOf("PF315_GUEST_EXEC_BEGIN") < lines.indexOf(status) && lines.indexOf(status) < lines.indexOf("PF315_GUEST_WINESERVER_DRAINED"))\n        return value')
f.write_text(s)
# Same private engine lease as fixed profiles. Never alter the broad security hold.
f=base/"MainActivity.kt"
s=f.read_text()
s=edit(s,'GameLibrary301(this, ::testFixedTransfer308, ::testFixedProfile309)','GameLibrary301(this, ::testFixedTransfer308, ::testFixedProfile309, ::runPreparedGame317)')
a=s.index('    private fun testFixedProfile309(cpu: Int): Map<String, Any> {')
b=s.index('    private fun raw170Source(): File {',a)
body=s[a:b]
# Reuse verified inputs, foreground lock, process lease and scratch pin from the existing code.
scratch=re.search(r'8 -> FixedProfile309\(this, source, root, 8, 3072, (FixedProfile309.Pin\(3221225472L, "[0-9a-f]{64}"\)),',body)
assert scratch
begin=body.index('        check(wineCandidateBusy.compareAndSet')
# Stop before ALL fixed-profile dispatch branches, not just the newest branch.
# The shared lifecycle code must never reference the fixed-profile selector.
end=body.index('            if (cpu == 313 || cpu == 314)')
shared=body[begin:end]
assert not re.search(r'\bcpu\b', shared), "Fixed profile selector leaked into the library launch"
assert 'val release:' in shared and 'val verify:' in shared and 'val start:' in shared
addition='''    private fun runPreparedGame317(prepared: Pair<File, PreparedSession316.Meta>): Map<String, Any> {
'''+shared+'''            return FixedSession315(this, source, root, '''+scratch.group(1)+''', SessionPins315.root,
                verify, foreground, start, release, prepared).run()
        } finally {
            wineCandidateBusy.set(false)
        }
    }

'''
s=s[:b]+addition+s[b:]
f.write_text(s)
f=base/"GameLibrary301.kt"
s=f.read_text()
s=edit(s,'private val testFixedProfile309: (Int) -> Map<String, Any>) {','private val testFixedProfile309: (Int) -> Map<String, Any>, private val runPreparedGame317: (Pair<File, PreparedSession316.Meta>) -> Map<String, Any>) {')
s=edit(s,'                "validatePreparedSession" -> {','''                "launchPreparedGame317" -> {
                    val row = find(rows(), checkNotNull(call.argument<String>("id")))
                    var accepted = false
                    busy = true
                    try {
                        android.app.AlertDialog.Builder(activity)
                            .setTitle("Experimental offline Wine session")
                            .setMessage("Run the selected prepared Windows executable? Only use software you trust. No display, input, network or persistent saves. Wine runs in a disposable VM for at most 30 minutes. Leaving the app stops the session.")
                            .setNegativeButton("Cancel", null)
                            .setPositiveButton("Run") { _, _ ->
                                accepted = true
                                work(result) { runPreparedGame317(preparedSelection317(row)) }
                            }
                            .setOnDismissListener {
                                if (!accepted) {
                                    busy = false
                                    result.success(mapOf("status" to "cancelled"))
                                }
                            }.show()
                    } catch (e: Exception) {
                        busy = false
                        throw e
                    }
                }
                "validatePreparedSession" -> {''')
s=edit(s,'private fun validatePreparedSession(row: JSONObject): Map<String, Any> {','private fun preparedSelection317(row: JSONObject): Pair<File, PreparedSession316.Meta> {')
s=edit(s,'        val dest = File(snapshot, "verify316-${UUID.randomUUID()}")','''        return source to meta
    }

    private fun validatePreparedSession(row: JSONObject): Map<String, Any> {
        val (source, meta) = preparedSelection317(row)
        val snapshot = checkNotNull(source.parentFile)
        val dest = File(snapshot, "verify316-${UUID.randomUUID()}")''')
f.write_text(s)
f=Path("lib/features/library/presentation/game_library_screen.dart")
s=f.read_text()
anchor='  Future<void> _discard(Map<String, dynamic> game) async {'
s=edit(s,anchor,'''  Future<void> _launchPreparedGame317(Map<String, dynamic> game) async {
    final report = await _channel.invokeMapMethod<String, dynamic>(
        'launchPreparedGame317', {'id': game['id']});
    if (!mounted || report?['status'] == 'cancelled') return;
    if (report == null || !['library_session_complete', 'library_session_incomplete'].contains(report['status'])) {
      throw StateError('Invalid library session report');
    }
    final complete = report['status'] == 'library_session_complete';
    final details = [report['phases'], report['reason'], report['log']].join('\\n');
    await showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(complete ? t('انتهت جلسة Wine', 'Wine session completed') :
          t('جلسة Wine غير مكتملة', 'Wine session incomplete')),
        content: SizedBox(width: 560, child: SingleChildScrollView(child: SelectableText(
          "${t('تشغيل تجريبي دون عرض أو تحكم. رمز الخروج', 'Experimental headless session. Exit code')}: ${report['exitCode']}\\n\\n$details"))),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: Text(t('إغلاق', 'Close'))),
        ],
      ),
    );
  }

'''+anchor)
pattern=r"(label:\s*Text\(\s*t\(\s*'فحص جلسة اللعبة'\s*,\s*'Verify prepared session'\s*,?\s*\)\s*,?\s*\)\s*,\s*\),)"
s,n=re.subn(pattern,r"""\1
                      OutlinedButton.icon(
                        onPressed: _busy ? null : () => _run(() => _launchPreparedGame317(game)),
                        icon: const Icon(Icons.play_arrow),
                        label: Text(t('تشغيل تجريبي', 'Experimental launch')),
                      ),""",s)
assert n==1, f"Expected one prepared-session button, matched {n}"
# Keep the previous warning truthful for graphical gameplay.
s=s.replace('External game launch and controls are not validated yet.', 'External game launch and controls are not validated yet.')
f.write_text(s)
f=Path("test/game_library301_test.dart")
s=f.read_text()
s=edit(s,"        case 'discardPrepared':","""        case 'launchPreparedGame317':
          expect(call.arguments, {'id': '1'});
          return {'status': 'library_session_complete', 'exitCode': 23, 'phases': 'PF317_ANDROID_LIBRARY_PROCESS_COMPLETE exit=23', 'reason': '', 'log': ''};
        case 'discardPrepared':""")
i=s.rfind('}')
s=s[:i]+"""
  testWidgets('explicit library launch reports process exit, not gameplay', (tester) async {
    records.add({'id': '1', 'name': 'game', 'path': 'bin/game.exe',
      'architecture': 'x86_64', 'folder': true, 'cpu': 8, 'ram': 3072, 'resolution': '1280x720'});
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    final target = find.text('Experimental launch');
    await tester.ensureVisible(target);
    await tester.tap(target);
    await tester.pumpAndSettle();
    expect(calls, contains('launchPreparedGame317'));
    expect(find.text('Wine session completed'), findsOneWidget);
    expect(find.textContaining('Experimental headless session. Exit code: 23'), findsOneWidget);
  });
"""+s[i:]
f.write_text(s)
f=Path("android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt")
s=f.read_text()
i=s.rfind('}')
s=s[:i]+"""
    @Test fun acceptsGenericExitOnlyWithCompleteEvidence() {
        org.junit.Assert.assertEquals(1, FixedSessionEvidence315.requireSuccess(log(1), null, bytes))
        org.junit.Assert.assertEquals(255, FixedSessionEvidence315.requireSuccess(log(255), null, bytes))
        for (bad in listOf(log(256),log(-1),log(1)+"\\nPF315_GUEST_PROCESS_EXIT=2",
            log(1).replace("PF315_GUEST_WINESERVER_DRAINED", ""))) {
            try { FixedSessionEvidence315.requireSuccess(bad, null, bytes); fail("Invalid generic status") }
            catch (_: IllegalStateException) {}
        }
    }
"""+s[i:]
f.write_text(s)
PY
dart format lib/features/library/presentation/game_library_screen.dart test/game_library301_test.dart
flutter analyze --no-pub
flutter test --no-pub
git diff --check
