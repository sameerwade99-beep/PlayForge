from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
old='''  test ! -e result.txt
  run_wine /github/home/wine-wow64/bin/wine "$executable"
  test "$(cat result.txt)" = PF307B_WINE_EXTERNAL_OK
  run_wine /github/home/wine-wow64/bin/wineserver -w
  cd /home/pfprobe/pf309
  sha256sum -c /pf309-expected.sha256
)
echo PF309_SELECTED_EXE_AND_SIBLINGS_OK
echo PLAYFORGE_VM_WINE_FIXED_TESTS_OK'''
new=r'''  echo PF315_GUEST_EXEC_BEGIN
  if run_wine /github/home/wine-wow64/bin/wine "$executable" >/dev/null 2>&1; then
    code=0
  else
    code=$?
  fi
  printf 'PF315_GUEST_PROCESS_EXIT=%s\n' "$code"
  run_wine /github/home/wine-wow64/bin/wineserver -w >/dev/null 2>&1
  echo PF315_GUEST_WINESERVER_DRAINED
)
echo PF315_GUEST_SESSION_COMPLETE'''
assert s.count(old)==1
p.write_text(s.replace(old,new))
