install -o 1000 -g 1000 -m 644 /pf250c/pf268.exe /home/pfprobe/pf250c/pf268.exe
(
  cd /home/pfprobe/pf250c
  echo PF268_START
  rc=0
  run_wine /usr/bin/env DISPLAY=:98 GALLIUM_DRIVER=virgl WINEDEBUG=-all,+d3d /github/home/wine-wow64/bin/wine /home/pfprobe/pf250c/pf268.exe > pf268.bin 2> pf268.log || rc=$?
  grep -Ei 'GL_RENDERER:|PF268_|:err:d3d:' pf268.log | tail -n 24 || true
  echo "PF268_EXIT=$rc"
  test "$rc" = 0 || exit 1
  test "$(stat -c %s pf268.bin)" = 16384 || exit 1
  grep -Eiq 'trace:d3d:.*GL_RENDERER:.*virgl' pf268.log || exit 1
  echo PF268_FL93_READBACK_OK
)
