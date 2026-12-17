#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
runtime=sameerwade99-beep/PlayForge-Runtimes
candidate="$RUNNER_TEMP/scratch311-candidate"
digest311=c598c69097757c67d5673e9687764b9cc175c862721a9538cc71b05b191ac9ac
gh api "repos/$runtime/actions/runs/50118954250" | jq -e '.conclusion=="success" and .head_sha=="63cec27771b35f1faec67c5c584b1e92c5290c54"'
gh api "repos/$runtime/actions/artifacts/17145654657" | jq -e --arg digest "sha256:$digest311" '.workflow_run.id==50118954250 and .expired==false and .name=="qemu-11-1-4-android-scratch-311-candidate" and .digest==$digest and .size_in_bytes==174859568'
mkdir -p "$candidate"
curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 300 --max-filesize 174859568 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$runtime/actions/artifacts/17145654657/zip" -o "$candidate.zip"
echo "$digest311  $candidate.zip" | sha256sum -c -
unzip -q "$candidate.zip" -d "$candidate"
(cd "$candidate"; sha256sum --strict -c SHA256SUMS)
test "$(stat -c %s "$candidate/qemu-fixed-sync-io-research")" = 67457312
echo "3133876470ae207640c6fa89d212ba924de44bf29f61939591068864af3521bc  $candidate/qemu-fixed-sync-io-research" | sha256sum -c -
grep -Fx PF311_SCRATCH_FRAGMENT_HOST_READBACK_OK "$candidate/fragment-host-scratch-proof.log"
python3 - "$candidate" "$RUNNER_TEMP/fragment-candidate" <<'PY'
import hashlib,json,pathlib,re,sys,tarfile
new,old=map(pathlib.Path,sys.argv[1:])
m=json.loads((new/"manifest.json").read_text())
assert m["build_commit"]=="63cec27771b35f1faec67c5c584b1e92c5290c54" and str(m["build_run"])=="50118954250"
assert (m["sha256"],m["bytes"])==("3133876470ae207640c6fa89d212ba924de44bf29f61939591068864af3521bc",67457312)
assert m["scratch_exact_sizes_bytes"]==[536870912,3221225472]
for key in ("scratch_explicit_path_required","scratch_same_inode_required","scratch_predicate_host_test","scratch_fragment_host_readback","cross_thread_restore_rejected","large_disk_same_inode_required","large_disk_explicit_path_required","bounded_rejection_backtrace"):
    assert m[key] is True,key
assert m["max_sync_request_bytes"]==m["fixed_fixture_block_max_transfer"]==1048576
for key in ("android_policy_changed","fixed_sync_io_default_enabled","scratch_android_execution_verified","guest_execution"):
    assert m[key] is False,key
names={"util/coroutine-sigaltstack.c","block/file-posix.c","block/io.c"}
def source(root):
    result={}
    with tarfile.open(root/"corresponding-source.tar.xz","r|xz") as tf:
        for member in tf:
            if member.name.startswith("qemu-11.1.4/") and member.name[12:] in names:
                name=member.name[12:]
                assert member.isfile() and name not in result
                result[name]=tf.extractfile(member).read().decode()
    assert set(result)==names,result.keys()
    return result
a,b=source(old),source(new)
assert a["util/coroutine-sigaltstack.c"]==b["util/coroutine-sigaltstack.c"]
assert a["block/io.c"]==b["block/io.c"]
def isolate(s):
    parts=[]
    for start,end in (("static bool pf_fixed_sync_io(","static void pf_fixed_sync_marker"),("static bool pf_fragment_fixture(","#endif")):
        begin=s.index(start); finish=s.index(end,begin)
        parts.append(s[begin:finish]);s=s[:begin]+"PF311_REVIEWED_SECTION\n"+s[finish:]
    return s,parts
base,base_parts=isolate(a["block/file-posix.c"])
updated,updated_parts=isolate(b["block/file-posix.c"])
assert base==updated,"Unexpected changes outside the two I/O selection predicates"
for part in updated_parts:
    assert "PLAYFORGE_SCRATCH_DISK_PATH" in part and "512LL << 20" in part and "3LL << 30" in part
    assert "st.st_ino" in part and "lstat(" in part and "S_ISREG" in part
print("PF311_INDEPENDENT_SOURCE_SCOPE_AND_OWNER_GUARD_OK")
PY
readelf -W -h -l -d "$candidate/qemu-fixed-sync-io-research" > "$candidate/independent-elf.txt"
grep -q AArch64 "$candidate/independent-elf.txt"
grep -q /system/bin/linker64 "$candidate/independent-elf.txt"
! grep -E 'RPATH|RUNPATH|TEXTREL|libc\.so\.6' "$candidate/independent-elf.txt"
strings "$candidate/qemu-fixed-sync-io-research" > "$candidate/independent-strings.txt"
grep -q PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED "$candidate/independent-strings.txt"
grep -q PLAYFORGE_311_SCRATCH_SYNC_IO_ACTIVE "$candidate/independent-strings.txt"
rm "$candidate/independent-strings.txt"
install -m 755 "$candidate/qemu-fixed-sync-io-research" android/app/src/main/jniLibs/arm64-v8a/libplayforge_qemu_scratch311.so
licenses=android/app/src/main/assets/licenses/qemu-scratch311
mkdir -p "$licenses"
cp android/app/src/main/assets/licenses/qemu-fragment/{COPYING,GLib-LGPL-2.1.txt,libffi-LICENSE} "$licenses/"
cp "$candidate/"{manifest.json,fixed-sync-io.patch,coroutine-provenance.patch,owner-trace-177.patch,io-trace-177.patch,fragment-184.patch} "$licenses/"
printf '%s\n' 'Fixed disposable scratch diagnostic only; original engine retained; matching corresponding source and recipe in verified build artifact.' > "$licenses/SOURCE.txt"
python3 - <<'PY'
from pathlib import Path
p=Path("android/app/build.gradle.kts")
s=p.read_text()
anchor='keepDebugSymbols.add("**/libplayforge_qemu_fragment.so")'
assert s.count(anchor)==1
p.write_text(s.replace(anchor,anchor+'\n            keepDebugSymbols.add("**/libplayforge_qemu_scratch311.so")'))
PY
# Gate Android integration on the isolated ARM64 direct-scratch execution and readback.
gh api "repos/$repo/actions/runs/50108344857" | jq -e '.conclusion=="success" and .head_sha=="9d1e7879681662147d230ddb9b8335fd930cbbe7"'
digest310=e2e05acb8ee410cf2d7c504b49a8d155d591642a2d008389fc482f63e4106e88
gh api "repos/$repo/actions/artifacts/17142835854" | jq -e --arg digest "sha256:$digest310" '.workflow_run.id==50108344857 and .expired==false and .name=="playforge-310a-direct-scratch-evidence" and .digest==$digest and .size_in_bytes==42218'
e310="$RUNNER_TEMP/pf310a-evidence"
mkdir -p "$e310"
curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 120 --max-filesize 42218 -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/17142835854/zip" -o "$e310.zip"
echo "$digest310  $e310.zip" | sha256sum -c -
unzip -q "$e310.zip" -d "$e310"
gh api "repos/$repo/contents/research/game-launch309b/verify.py?ref=95ea64cae864fad9b78dfb38a27a8d5ca11c9920" --jq .content | base64 -d > "$RUNNER_TEMP/pf310a-verify.py"
python3 "$RUNNER_TEMP/pf310a-verify.py" "$e310"
printf '%s\n' 'PF310A_DIRECT_SCRATCH_READBACK_OK profile4' 'PF310A_DIRECT_SCRATCH_READBACK_OK profile8' PF310A_REJECTED_DATA_SCRATCH_UNCHANGED PF310A_DIRECT_SCRATCH_HOST_OK > "$RUNNER_TEMP/pf310a-expected.txt"
diff -u "$RUNNER_TEMP/pf310a-expected.txt" "$e310/direct-scratch.txt"
gh api "repos/$repo/contents/.github/scripts/integrate-preview-308-base311.sh?ref=$GITHUB_SHA" --jq .content | base64 -d > "$RUNNER_TEMP/integrate-preview-308-base311.sh"
bash "$RUNNER_TEMP/integrate-preview-308-base311.sh"
run=50097302112
gh api "repos/$repo/actions/runs/$run" | jq -e '.conclusion=="success" and .head_sha=="95ea64cae864fad9b78dfb38a27a8d5ca11c9920"'
fetch() {
  local id="$1" name="$2" digest="$3" size="$4" dir="$5"
  gh api "repos/$repo/actions/artifacts/$id" | jq -e --arg digest "sha256:$digest" --arg name "$name" --argjson size "$size" '.workflow_run.id==50097302112 and .expired==false and .name==$name and .digest==$digest and .size_in_bytes==$size'
  mkdir -p "$dir"
  curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 120 --max-filesize "$size" -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repo/actions/artifacts/$id/zip" -o "$dir.zip"
  echo "$digest  $dir.zip" | sha256sum -c -
  unzip -q "$dir.zip" -d "$dir"
}
p="$RUNNER_TEMP/pf309b-reviewed"
e="$RUNNER_TEMP/pf309b-evidence"
fetch 17137228968 playforge-309b-fixed-profile-payload 350030e000c7d01fbb59f399621d555a053f55a13cbd4ed6d4dcd1806294f6ee 2647820 "$p"
fetch 17138101359 playforge-309b-guest-storage-evidence ef7298645d354d914c1752263412a789f445d6e1b8565168cdcd123709627d39 42132 "$e"
(cd "$p"; sha256sum --strict -c SHA256SUMS)
gh api "repos/$repo/contents/research/game-launch309b/verify.py?ref=95ea64cae864fad9b78dfb38a27a8d5ca11c9920" --jq .content | base64 -d > "$RUNNER_TEMP/pf309b-verify.py"
python3 "$RUNNER_TEMP/pf309b-verify.py" "$e"
python3 - "$p" <<'PY'
import hashlib,json,pathlib,sys
p=pathlib.Path(sys.argv[1]); m=json.loads((p/"manifest.json").read_text())
assert set(m["profiles"])=={"4","8"}
for cpu,profile in m["profiles"].items():
    entries=profile["entries"]
    assert {"boot.cpio.gz","game.raw","tampered.raw"}<=set(entries)
    for n,pin in entries.items():
        f=p/("profile"+cpu)/n
        assert f.is_file() and f.stat().st_size==pin["bytes"] and hashlib.sha256(f.read_bytes()).hexdigest()==pin["sha256"]
    assert entries["game.raw"]["sha256"]!=entries["tampered.raw"]["sha256"]
PY
src="$RUNNER_TEMP/pf309-source"
mkdir -p "$src"
for n in FixedProfile309.kt FixedProfileEvidence309Test.kt integrate.py; do
  gh api "repos/$repo/contents/research/android-profile309/$n?ref=$GITHUB_SHA" --jq .content | base64 -d > "$src/$n"
  test -s "$src/$n"
done
cp "$src/FixedProfile309.kt" android/app/src/main/kotlin/com/playforge/playforge/
cp "$src/FixedProfileEvidence309Test.kt" android/app/src/test/java/com/playforge/playforge/
python3 "$src/integrate.py" "$p/manifest.json"
for cpu in 4 8; do
  dest="android/app/src/main/assets/diagnostic/fixed309/profile$cpu"
  mkdir -p "$dest"
  install -m 644 "$p/profile$cpu/boot.cpio.gz" "$dest/boot.bin"
  install -m 644 "$p/profile$cpu/game.raw" "$dest/game.bin"
done
python3 - <<'PY'
from pathlib import Path
p=Path("lib/features/library/presentation/game_library_screen.dart")
s=p.read_text()
anchor='  Future<void> _testFixedTransfer() async {'
assert s.count(anchor)==1
addition="""  Future<void> _testFixedProfile(int cpu) async {
    final report = await _channel.invokeMapMethod<String, dynamic>('testFixedProfile309', cpu);
    if (!mounted) return;
    if (report == null || report['cpu'] != cpu ||
        report['userGameExecuted'] != false || report['controlsVerified'] != false ||
        !['fixed_profile_ok', 'fixed_profile_failed'].contains(report['status'])) {
      throw StateError('Invalid fixed profile test result');
    }
    final ok = report['status'] == 'fixed_profile_ok';
    final scope = t('اختبار القرص المؤقت المباشر فقط. لم تشغل لعبتك.', 'Direct disposable scratch test only. Your game was not run.');
    final details = [report['phases'], report['reason'], report['log']].join('\\n');
    await showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(ok ? t('نجح اختبار إعدادات Wine', 'Fixed Wine profile passed') :
          t('فشل اختبار إعدادات Wine', 'Fixed Wine profile failed')),
        content: SizedBox(width: 560, child: SingleChildScrollView(
          child: SelectableText('$scope\\n\\n$details'),
        )),
        actions: [TextButton(onPressed: () => Navigator.pop(context), child: Text(t('إغلاق', 'Close')))],
      ),
    );
  }

"""
s=s.replace(anchor,addition+anchor)
i=s.rfind('        ],')
assert i>s.index('for (final game in _games)')
s=s[:i]+"""          for (final cpu in [4, 8])
            Card(child: ListTile(
              title: Text(cpu == 4 ? t('اختبار قرص Wine مباشر: 4 أنوية', 'Test Wine direct scratch: 4 cores') :
                t('اختبار قرص Wine مباشر: 8 أنوية', 'Test Wine direct scratch: 8 cores')),
              subtitle: Text(cpu == 4 ? '2048 MiB / 960x540 / 512 MiB' : '3072 MiB / 1280x720 / 3 GiB'),
              onTap: _busy ? null : () => _run(() => _testFixedProfile(cpu)),
            )),
"""+s[i:]
p.write_text(s)
p=Path("test/game_library301_test.dart")
s=p.read_text()
anchor="        case 'testFixedTransfer308':"
assert s.count(anchor)==1
s=s.replace(anchor,"""        case 'testFixedProfile309':
          expect(call.arguments, anyOf(4, 8));
          return {'status': 'fixed_profile_ok', 'cpu': call.arguments,
            'userGameExecuted': false, 'controlsVerified': false,
            'phases': 'PF311_ANDROID_FIXED_PROFILE_OK', 'reason': '', 'log': 'fixed'};
"""+anchor)
i=s.rfind('}')
s=s[:i]+"""
  testWidgets('fixed profile sends only reviewed CPU selector', (tester) async {
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    final target = find.text('Test Wine direct scratch: 4 cores');
    await tester.ensureVisible(target);
    await tester.tap(target);
    await tester.pumpAndSettle();
    expect(calls, contains('testFixedProfile309'));
    expect(find.text('Fixed Wine profile passed'), findsOneWidget);
  });
"""+s[i:]
p.write_text(s)
PY
dart format lib/features/library/presentation/game_library_screen.dart test/game_library301_test.dart
flutter analyze --no-pub
flutter test --no-pub
git diff --check
