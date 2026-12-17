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

# Preserve the exact previously verified legacy diagnostic initramfs after comparing newc contents.
archive="$RUNNER_TEMP/previous-310.zip"
digest=0e3a32b0ebdcf0c38e6d27dec68fa66305cf29aac95fdbfa91d307c92a72a372
api="https://api.github.com/repos/$GITHUB_REPOSITORY/actions/artifacts/17142404654"
gh api "repos/$GITHUB_REPOSITORY/actions/artifacts/17142404654" | jq -e --arg expected "sha256:$digest" '.workflow_run.id==50111348534 and .expired==false and .name=="playforge-310-stream-build-only" and .digest==$expected and .size_in_bytes==2553426859'
for attempt in 1 2 3; do
  if curl -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 30 --speed-limit 65536 --speed-time 90 --max-time 900 --max-filesize 2553426859 -H "Authorization: Bearer $GH_TOKEN" "$api/zip" -o "$archive" &&
      echo "$digest  $archive" | sha256sum -c -; then
    break
  fi
  test "$attempt" -lt 3
  sleep 10
done
unzip -q "$archive" -d "$RUNNER_TEMP/previous-preview"
mkdir -p "$RUNNER_TEMP/previous-preview"
(cd "$RUNNER_TEMP/previous-preview"; sha256sum -c SHA256SUMS)

python3 - "$RUNNER_TEMP" <<'PY308PRESERVE'
import gzip, hashlib, io, json, pathlib, sys, zipfile
root=pathlib.Path(sys.argv[1])
base=pathlib.Path("android/app/src/main/assets/diagnostic")
prior=root/"previous-preview/PlayForge-preview-310.apk"
manifest=json.loads((root/"previous-preview/update.json").read_text())
assert manifest["package"]=="com.playforge.playforge" and manifest["versionCode"]==310 and manifest["asset"]==prior.name
assert manifest["bytes"]==prior.stat().st_size
with prior.open("rb") as stream:
    assert hashlib.file_digest(stream,"sha256").hexdigest()==manifest["sha256"]
def sha(data):
    return hashlib.sha256(data).hexdigest()
def inventory(blob):
    # newc headers contain host-dependent inode, device and mtime values.
    # Compare ordered paths, type/mode, ownership, links, device nodes, and every payload byte.
    assert 0<len(blob)<=8388608
    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream:
        raw=stream.read(64*1024*1024+1)
    assert len(raw)<=64*1024*1024
    pos=0
    result=[]
    names=set()
    while True:
        header=raw[pos:pos+110]
        assert len(header)==110 and header[:6]==b"070701"
        ino,mode,uid,gid,nlink,mtime,size,devmaj,devmin,rdevmaj,rdevmin,namesize,check=(
            int(header[i:i+8],16) for i in range(6,110,8))
        assert check==0 and 1<=namesize<=4096 and size<=len(raw)
        pos+=110
        name=raw[pos:pos+namesize]
        assert len(name)==namesize and name[-1:]==b"\0" and b"\0" not in name[:-1]
        name=name[:-1]
        pos=(pos+namesize+3)&~3
        payload=raw[pos:pos+size]
        assert len(payload)==size
        pos=(pos+size+3)&~3
        if name==b"TRAILER!!!":
            assert not size and not any(raw[pos:])
            break
        assert name not in names
        names.add(name)
        # These archives contain no hardlinked regular files; a change is not metadata-only.
        if mode & 0o170000 == 0o100000:
            assert nlink==1, name
        result.append((name,mode,uid,gid,nlink,rdevmaj,rdevmin,size,sha(payload)))
    assert result
    return result
def validate_triplet(blob,hash_bytes,size_bytes):
    assert sha(blob)==hash_bytes.decode("ascii").strip()
    assert len(blob)==int(size_bytes)
    return inventory(blob)
report={}
with zipfile.ZipFile(prior) as z:
    for stem,candidate in (
        ("qemu-linux-disk-initramfs",root/"linux-disk-candidate"),
        ("qemu-large-disk-initramfs",root/"large-disk-candidate"),
    ):
        prefix="assets/diagnostic/"+stem
        for ext in (".bin",".sha256",".bytes"):
            assert z.namelist().count(prefix+ext)==1
        old=z.read(prefix+".bin")
        oldsha=z.read(prefix+".sha256")
        oldsize=z.read(prefix+".bytes")
        oldcontents=validate_triplet(old,oldsha,oldsize)
        current=candidate/"qemu-linux-disk-initramfs.cpio.gz"
        current_sha=candidate/"qemu-linux-disk-initramfs.sha256"
        new=current.read_bytes()
        newcontents=validate_triplet(new,current_sha.read_bytes(),str(len(new)).encode())
        assert oldcontents==newcontents, ("Legacy archive content/permission mismatch",stem)
        report[stem]={"generated_sha256":sha(new),"retained_sha256":sha(old),"entries":len(oldcontents),"content_equal":True}
        # The small fixture is copied by the existing build step; the large one is already staged.
        if stem=="qemu-linux-disk-initramfs":
            current.write_bytes(old)
            current_sha.write_bytes(oldsha)
            (candidate/"qemu-linux-disk-initramfs.bytes").write_bytes(oldsize)
        else:
            for ext,data in ((".bin",old),(".sha256",oldsha),(".bytes",oldsize)):
                (base/(stem+ext)).write_bytes(data)
        print("PF308_LEGACY_INITRAMFS_EQUAL_AND_RETAINED",stem,sha(old),flush=True)
(root/"pf308b-source/legacy-initramfs-preservation.json").write_text(json.dumps(report,indent=2)+"\n")
PY308PRESERVE
