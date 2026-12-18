#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
gh api "repos/$repo/actions/runs/50192187961" | jq -e '.conclusion=="success" and .head_sha=="1fb9b9b72f4a28e7f3169a4dacfcbd73af6da21b"'
fetch() {
 local id="$1" name="$2" digest="$3" size="$4" dest="$5"
 gh api "repos/$repo/actions/artifacts/$id" | jq -e --arg digest "sha256:$digest" --arg name "$name" --argjson size "$size" '.workflow_run.id==50192187961 and .expired==false and .name==$name and .digest==$digest and .size_in_bytes==$size'
 mkdir -p "$dest"
 gh api "repos/$repo/actions/artifacts/$id/zip" > "$dest.zip"
 echo "$digest  $dest.zip" | sha256sum -c -
 test "$(stat -c %s "$dest.zip")" = "$size"
 unzip -q "$dest.zip" -d "$dest"
}
p="$RUNNER_TEMP/pf315b-payload"; e="$RUNNER_TEMP/pf315b-evidence"
fetch 17180621908 playforge-315b-tested-android-payload e0256cc57af003ca758d312ef3834965ba5a35c0f7fb2d1b3880b6aae6234053 1343254 "$p"
fetch 17180571882 playforge-315b-android-payload-evidence 31d9a4e8cbaf6d0bc74edf4bfa1a2856f609745c472dc88c37a15e5666d01269 46039 "$e"
(cd "$p"; sha256sum --strict -c SHA256SUMS)
grep -Fx PF313B_JAVA_CONFIG_VALIDATION_OK "$e/java-test.txt"
grep -Fx PF315B_TESTED_GENERIC_SESSION_PAYLOAD_OK "$e/result.txt"
gh api "repos/$repo/contents/research/game-launch315a/verify.py?ref=5af1dadbfb1e79f6da0cb3a1eb97a3d381b5774c" --jq .content | base64 -d > "$RUNNER_TEMP/pf315a-verify.py"
python3 "$RUNNER_TEMP/pf315a-verify.py" "$e"
base=android/app/src/main
for item in FixedSession315.kt FixedSessionEvidence315Test.kt; do
  gh api "repos/$repo/contents/research/android-profile315/$item?ref=$GITHUB_SHA" --jq .content | base64 -d > "$RUNNER_TEMP/$item"
  test -s "$RUNNER_TEMP/$item"
done
cp "$RUNNER_TEMP/FixedSession315.kt" "$base/kotlin/com/playforge/playforge/"
cp "$RUNNER_TEMP/FixedSessionEvidence315Test.kt" android/app/src/test/java/com/playforge/playforge/
python3 - "$p" "$e" <<'PY'
import gzip,hashlib,json,pathlib,re,shutil,sys
p,e=map(pathlib.Path,sys.argv[1:])
m=json.loads((p/"manifest.json").read_text())
assert m["sourceCommit"]=="1fb9b9b72f4a28e7f3169a4dacfcbd73af6da21b" and m["runId"]=="50192187961"
assert m["fixedFixturesOnly"] is True and m["androidRuntimeValidated"] is False and m["expectedExit"]=={"root":0,"nested":23}
def pin(f):
    with f.open("rb") as stream: return {"bytes":f.stat().st_size,"sha256":hashlib.file_digest(stream,"sha256").hexdigest()}
for n,v in m["assets"].items():
    assert pin(p/n)==v,n
def kpin(v):
    return f'FixedProfile309.Pin({v["bytes"]}L, "{v["sha256"]}")'
dest=pathlib.Path("android/app/src/main/assets/diagnostic/fixed315")
dest.mkdir(parents=True)
trusted=pin(p/"trusted.bin")
trusted_bytes=(p/"trusted.bin").read_bytes()
suffix=(e/"trusted.cpio.gz").read_bytes()
assert suffix and trusted_bytes.endswith(suffix)
assert hashlib.sha256(trusted_bytes[:-len(suffix)]).hexdigest()=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
shutil.copyfile(p/"trusted.bin",dest/"trusted.bin")
rows=[]
for label,entry in (("root","Probe Root.exe"),("nested","Nested $ Data/Probe 'Two'.exe")):
    d=p/label
    assert (d/"entry").read_text()==entry+"\n"
    for name in ("entry","cpu","ram","disk.bytes","disk.sha256","scratch.bytes","expected.sha256"):
        assert (d/name).read_bytes()==(e/label/name).read_bytes()
    assert (d/"config.bin").read_bytes()==(e/label/"config.cpio.gz").read_bytes()
    size=int((d/"disk.bytes").read_text()); digest=(d/"disk.sha256").read_text().split()[0]
    assert re.fullmatch("[0-9a-f]{64}",digest) and (64<<20)<size<=(2560<<20) and size%512==0
    h=hashlib.sha256(); total=0
    with gzip.open(d/"game.bin","rb") as f:
        while chunk:=f.read(1048576):
            total+=len(chunk); assert total<=size; h.update(chunk)
    assert total==size and h.hexdigest()==digest
    (dest/label).mkdir()
    for name in ("game.bin","config.bin","expected.sha256"): shutil.copyfile(d/name,dest/label/name)
    escaped=json.dumps(entry).replace("$",r"\$")
    rows.append(f'        val {label} = SessionPins315("{label}", {escaped}, {m["expectedExit"][label]}, {kpin(trusted)}, {kpin({"bytes":size,"sha256":digest})}, {kpin(pin(d/"game.bin"))}, {kpin(pin(d/"config.bin"))}, {kpin(pin(d/"expected.sha256"))})')
base=pathlib.Path("android/app/src/main/kotlin/com/playforge/playforge")
(base/"SessionPins315.kt").write_text("package com.playforge.playforge\ninternal data class SessionPins315(val label: String, val entry: String, val expectedExit: Int, val trusted: FixedProfile309.Pin, val data: FixedProfile309.Pin, val compressed: FixedProfile309.Pin, val config: FixedProfile309.Pin, val sums: FixedProfile309.Pin) {\n    companion object {\n"+"\n".join(rows)+"\n    }\n}\n")
def edit(path,a,b):
    s=path.read_text(); assert s.count(a)==1,(path,a);path.write_text(s.replace(a,b))
anchor='check(cpu == 4 || cpu == 8 || cpu == 312 || cpu == 313 || cpu == 314) { "Unreviewed fixed profile" }'
for n in ("MainActivity.kt","GameLibrary301.kt"):
    edit(base/n,anchor,'check(cpu == 4 || cpu == 8 || cpu == 312 || cpu == 313 || cpu == 314 || cpu == 315 || cpu == 316) { "Unreviewed fixed profile" }')
f=base/"MainActivity.kt"
s=f.read_text()
match=re.search(r'^\s*8 -> FixedProfile309\(this, source, root, 8, 3072, (FixedProfile309.Pin\(3221225472L, "[0-9a-f]{64}"\)), .*verify, foreground, start, release\)$',s,re.M)
assert match
anchor='            val runner = when (cpu) {'
assert s.count(anchor)==1
s=s.replace(anchor, '            if (cpu == 315 || cpu == 316) return FixedSession315(this, source, root, '+match[1]+', if (cpu == 315) SessionPins315.root else SessionPins315.nested, verify, foreground, start, release).run()\n'+anchor)
f.write_text(s)
f=pathlib.Path("lib/features/library/presentation/game_library_screen.dart")
s=f.read_text();i=s.index("for (final cpu in [4, 8])")
s=s[:i]+"""for (final selector in [315, 316])
            Card(child: ListTile(
              title: Text(selector == 315 ? t('اختبار خروج Wine 0', 'Test Wine process exit 0') : t('اختبار خروج Wine 23', 'Test Wine process exit 23')),
              subtitle: const Text('Fixed synthetic EXE / 8 vCPU / 3072 MiB'),
              onTap: _busy ? null : () => _run(() => _testFixedProfile(selector)),
            )),
          """+s[i:];f.write_text(s)
f=pathlib.Path("test/game_library301_test.dart")
s=f.read_text()
s,n=re.subn(r'anyOf\(\s*4,\s*8,\s*312,\s*313,\s*314,?\s*\)',"anyOf(4, 8, 312, 313, 314, 315, 316)",s)
assert n==1
s,n=re.subn(r'\[\s*312,\s*313,\s*314,?\s*\]',"[312, 313, 314, 315, 316]",s)
assert n==1
i=s.rfind('}')
s=s[:i]+"""
  for (final status in [0, 23]) {
    testWidgets('generic fixed process exit $status', (tester) async {
      await tester.pumpWidget(app(const Locale('en')));
      await tester.pumpAndSettle();
      final target = find.text('Test Wine process exit $status');
      await tester.scrollUntilVisible(target, 100, scrollable: find.byType(Scrollable).first);
      await tester.tap(target);
      await tester.pumpAndSettle();
      expect(calls, contains('testFixedProfile309'));
      expect(find.text('Fixed Wine profile passed'), findsOneWidget);
    });
  }
"""+s[i:]
f.write_text(s)
PY
dart format lib/features/library/presentation/game_library_screen.dart test/game_library301_test.dart
flutter analyze --no-pub
flutter test --no-pub
git diff --check
