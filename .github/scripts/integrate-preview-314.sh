#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
run=50177370806
id=17175205124
digest=45a430401ea347be8c17576c18607c55da7ac66458e1fdf1871c5475c04e2454
gh api "repos/$repo/actions/runs/$run" | jq -e '.conclusion=="success" and .head_sha=="bc307fbeb23121a0bd0754f0dd6353747fd7a1c6"'
gh api "repos/$repo/actions/artifacts/$id" | jq -e --arg digest "sha256:$digest" '.workflow_run.id==50177370806 and .name=="playforge-314a-production-writer-evidence" and .expired==false and .size_in_bytes==45900 and .digest==$digest'
p="$RUNNER_TEMP/pf314a-reviewed"
mkdir -p "$p"
gh api "repos/$repo/actions/artifacts/$id/zip" > "$p.zip"
echo "$digest  $p.zip" | sha256sum -c -
unzip -q "$p.zip" -d "$p"
grep -Fx PF314A_PRODUCTION_DISK_AND_JAVA_SESSION_WINE_HOST_OK "$p/result.txt"
grep -Fx PF314A_ALTERED_STAGED_CHECKSUM_REJECTED "$p/rejected-writer.txt"
grep -E '^PF314A_PRODUCTION_WRITER_OK ' "$p/root-writer.txt" "$p/nested-writer.txt"
gh api "repos/$repo/contents/research/game-launch313a/verify.py?ref=ae2db16c10173ae548ae10394d718b25d634bfdb" --jq .content | base64 -d > "$RUNNER_TEMP/pf314-verify.py"
python3 "$RUNNER_TEMP/pf314-verify.py" "$p"
base=android/app/src/main/kotlin/com/playforge/playforge
testbase=android/app/src/test/java/com/playforge/playforge
for item in SessionPreparation314.kt SessionPreparation314Test.kt; do
  gh api "repos/$repo/contents/research/android-profile314/$item?ref=$GITHUB_SHA" --jq .content | base64 -d > "$RUNNER_TEMP/$item"
  test -s "$RUNNER_TEMP/$item"
done
cp "$RUNNER_TEMP/SessionPreparation314.kt" "$base/"
cp "$RUNNER_TEMP/SessionPreparation314Test.kt" "$testbase/"
python3 - <<'PY'
from pathlib import Path
def edit(path,a,b):
    s=path.read_text(); assert s.count(a)==1,(path,a);path.write_text(s.replace(a,b))
p=Path("android/app/src/main/kotlin/com/playforge/playforge/GameLibrary301.kt")
edit(p,'            check(proof.bytes == size)\n            File(temp, "manifest307.json")','''            check(proof.bytes == size)
            val eligibility = SessionPreparation314.eligibility(proof.bytes, cpu, ram, resolution)
            val sessionHash = if (eligibility == "eligible")
                SessionPreparation314.write(temp, entry, proof, cpu, ram, resolution) else ""
            val sessionStatus = if (sessionHash.isNotEmpty()) "config_ready_not_executed" else eligibility
            File(temp, "manifest307.json")''')
edit(p,'.put("files", files.size).put("executed", false).put("executionAuthorized", false).toString())','.put("files", files.size).put("sessionStatus", sessionStatus).put("sessionConfigSha256", sessionHash)\n                .put("executed", false).put("executionAuthorized", false).toString())')
edit(p,'"sha256" to proof.sha256, "cpu" to cpu, "ram" to ram, "resolution" to resolution)','"sha256" to proof.sha256, "cpu" to cpu, "ram" to ram, "resolution" to resolution,\n                "sessionStatus" to sessionStatus, "sessionConfigSha256" to sessionHash)')
f=Path("lib/features/library/presentation/game_library_screen.dart")
s=f.read_text()
anchor="    if (report == null || report['status'] != 'disk_not_executed')"
i=s.index(anchor); j=s.index("    await showDialog<void>(",i)
s=s[:j]+"""    final sessionStatus = report['sessionStatus'];
    final sessionMessage = switch (sessionStatus) {
      'config_ready_not_executed' => t('تم تجهيز إعدادات جلسة Wine والتحقق من القرص. لم تبدأ اللعبة.', 'Wine session config prepared and disk verified. Game not started.'),
      'unsupported_size' => t('حجم القرص خارج النطاق المختبر (أكبر من 64 MiB وحتى 2560 MiB).', 'Disk outside reviewed range (over 64 MiB through 2560 MiB).'),
      'unsupported_profile' => t('الجلسة التجريبية تتطلب 8 vCPU و3072 MiB ودقة 1280x720.', 'Reviewed session requires 8 vCPU, 3072 MiB and 1280x720.'),
      _ => t('إعدادات الجلسة غير متوفرة.', 'Session config unavailable.'),
    };
"""+s[j:]
anchor="          'SHA-256: ${report['sha256']}\\n\\n'"
assert s.count(anchor)==1
s=s.replace(anchor,anchor+"\n          '$sessionMessage\\n\\n'")
f.write_text(s)
f=Path("test/game_library301_test.dart")
s=f.read_text()
anchor="'sha256': 'test-digest'"
assert s.count(anchor)==1
s=s.replace(anchor,anchor+", 'sessionStatus': 'config_ready_not_executed', 'sessionConfigSha256': 'test-config'")
anchor="    expect(find.text('Game disk created'), findsOneWidget);"
assert s.count(anchor)==1
s=s.replace(anchor,anchor+"\n    expect(find.textContaining('Wine session config prepared'), findsOneWidget);")
f.write_text(s)
PY
dart format lib/features/library/presentation/game_library_screen.dart test/game_library301_test.dart
flutter analyze --no-pub
flutter test --no-pub
git diff --check
