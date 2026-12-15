install -o 1000 -g 1000 -m 644 /pf250c/pf267.exe /home/pfprobe/pf250c/pf267.exe
(
  cd /home/pfprobe/pf250c
  echo PF267_START
  rc=0
  run_wine /usr/bin/env DISPLAY=:98 GALLIUM_DRIVER=virgl WINEDEBUG=-all,+d3d /github/home/wine-wow64/bin/wine /home/pfprobe/pf250c/pf267.exe > pf267.bin 2> pf267.log || rc=$?
  grep -Ei 'GL_RENDERER:|DEVICE_HRESULT=|PIXELS_CHECKED=|FAILED=|PF267_WRITE_FAILED|INVALID_READBACK|^RESULT=' pf267.log | tail -n 24 || true
  echo "PF267_EXIT=$rc"
  test "$rc" = 0 || exit 1
  test "$(stat -c %s pf267.bin)" = 49152 || exit 1
  grep -Eiq 'trace:d3d:.*GL_RENDERER:.*virgl' pf267.log || exit 1
  echo PF267_FL93_READBACK_OK
)
