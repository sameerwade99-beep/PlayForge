#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
gh api "repos/$repo/actions/runs/50160001722" | jq -e '.conclusion=="success" and .head_sha=="8a4b09d3345a37c9fff9e1d9888f224c8f3a3a55"'
fetch() {
 local id="$1" name="$2" digest="$3" size="$4" dest="$5"
 gh api "repos/$repo/actions/artifacts/$id" | jq -e --arg digest "sha256:$digest" --arg name "$name" --argjson size "$size" '.workflow_run.id==50160001722 and .expired==false and .name==$name and .digest==$digest and .size_in_bytes==$size'
 mkdir -p "$dest"
 gh api "repos/$repo/actions/artifacts/$id/zip" > "$dest.zip"
 echo "$digest  $dest.zip" | sha256sum -c -
 test "$(stat -c %s "$dest.zip")" = "$size"
 unzip -q "$dest.zip" -d "$dest"
}
p="$RUNNER_TEMP/pf313b-payload"; e="$RUNNER_TEMP/pf313b-evidence"
fetch 17166640451 playforge-313b-tested-session-payload 05406ad545e96afc6d0c3726c1e27d5624c9e0f46154a1f88d9c10c24740d324 1345808 "$p"
fetch 17166526972 playforge-313b-android-session-writer-evidence 68cb74de5410cc030821bb24c0bdf149b53710c616b07f241b6f85e1108def4d 45057 "$e"
(cd "$p"; sha256sum --strict -c SHA256SUMS)
grep -Fx PF313B_JAVA_CONFIG_VALIDATION_OK "$e/java-test.txt"
grep -Fx PF313B_ANDROID_COMPATIBLE_WRITER_HOST_OK "$e/result.txt"
gh api "repos/$repo/contents/research/game-launch313a/verify.py?ref=ae2db16c10173ae548ae10394d718b25d634bfdb" --jq .content | base64 -d > "$RUNNER_TEMP/pf313a-verify.py"
python3 "$RUNNER_TEMP/pf313a-verify.py" "$e"
gh api "repos/$repo/contents/research/game-launch313b/SessionConfig313.java?ref=8a4b09d3345a37c9fff9e1d9888f224c8f3a3a55" --jq .content | base64 -d > "$RUNNER_TEMP/SessionConfig313.java"
cmp "$p/SessionConfig313.java" "$RUNNER_TEMP/SessionConfig313.java"
gh api "repos/$repo/contents/research/android-profile313/FixedSession313.kt?ref=$GITHUB_SHA" --jq .content | base64 -d > "$RUNNER_TEMP/FixedSession313.kt"
base=android/app/src/main
mkdir -p "$base/java/com/playforge/playforge"
cp "$RUNNER_TEMP/SessionConfig313.java" "$base/java/com/playforge/playforge/"
cp "$RUNNER_TEMP/FixedSession313.kt" "$base/kotlin/com/playforge/playforge/"
python3 - "$p" "$e" <<'PY'
import gzip,hashlib,json,pathlib,re,shutil,sys
p,e=map(pathlib.Path,sys.argv[1:])
m=json.loads((p/"manifest.json").read_text())
assert m["sourceCommit"]=="8a4b09d3345a37c9fff9e1d9888f224c8f3a3a55" and m["runId"]=="50160001722"
assert m["fixedFixturesOnly"] is True and m["androidRuntimeValidated"] is False
def pin(f):
    with f.open("rb") as stream: return {"bytes":f.stat().st_size,"sha256":hashlib.file_digest(stream,"sha256").hexdigest()}
for n,v in m["assets"].items():
    assert pin(p/n)==v,n
def kpin(v):
    return f'FixedProfile309.Pin({v["bytes"]}L, "{v["sha256"]}")'
dest=pathlib.Path("android/app/src/main/assets/diagnostic/fixed313")
dest.mkdir(parents=True)
trusted=pin(p/"trusted.bin")
assert (p/"trusted.bin").read_bytes().endswith((e/"trusted.cpio.gz").read_bytes())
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
    rows.append(f'        val {label} = SessionPins313("{label}", {escaped}, {kpin(trusted)}, {kpin({"bytes":size,"sha256":digest})}, {kpin(pin(d/"game.bin"))}, {kpin(pin(d/"config.bin"))}, {kpin(pin(d/"expected.sha256"))})')
base=pathlib.Path("android/app/src/main/kotlin/com/playforge/playforge")
(base/"SessionPins313.kt").write_text("package com.playforge.playforge\ninternal data class SessionPins313(val label: String, val entry: String, val trusted: FixedProfile309.Pin, val data: FixedProfile309.Pin, val compressed: FixedProfile309.Pin, val config: FixedProfile309.Pin, val sums: FixedProfile309.Pin) {\n    companion object {\n"+"\n".join(rows)+"\n    }\n}\n")
def edit(path,a,b):
    s=path.read_text(); assert s.count(a)==1,(path,a);path.write_text(s.replace(a,b))
anchor='check(cpu == 4 || cpu == 8 || cpu == 312) { "Unreviewed fixed profile" }'
for n in ("MainActivity.kt","GameLibrary301.kt"):
    edit(base/n,anchor,'check(cpu == 4 || cpu == 8 || cpu == 312 || cpu == 313 || cpu == 314) { "Unreviewed fixed profile" }')
f=base/"MainActivity.kt"
s=f.read_text()
match=re.search(r'^\s*8 -> FixedProfile309\(this, source, root, 8, 3072, (FixedProfile309.Pin\(3221225472L, "[0-9a-f]{64}"\)), .*verify, foreground, start, release\)$',s,re.M)
assert match
anchor='            val runner = when (cpu) {'
assert s.count(anchor)==1
s=s.replace(anchor, '            if (cpu == 313 || cpu == 314) return FixedSession313(this, source, root, '+match[1]+', if (cpu == 313) SessionPins313.root else SessionPins313.nested, verify, foreground, start, release).run()\n'+anchor)
f.write_text(s)
f=pathlib.Path("lib/features/library/presentation/game_library_screen.dart")
edit(f,"(cpu == 312 ? 8 : cpu)","(cpu >= 312 ? 8 : cpu)")
s=f.read_text();i=s.index("for (final cpu in [4, 8])")
s=s[:i]+"""for (final selector in [313, 314])
            Card(child: ListTile(
              title: Text(selector == 313 ? t('اختبار جلسة Wine الأولى', 'Test Wine session root') : t('اختبار جلسة Wine الثانية', 'Test Wine session nested')),
              subtitle: const Text('8 vCPU / 3072 MiB / 1280x720'),
              onTap: _busy ? null : () => _run(() => _testFixedProfile(selector)),
            )),
          """+s[i:];f.write_text(s)
f=pathlib.Path("test/game_library301_test.dart")
edit(f,"anyOf(4, 8, 312)","anyOf(4, 8, 312, 313, 314)")
edit(f,"call.arguments == 312 ? 8 : call.arguments","[312, 313, 314].contains(call.arguments) ? 8 : call.arguments")
s=f.read_text();i=s.rfind('}')
s=s[:i]+"""
  testWidgets('variable session diagnostic root selector', (tester) async {
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    final target = find.text('Test Wine session root');
    await tester.ensureVisible(target);
    await tester.tap(target);
    await tester.pumpAndSettle();
    expect(calls, contains('testFixedProfile309'));
    expect(find.text('Fixed Wine profile passed'), findsOneWidget);
  });
  testWidgets('variable session diagnostic nested selector', (tester) async {
    await tester.pumpWidget(app(const Locale('en')));
    await tester.pumpAndSettle();
    final target = find.text('Test Wine session nested');
    await tester.scrollUntilVisible(target, 100, scrollable: find.byType(Scrollable).first);
    await tester.tap(target);
    await tester.pumpAndSettle();
    expect(calls, contains('testFixedProfile309'));
    expect(find.text('Fixed Wine profile passed'), findsOneWidget);
  });
"""+s[i:]
# The extra session cards push legacy diagnostics outside the lazily built viewport.
# Scroll the library list until the target exists before tapping; retain all assertions.
old="await tester.ensureVisible(target);"
assert s.count(old)>=3
s=s.replace(old,"await tester.scrollUntilVisible(target, 100, scrollable: find.byType(Scrollable).first);")
f.write_text(s)
PY
dart format lib/features/library/presentation/game_library_screen.dart test/game_library301_test.dart
flutter analyze --no-pub
flutter test --no-pub
git diff --check
