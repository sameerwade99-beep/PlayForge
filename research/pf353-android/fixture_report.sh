# Exact hosted fixture only; never inspect arbitrary imported game's data.
pf353_fixture_check() {
  pf353_fixture=0
  if test "$(basename "$1")" = Direct3D.exe && test "$(stat -c %s "$1")" = 486518 &&
     test "$(sha256sum "$1" | cut -d ' ' -f 1)" = a403a98dd6d9f228f515af072b4984c5c937ed3fdedcd15ae37c418e4419e915; then
    for pf353_name in pf353-wgl.txt pf353-green.txt pf353-red.txt pf353-click.txt; do
      test ! -e "$pf353_name" && test ! -L "$pf353_name" || return 74
    done
    pf353_fixture=1
  fi
}
pf353_fixture_report() {
  test "${pf353_fixture:-0}" = 1 || return 0
  echo PF353_FIXTURE_REPORT_BEGIN
  if test -f pf353-wgl.txt && test ! -L pf353-wgl.txt &&
     test "$(stat -c %s pf353-wgl.txt)" -le 8192; then
    LC_ALL=C awk '
      length($0)<=240 &&
      $0 ~ /^PF353_PHASE (WGL_[A-Z0-9_]+|D3D_[A-Z0-9_]+) a=-?[0-9]+ b=-?[0-9]+$/ {print "PF353_FIXTURE_REPORT: " $0; next}
      length($0)<=240 &&
      $0 ~ /^PF353_PHASE WGL_(VERSION|RENDERER|CORE33_VERSION|CORE33_RENDERER) [ -~]+$/ {print "PF353_FIXTURE_REPORT: " $0}
    ' pf353-wgl.txt
  else
    echo PF353_FIXTURE_REPORT_MISSING=phases
  fi
  for pf353_pair in \
    'pf353-green.txt:PF353_D3D11_GREEN_READBACK_16_16' \
    'pf353-red.txt:PF353_D3D11_RED_READBACK_16_16' \
    'pf353-click.txt:PF353_WIN32_LEFT_CLICK_RECEIVED'; do
    pf353_name=${pf353_pair%%:*}
    pf353_marker=${pf353_pair#*:}
    if test -f "$pf353_name" && test ! -L "$pf353_name" &&
       test "$(stat -c %s "$pf353_name")" = "$((${#pf353_marker}+1))" &&
       test "$(cat "$pf353_name")" = "$pf353_marker"; then
      printf 'PF353_FIXTURE_REPORT: %s\n' "$pf353_marker"
    else
      printf 'PF353_FIXTURE_REPORT_MISSING=%s\n' "$pf353_name"
    fi
  done
  echo PF353_FIXTURE_REPORT_END
}
