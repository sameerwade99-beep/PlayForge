#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
runtime=sameerwade99-beep/PlayForge-Runtimes
gh api "repos/$repo/actions/runs/50137048480" | jq -e '.head_sha=="8ab88d593ec255c373e1f5824982cfe666ebbe8f" and .status=="completed"'
gh api "repos/$repo/actions/jobs/154599282536" | jq -e '.run_id==50137048480 and .name=="large-data-proof" and .conclusion=="success"'
gh api "repos/$repo/actions/runs/50137820689" | jq -e '.head_sha=="24b39ca435c242512f178b9e37c72b836cfcdbc4" and .conclusion=="success"'
gh api "repos/$runtime/actions/runs/50131059898" | jq -e '.head_sha=="f254b6d99dac102673aecb60667cbaa08db6e0f3" and .conclusion=="success"'
fetch() {
 local repository="$1" run="$2" id="$3" name="$4" digest="$5" size="$6" dest="$7"
 gh api "repos/$repository/actions/artifacts/$id" | jq -e --arg digest "sha256:$digest" --arg name "$name" --argjson run "$run" --argjson size "$size" '.workflow_run.id==$run and .expired==false and .name==$name and .digest==$digest and .size_in_bytes==$size'
 mkdir -p "$dest"
 curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 --max-time 300 --max-filesize "$size" -H "Authorization: Bearer $GH_TOKEN" "https://api.github.com/repos/$repository/actions/artifacts/$id/zip" -o "$dest.zip"
 echo "$digest  $dest.zip" | sha256sum -c -
 unzip -q "$dest.zip" -d "$dest"
}
p="$RUNNER_TEMP/pf312-payload"; n="$RUNNER_TEMP/pf312-native"; e="$RUNNER_TEMP/pf312-evidence"; review="$RUNNER_TEMP/pf312-review"
fetch "$repo" 50137048480 17157330263 playforge-312c-fixed-large-data-payload 91256e06434b19f8bfef90ef978d94253d119c00fe12b5b7c07175e2cb1c20db 1279831 "$p"
fetch "$repo" 50137048480 17156293102 playforge-312c-large-data-evidence aab4e5370369cfacd683ccf83a492e4ce5a82b59327d69368785778dcc4a3842 26938 "$e"
fetch "$repo" 50137820689 17155727700 playforge-312c-engine-review-r2 29a2485be61febc837f8905b765330077b795fc1363a20f49362d4c657d1eca5 2503 "$review"
fetch "$runtime" 50131059898 17150759807 qemu-11-1-4-android-data-312-candidate f6315be0c91f5ac4c5cb0ce9471f20432096e56ebdd53e365dfcf3e2528287e6 174899076 "$n"
(cd "$p"; sha256sum --strict -c SHA256SUMS)
(cd "$n"; sha256sum --strict -c SHA256SUMS)
grep -Fx PF312C_ENGINE_SOURCE_SCOPE_AND_OWNER_GUARD_OK "$review/source-review.txt"
grep -Fx PF312C_ENGINE_INDEPENDENT_REVIEW_OK "$review/source-review.txt"
cmp "$review/manifest.json" "$n/manifest.json"
grep -Fx PF312A_LARGE_DATA_DIRECT_HOST_OK "$e/direct-scratch.txt"
grep -Fx PF312A_REJECTED_DATA_SCRATCH_UNCHANGED "$e/direct-scratch.txt"
grep -Fx 'PF312A_LARGE_SCRATCH_READBACK_OK profile8' "$e/direct-scratch.txt"
gh api "repos/$repo/contents/research/game-launch312a/verify.py?ref=e340cfd6b90f9f7fe15a347aab59cdf824debf74" --jq .content | base64 -d > "$RUNNER_TEMP/pf312-verify.py"
python3 "$RUNNER_TEMP/pf312-verify.py" "$e"
python3 - "$p" "$e" <<'PY'
import gzip,hashlib,json,sys,pathlib
p,e=map(pathlib.Path,sys.argv[1:])
m=json.loads((p/"manifest.json").read_text())
assert m["build_commit"]=="8ab88d593ec255c373e1f5824982cfe666ebbe8f" and str(m["build_run"])=="50137048480"
assert (m["cpu"],m["ram_mib"],m["resolution"],m["scratch_bytes"])==(8,3072,"1280x720",3221225472)
assert (m["data_bytes"],m["data_sha256"])==(2156093440,"280274edb055855a9d941ed1f52b3488ef97f8818cb1dda1f57cbe7b3015257f")
assert (e/"profile8/disk.sha256").read_text().strip()==m["data_sha256"]+"  /dev/sdb"
assert (e/"profile8/disk.bytes").read_text().strip()==str(m["data_bytes"])
for name,size,digest in (("boot.bin",1178142,"fda41024fae7a185179c28c0eae5c35cc79190eb7fdbfc38795dd5e5140add76"),("game.raw.gz",9483774,"4b4ad17e4adf8b8e72679511bd02086060b98eb2aff8ff56f95b17db3be1d77d"),("expected.sha256",366,"163153f5325c0eba98f97e3b1a4a1233f7e99e7de3925771b549bd193b07da3e")):
    assert m["entries"][name]=={"bytes":size,"sha256":digest}
    assert (p/name).stat().st_size==size and hashlib.sha256((p/name).read_bytes()).hexdigest()==digest
h=hashlib.sha256(); total=0
with gzip.open(p/"game.raw.gz","rb") as f:
    while chunk:=f.read(1048576):
        total+=len(chunk); assert total<=m["data_bytes"]; h.update(chunk)
assert total==m["data_bytes"] and h.hexdigest()==m["data_sha256"]
PY
test "$(stat -c %s "$n/qemu-fixed-sync-io-research")" = 67460024
echo "3bbfffa652bdf9ffa40cdcee8f6a4caf59d0c63036aa98cc8242517094b118bc  $n/qemu-fixed-sync-io-research" | sha256sum -c -
install -m 755 "$n/qemu-fixed-sync-io-research" android/app/src/main/jniLibs/arm64-v8a/libplayforge_qemu_data312.so
a=android/app/src/main/assets/diagnostic/fixed312
mkdir -p "$a"
install -m 644 "$p/boot.bin" "$a/boot.bin"
# AAPT may unpack or rename .gz assets; keep the exact gzip bytes in an opaque .bin asset.
install -m 644 "$p/game.raw.gz" "$a/game.bin"
echo "4b4ad17e4adf8b8e72679511bd02086060b98eb2aff8ff56f95b17db3be1d77d  $a/game.bin" | sha256sum -c -
lic=android/app/src/main/assets/licenses/qemu-data312
mkdir -p "$lic"
cp android/app/src/main/assets/licenses/qemu-fragment/{COPYING,GLib-LGPL-2.1.txt,libffi-LICENSE} "$lic/"
cp "$n/"{manifest.json,fixed-sync-io.patch,coroutine-provenance.patch,owner-trace-177.patch,io-trace-177.patch,fragment-184.patch} "$lic/"
printf '%s\n' 'Fixed large synthetic data diagnostic only; original engines retained; corresponding source and recipe retained in build artifact.' > "$lic/SOURCE.txt"
for item in FixedProfile309.kt FixedProfileEvidence309Test.kt; do
 gh api "repos/$repo/contents/research/android-profile312/$item?ref=$GITHUB_SHA" --jq .content | base64 -d > "$RUNNER_TEMP/$item"
 test -s "$RUNNER_TEMP/$item"
done
cp "$RUNNER_TEMP/FixedProfile309.kt" android/app/src/main/kotlin/com/playforge/playforge/
cp "$RUNNER_TEMP/FixedProfileEvidence309Test.kt" android/app/src/test/java/com/playforge/playforge/
python3 - <<'PY'
from pathlib import Path
import re
def edit(p,a,b):
    s=p.read_text(); assert s.count(a)==1,(p,a);p.write_text(s.replace(a,b))
base=Path("android/app/src/main/kotlin/com/playforge/playforge")
p=base/"MainActivity.kt"
s=p.read_text()
anchor='check(cpu == 4 || cpu == 8) { "Unreviewed fixed profile" }'
assert s.count(anchor)==1
s=s.replace(anchor,'check(cpu == 4 || cpu == 8 || cpu == 312) { "Unreviewed fixed profile" }')
match=re.search(r'^\s*8 -> FixedProfile309\(this, source, root, 8, 3072, (FixedProfile309.Pin\(3221225472L, "[0-9a-f]{64}"\)), .*verify, foreground, start, release\)$',s,re.M)
assert match, "No exact existing profile 8"
insert='\n                312 -> FixedProfile309(this, source, root, 8, 3072, '+match[1]+', FixedProfile309.Pin(1178142L, "fda41024fae7a185179c28c0eae5c35cc79190eb7fdbfc38795dd5e5140add76"), FixedProfile309.Pin(2156093440L, "280274edb055855a9d941ed1f52b3488ef97f8818cb1dda1f57cbe7b3015257f"), verify, foreground, start, release, largeData = true)'
s=s[:match.end()]+insert+s[match.end():];p.write_text(s)
edit(base/"GameLibrary301.kt",anchor,'check(cpu == 4 || cpu == 8 || cpu == 312) { "Unreviewed fixed profile" }')
p=Path("android/app/build.gradle.kts")
edit(p,'keepDebugSymbols.add("**/libplayforge_qemu_scratch311.so")','keepDebugSymbols.add("**/libplayforge_qemu_scratch311.so")\n            keepDebugSymbols.add("**/libplayforge_qemu_data312.so")')
p=Path("lib/features/library/presentation/game_library_screen.dart")
edit(p,"report['cpu'] != cpu","report['cpu'] != (cpu == 312 ? 8 : cpu)")
s=p.read_text(); i=s.index("for (final cpu in [4, 8])")
s=s[:i]+'''Card(child: ListTile(
              title: Text(t('اختبار بيانات Wine الكبيرة', 'Test Wine large game data')),
              subtitle: const Text('8 vCPU / 3072 MiB / 1280x720 / 2056 MiB synthetic data'),
              onTap: _busy ? null : () => _run(() => _testFixedProfile(312)),
            )),
          '''+s[i:]
s=s.replace("Direct disposable scratch test only. Your game was not run.","Fixed synthetic data and disposable storage test only. Your game was not run.")
p.write_text(s)
p=Path("test/game_library301_test.dart")
edit(p,"expect(call.arguments, anyOf(4, 8));","expect(call.arguments, anyOf(4, 8, 312));")
edit(p,"'cpu': call.arguments,","'cpu': call.arguments == 312 ? 8 : call.arguments,")
s=p.read_text();i=s.rfind('}')
s=s[:i]+"""
  testWidgets('large data diagnostic sends its fixed selector', (tester) async {
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    final target = find.text('Test Wine large game data');
    await tester.ensureVisible(target);
    await tester.tap(target);
    await tester.pumpAndSettle();
    expect(calls, contains('testFixedProfile309'));
    expect(find.text('Fixed Wine profile passed'), findsOneWidget);
  });
"""+s[i:];p.write_text(s)
PY
dart format lib/features/library/presentation/game_library_screen.dart test/game_library301_test.dart
flutter analyze --no-pub
flutter test --no-pub
git diff --check
