set -euo pipefail
evidence="$RUNNER_TEMP/wine11-248-evidence"
(
  cd "$evidence"
  test "$(stat -c %s gui187-bootstrap.cpio.gz)" = 3529281
  echo '3079b879dcddbabaa6a807e24cd76d68bf0f96a49c1ad4cca898788633eb2f7d  gui187-bootstrap.cpio.gz' | sha256sum -c -
  sha256sum -c GUI187_BOOTSTRAP_SHA256
  gzip -t gui187-bootstrap.cpio.gz
  printf '%s' PF248_EXTERNAL_GAME_OK | cmp - 248-game-result.txt
  cmp 187-original.txt 187-original.txt.extracted
  cmp 187-window-ready 187-window-closed
  python3 - <<'PY'
from pathlib import Path
lines=Path("gui173-guest.log").read_text(errors="replace").splitlines()
events=["PF187_EXTERNAL_CAPTURE_OK","PF248_EXTERNAL_GAME_DIRECTORY_OK","PLAYFORGE_VM_WINE_FIXED_TESTS_OK"]
assert all(lines.count(e)==1 for e in events)
assert [lines.index(e) for e in events]==sorted(lines.index(e) for e in events)
PY
)
python3 - <<'PY'
from pathlib import Path
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
def change(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b)
change("3453469L","3529281L")
change("50e9c4b25e487a55ebafd463f7007500a8298279493448804d780f8ca9c42a87","3079b879dcddbabaa6a807e24cd76d68bf0f96a49c1ad4cca898788633eb2f7d")
change('externalEvents.all { e -> inputLines.count { it == e } == 1 } &&','externalEvents.all { e -> inputLines.count { it == e } == 1 } &&\n                          inputLines.count { it == "PF248_EXTERNAL_GAME_DIRECTORY_OK" } == 1 &&\n                          inputLines.indexOf(externalEvents.last()) < inputLines.indexOf("PF248_EXTERNAL_GAME_DIRECTORY_OK") &&\n                          inputLines.indexOf("PF248_EXTERNAL_GAME_DIRECTORY_OK") < inputLines.indexOf("PLAYFORGE_VM_WINE_FIXED_TESTS_OK") &&')
change('if (external && !game) phases.add("PLAYFORGE_ANDROID_EXTERNAL_187_OK")','if (external && !game) {\n                              phases.add("PLAYFORGE_ANDROID_EXTERNAL_187_OK")\n                              phases.add("PLAYFORGE_ANDROID_248_EXTERNAL_GAME_DIRECTORY_OK")\n                          }')
s=s.replace("7-Zip x64 offline / تجربة برنامج Windows","7-Zip + Win64 EXE/DLL offline / اختبار مجلد لعبة")
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
old="Test actual 7-Zip x64"
assert d.count(old)==1
d=d.replace(old,"Test 7-Zip + external game directory 248")
d=d.replace("تجربة 7-Zip x64 الحقيقي","اختبار مجلد لعبة Windows 248 و7-Zip")
ui.write_text(d)
print("PLAYFORGE_248_ANDROID_PINNED_INTEGRATION_OK")
PY
install -m 644 "$evidence/gui187-bootstrap.cpio.gz" android/app/src/main/assets/diagnostic/wine11-187-external-bootstrap.bin
git diff --check
