install -o 1000 -g 1000 -m 644 /pf250c/pf269.exe /home/pfprobe/pf250c/pf269.exe
(
  cd /home/pfprobe/pf250c
  echo PF270_START
  echo PF270_RGBA_BEGIN
  (
    rc=0
    run_wine /usr/bin/env DISPLAY=:98 GALLIUM_DRIVER=virgl WINEDEBUG=-all,+d3d /github/home/wine-wow64/bin/wine /home/pfprobe/pf250c/pf269.exe 2> pf270.log || rc=$?
    echo "$rc" > pf270.status
  ) | base64 -w 76
  echo PF270_RGBA_END
  grep -Ei 'GL_RENDERER:|PF269_|:err:d3d:' pf270.log | tail -n 24 || true
  rc=$(cat pf270.status)
  echo "PF270_EXIT=$rc"
  test "$rc" = 0 || exit 1
  grep -Eiq 'trace:d3d:.*GL_RENDERER:.*virgl' pf270.log || exit 1
  echo PF270_FL93_READBACK_OK
)
