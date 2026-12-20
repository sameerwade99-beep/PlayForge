#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
e="$RUNNER_TEMP/pf325a-reviewed"
old="$RUNNER_TEMP/pf324a-reviewed"
gh api "repos/$repo/actions/runs/50656092993" | jq -e '.conclusion=="success" and .head_sha=="9438e85c5e6ed0b4e5622b2e1889b30e014a6d35"'
gh api "repos/$repo/actions/runs/50665218749" | jq -e '.conclusion=="success" and .head_sha=="a52772b2d5f3ed86a60e9fd77b1ba62d79493b96"'
gh api "repos/$repo/actions/artifacts/17382433352" | jq -e '.workflow_run.id==50665218749 and .expired==false and .name=="playforge-325a-x11-frame-export-evidence" and .size_in_bytes==43993236 and .digest=="sha256:6dfb9dfa8240cebb106b3071db97289a43003e8d47b35ce68087ea7fb8715017"'
gh api "repos/$repo/actions/artifacts/17382433352/zip" > "$e.zip"
echo "6dfb9dfa8240cebb106b3071db97289a43003e8d47b35ce68087ea7fb8715017  $e.zip" | sha256sum -c -
test "$(stat -c %s "$e.zip")" = 43993236
unzip -q "$e.zip" -d "$e"
rm "$e.zip"
echo "fa55da3e763f3bb5249f8d2229335002f5c181b8085cf8e1636a4c557115336d  $e/trusted.cpio.gz" | sha256sum -c -
echo "32dbeb37f37cf5f776be8352b3527f34cfe7180f2f2da7c670d2b994134f3a62  $e/trusted-supplement/pf324-x11-probe" | sha256sum -c -
for item in adapt.py verify.py verify-bundle.py x11-probe.c probe.gd proof.sh; do
    gh api "repos/$repo/contents/research/game-launch325a/$item?ref=a52772b2d5f3ed86a60e9fd77b1ba62d79493b96" --jq .content | base64 -d > "$RUNNER_TEMP/pf325-$item"
    test -s "$RUNNER_TEMP/pf325-$item"
done
python3 "$RUNNER_TEMP/pf325-verify-bundle.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify315.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify318.py" "$e"
cmp "$old/trusted-scripts/init-original" "$e/trusted-scripts/init-original"
for name in pf320-supplement.tar.gz pf320-egl-probe; do cmp "$old/trusted-supplement/$name" "$e/trusted-supplement/$name"; done
cmp "$old/packages.tsv" "$e/packages.tsv"
cmp "$old/plan.tsv" "$e/plan.tsv"
diff -r "$old/package-copyright" "$e/package-copyright"
cp "$old/trusted-scripts/init" "$RUNNER_TEMP/pf325-reproduced-init"
cp "$old/trusted-scripts/init-guest" "$RUNNER_TEMP/pf325-reproduced-init-guest"
python3 "$RUNNER_TEMP/pf325-adapt.py" "$RUNNER_TEMP/pf325-reproduced-init" "$RUNNER_TEMP/pf325-reproduced-init-guest"
cmp "$RUNNER_TEMP/pf325-reproduced-init" "$e/trusted-scripts/init"
cmp "$RUNNER_TEMP/pf325-reproduced-init-guest" "$e/trusted-scripts/init-guest"
sh -n "$e/trusted-scripts/init"
sh -n "$e/trusted-scripts/init-guest"
grep -Fx 'Nehalem,-vmx' "$e/cpu-model.txt"
for label in root nested; do
    python3 "$RUNNER_TEMP/pf320-verify319.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf320-verify.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf321-verify.py" "$e/$label.log"
done
validation="$RUNNER_TEMP/pf325-validation"
mkdir -p "$validation/research/game-launch322a" "$validation/research/game-launch323a" "$validation/research/game-launch324a"
cp "$RUNNER_TEMP/pf322-verify.py" "$validation/research/game-launch322a/verify.py"
cp "$RUNNER_TEMP/pf323-verify.py" "$validation/research/game-launch323a/verify.py"
cp "$RUNNER_TEMP/pf324-verify.py" "$validation/research/game-launch324a/verify.py"
(cd "$validation"; python3 "$RUNNER_TEMP/pf325-verify.py" "$e")
grep -Fx PF325A_X11_RGB565_GREEN_TO_RED_READBACK_OK "$e/result.txt"
grep -Fx PF325A_EXTENDED_DIAGNOSTIC_POLICY_AND_BOUNDED_WINE_TRACE_OK "$e/result.txt"
grep -Fx PF324A_INDEPENDENT_X11_ROOT_GREEN_TO_RED_OK "$e/result.txt"
grep -Fx PF324A_COMM_MATCHED_CPU_COUNTER_OK "$e/result.txt"
for item in LibraryFrame325.kt LibraryFrame325Test.kt; do
    gh api "repos/$repo/contents/research/android-profile325/$item?ref=$GITHUB_SHA" --jq .content | base64 -d > "$RUNNER_TEMP/$item"
    test -s "$RUNNER_TEMP/$item"
done
cp "$RUNNER_TEMP/LibraryFrame325.kt" android/app/src/main/kotlin/com/playforge/playforge/
cp "$RUNNER_TEMP/LibraryFrame325Test.kt" android/app/src/test/java/com/playforge/playforge/
mkdir -p android/app/src/test/resources
cp "$e/godot.log" android/app/src/test/resources/pf325-godot.log
python3 - "$e" "$old" <<'PY'
from pathlib import Path
import hashlib,sys
e,old=map(Path,sys.argv[1:])
base=Path("android/app/src/main")
prior=(base/"assets/library324/trusted.bin").read_bytes()
assert len(prior)==23075725 and hashlib.sha256(prior).hexdigest()=="e0dd753e73cb106d81c15f77c029f50c55e7317c6b7e463d792557baa4bd8e56"
suffix=(old/"trusted.cpio.gz").read_bytes()
assert suffix and prior.endswith(suffix)
prefix=prior[:-len(suffix)]
assert hashlib.sha256(prefix).hexdigest()=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
reviewed=(e/"trusted.cpio.gz").read_bytes()
assert hashlib.sha256(reviewed).hexdigest()=="fa55da3e763f3bb5249f8d2229335002f5c181b8085cf8e1636a4c557115336d"
payload=prefix+reviewed
pin=hashlib.sha256(payload).hexdigest()
assets=base/"assets/library325"
assets.mkdir(exist_ok=False)
(assets/"trusted.bin").write_bytes(payload)
f=base/"kotlin/com/playforge/playforge/FixedSession315.kt"
s=f.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
prior_pin=f'private val trustedPin = if (imported == null) session.trusted else FixedProfile309.Pin({len(prior)}L, "{hashlib.sha256(prior).hexdigest()}")'
new_pin=f'private val trustedPin = if (imported == null) session.trusted else FixedProfile309.Pin({len(payload)}L, "{pin}")'
edit(prior_pin,new_pin)
edit('else "library324/trusted.bin"','else "library325/trusted.bin"')
edit('val bootDeadline = SystemClock.elapsedRealtime() + 1800000L','val bootDeadline = SystemClock.elapsedRealtime() + (if (imported == null) 1800000L else 3600000L)')
edit('output.size() + n <= MAX_OUTPUT','output.size() + n <= (if (imported == null) MAX_OUTPUT else 4 * MAX_OUTPUT)')
edit(r'fun evidence(raw: String): String = lines(raw).filterNot { it.startsWith(PREFIX) }.joinToString("\n")',
     r'fun evidence(raw: String): String = lines(raw).filterNot { it.startsWith(PREFIX) || it.startsWith("PF325_APP_TRACE: ") || it.startsWith("PF325_GUEST_FRAME_") }.joinToString("\n")')
edit('val log = if (imported == null) rawLog.takeLast(12000)', '''val readback = if (imported != null && ok) LibraryFrame325.parse(rawLog) else null
        val snapshots = readback?.frames?.mapNotNull { frame ->
            runCatching {
                val bitmap = android.graphics.Bitmap.createBitmap(frame.argb(),128,72,android.graphics.Bitmap.Config.ARGB_8888)
                try {
                    val png = ByteArrayOutputStream()
                    check(bitmap.compress(android.graphics.Bitmap.CompressFormat.PNG,100,png))
                    val bytes = png.toByteArray()
                    check(bytes.size in 1..100000)
                    mapOf("sequence" to frame.sequence,"png" to bytes)
                } finally { bitmap.recycle() }
            }.getOrNull()
        } ?: emptyList()
        val log = if (imported == null) rawLog.takeLast(12000)''')
edit(r'else LibraryX11324.report(rawLog) + "\n\n" + LibraryObservation323.report(rawLog)',
     r'else LibraryFrame325.report(rawLog,readback) + "\n\n" + LibraryX11324.report(rawLog) + "\n\n" + LibraryObservation323.report(rawLog)')
edit('"exitCode" to (guestExit ?: -1), "controlsVerified" to false, "graphicsVerified" to false)',
     '"exitCode" to (guestExit ?: -1), "controlsVerified" to false, "graphicsVerified" to false, "rootSnapshots" to snapshots)')
f.write_text(s)
f=base/"kotlin/com/playforge/playforge/GameLibrary301.kt"
s=f.read_text()
edit('No display, input, network or persistent saves. Wine runs in a disposable VM for at most 30 minutes. Leaving the app stops the session.',
     'No live display, input, network or persistent saves. Godot diagnostics may run for 40 minutes after launch (VM boot limit 60 minutes), plus preparation and verification. Optional small root snapshots appear after completion. Leaving the app stops the session.')
f.write_text(s)
f=Path("lib/features/library/presentation/game_library_screen.dart")
s=f.read_text()
s="import 'dart:typed_data' as pf325_data;\n"+s
a=s.index("  Future<void> _launchPreparedGame317(")
b=s.index("  Future<void> _discard(",a)
s=s[:a]+r'''  Future<void> _launchPreparedGame317(Map<String, dynamic> game) async {
    final report = await _channel.invokeMapMethod<String, dynamic>(
        'launchPreparedGame317', {'id': game['id']});
    if (!mounted || report?['status'] == 'cancelled') return;
    if (report == null || !['library_session_complete', 'library_session_incomplete'].contains(report['status'])) {
      throw StateError('Invalid library session report');
    }
    final complete = report['status'] == 'library_session_complete';
    final details = [report['phases'], report['reason'], report['log']].join('\n');
    final snapshots = <Map<dynamic, dynamic>>[];
    final raw = report['rootSnapshots'];
    if (raw is List && raw.length <= 4) {
      for (final item in raw) {
        if (item is Map && item['sequence'] is int && item['png'] is pf325_data.Uint8List) {
          final bytes = item['png'] as pf325_data.Uint8List;
          if (bytes.isNotEmpty && bytes.length <= 100000) snapshots.add(item);
        }
      }
    }
    await showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(complete ? t('انتهت جلسة Wine', 'Wine session completed') :
          t('جلسة Wine غير مكتملة', 'Wine session incomplete')),
        content: SizedBox(width: 560, child: SingleChildScrollView(child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (snapshots.isNotEmpty) ...[
              Text(t('لقطات شاشة الضيف بعد الاختبار (ليست بثًا مباشرًا)', 'Guest root snapshots after the test (not live playback)')),
              for (final item in snapshots) ...[
                Text('${t('عينة', 'Sample')} ${item['sequence']}'),
                Image.memory(item['png'] as pf325_data.Uint8List, width: 320, height: 180,
                  fit: BoxFit.contain, filterQuality: FilterQuality.none,
                  errorBuilder: (context, error, stack) => Text(t('تعذر عرض اللقطة', 'Snapshot could not be displayed'))),
              ],
              const SizedBox(height: 12),
            ],
            SelectableText("${t('تشغيل تجريبي دون عرض أو تحكم. رمز الخروج', 'Experimental headless session. Exit code')}: ${report['exitCode']}\n\n$details"),
          ],
        ))),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: Text(t('إغلاق', 'Close'))),
        ],
      ),
    );
  }

'''+s[b:]
f.write_text(s)
print("PF325_REVIEWED_EXTENDED_FRAME_BOOT_STAGED",len(payload),pin)
PY
dart format lib/features/library/presentation/game_library_screen.dart
flutter analyze --no-pub
flutter test --no-pub
git diff --check
