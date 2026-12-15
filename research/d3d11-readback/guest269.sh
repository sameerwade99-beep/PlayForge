install -o 1000 -g 1000 -m 644 /pf250c/pf269.exe /home/pfprobe/pf250c/pf269.exe
(
  cd /home/pfprobe/pf250c
  echo PF269_START
  rc=0
  run_wine /usr/bin/env DISPLAY=:98 GALLIUM_DRIVER=virgl WINEDEBUG=-all,+d3d /github/home/wine-wow64/bin/wine /home/pfprobe/pf250c/pf269.exe > pf269.bin 2> pf269.log || rc=$?
  grep -Ei 'GL_RENDERER:|PF269_|:err:d3d:' pf269.log | tail -n 24 || true
  echo "PF269_EXIT=$rc"
  test "$rc" = 0 || exit 1
  test "$(stat -c %s pf269.bin)" = 131072 || exit 1
  grep -Eiq 'trace:d3d:.*GL_RENDERER:.*virgl' pf269.log || exit 1
  echo PF269_FL93_READBACK_OK
)
