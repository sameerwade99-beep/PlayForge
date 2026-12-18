from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
old=r'''  if run_wine /github/home/wine-wow64/bin/wine "$executable" >/dev/null 2>&1; then
    code=0
  else
    code=$?
  fi
  printf 'PF315_GUEST_PROCESS_EXIT=%s\n' "$code"
  run_wine /github/home/wine-wow64/bin/wineserver -w >/dev/null 2>&1
  echo PF315_GUEST_WINESERVER_DRAINED'''
new=r'''  # The root-owned FIFO is opened before run_wine switches to the guest user.
  # Capture only the first 8192 bytes; drain all excess to avoid changing the process exit.
  capture=$(mktemp -d /tmp/pf318-log.XXXXXX)
  mkfifo -m 0600 "$capture/pipe"
  (head -c 8192 > "$capture/output"; cat >/dev/null) < "$capture/pipe" &
  collector=$!
  if run_wine /github/home/wine-wow64/bin/wine "$executable" >"$capture/pipe" 2>&1; then
    code=0
  else
    code=$?
  fi
  printf 'PF315_GUEST_PROCESS_EXIT=%s\n' "$code"
  run_wine /github/home/wine-wow64/bin/wineserver -w >/dev/null 2>&1
  echo PF315_GUEST_WINESERVER_DRAINED
  wait "$collector"
  printf 'PF318_GUEST_LOG_BYTES=%s\n' "$(wc -c < "$capture/output" | tr -d ' ')"
  # Strip terminal control characters and distinguish application data from trusted markers.
  (LC_ALL=C tr -cd '\11\12\40-\176' < "$capture/output"; printf '\n') | sed 's/^/PF318_APP_LOG: /'
  rm -rf "$capture"'''
assert s.count(old)==1
p.write_text(s.replace(old,new))
