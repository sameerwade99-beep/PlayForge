#!/usr/bin/env python3
"""PF415 research-only exact additive boot patch. No protected guest root edits outside snapshot."""
import hashlib,pathlib,sys
d=pathlib.Path(sys.argv[1])
def exact(n,expected,size):
 b=(d/n).read_bytes()
 assert len(b)==size and hashlib.sha256(b).hexdigest()==expected,n
 return b.decode("utf-8")
def one(text,old,new):
 assert text.count(old)==1,old[:100]
 return text.replace(old,new)
outer=exact("init-original415","3c27fa8ffb5c65581611ecf1443e774f198bed816bff137bef0554bf844916bc",5106)
guest=exact("init-guest-original415","814814edbc8923b694ce591b0f3130fd0d81ff8591866155420f301e00dbe5e0",19003)
outer=one(outer,'/bin/busybox cp /init-guest /newroot/init\n',
'''test -s /pf415-capture
test ! -e /newroot/pf415-capture
/bin/busybox cp /pf415-capture /newroot/pf415-capture
/bin/busybox chmod 0555 /newroot/pf415-capture
/bin/busybox cmp /pf415-capture /newroot/pf415-capture
echo PF415_SCREEN_HELPER_STAGED
/bin/busybox cp /init-guest /newroot/init
''')
# Only explicit diagnostic route replaces previous screenshot/serial sample.
# All direct FUSE, disk hashes, Wine evidence, process/wineserver cleanup stay exact.
start='    # Private, root-owned lock. Open each writer'
end='    PF325_WINE_LIMIT=2400\n'
assert guest.count(start)==guest.count(end)==1
a=guest.index(start);b=guest.index(end,a)
screen='''    echo PF353_GUEST_CLIENT_POLICY=virgl,display=:99
    screen_port=
    screen_tries=0
    while test "$screen_tries" -lt 30; do
      for screen_name in /sys/class/virtio-ports/*/name; do
        if test -f "$screen_name" && test "$(cat "$screen_name")" = playforge.screen415; then
          screen_dir=@{screen_name%/name}
          test -z "$screen_port" || exit 74
          screen_port=/dev/@{screen_dir##*/}
        fi
      done
      if test -n "$screen_port" && test -c "$screen_port"; then break; fi
      screen_port=
      screen_tries=$((screen_tries+1)); sleep 1
    done
    test -n "$screen_port" && test -c "$screen_port" && test "$screen_port" != "$pf355_port"
    chown root:1000 "$screen_port"
    chmod 0660 "$screen_port"
    echo PF415_GUEST_SCREEN_PORT_READY
    timeout -k 3 250 setpriv --reuid=1000 --regid=1000 --clear-groups env -i PATH=/usr/bin:/bin HOME=/home/pfprobe LC_ALL=C DISPLAY=:99 /pf415-capture "$screen_port" &
    screen_pid=$!
'''.replace('@{',chr(36)+'{')
guest=guest[:a]+screen+guest[b:]
guest=one(guest,'    pf336_emit echo PF325_GUEST_DIAGNOSTIC_POLICY=timeout:2400,verbose:yes,winedebug:+timestamp,+loaddll 7<"$capture/pf336.serial.lock" || exit 74\n',
           '    echo PF325_GUEST_DIAGNOSTIC_POLICY=timeout:2400,verbose:yes,winedebug:+timestamp,+loaddll\n')
guest=one(guest,'  if test -n "$pf326_live"; then exec 3</dev/null; else exec 3<&0; fi\n','  exec 3</dev/null\n')
a=guest.index('  if test -n "$pf326_live"; then\n',guest.index('  exec 3<&-\n'))
b=guest.index('  unset PF325_WINE_LIMIT\n',a)
guest=guest[:a]+'''  printf 'PF315_GUEST_PROCESS_EXIT=%s\\n' "$code"
  echo PF415_SELECTED_WINE_RETURNED
  test -n "@{screen_pid:-}"
  screen_rc=0
  wait "$screen_pid" || screen_rc=$?
  if test "$screen_rc" -eq 0; then
    echo PF415_GUEST_SCREEN_STREAM_CLEAN
  else
    printf 'PF415_GUEST_SCREEN_STREAM_FAILURE=%s\\n' "$screen_rc"
  fi
'''.replace('@{',chr(36)+'{')+guest[b:]
# The original exit marker must move before the screen wait, not be duplicated.
guest=one(guest,'  printf \'PF315_GUEST_PROCESS_EXIT=%s\\n\' "$code"\n  run_wine /github/home/wine-wow64/bin/wineserver -w >/dev/null 2>&1\n',
               '  run_wine /github/home/wine-wow64/bin/wineserver -w >/dev/null 2>&1\n')
# Defer a screen-helper failure until original Wine/FUSE cleanup has completed.
guest=one(guest,'  echo PF355_DIRECT_SOURCE_UNMOUNTED\n)',
               '  echo PF355_DIRECT_SOURCE_UNMOUNTED\n  test "$screen_rc" -eq 0\n)')

# Retain the fixed synthetic fixture's tiny exact marker stream independent of verbose Wine trace.
guest=one(guest,'-v game_diag="$pf353_fixture" \'',
    '-v game_diag="$pf353_fixture" -v screenapp="$capture/screenapp" \'')
marker_logic=r'''
        marker415=$0; sub(/\r$/,"",marker415)
        if (screen_count<24 && length(marker415)<=128 && marker415 ~ /^(PF355_WIN64_SOURCE_RANDOM_READ_OK|PF355_WIN64_SOURCE_MAPPING_READ_OK|PF355_WIN64_SOURCE_WRITE_REJECTED|PF355_WIN64_DIRECT_SOURCE_EXEC_OK|PF415_WIN64_ENTRY|PF415_GUI_METRICS width=[0-9]+ height=[0-9]+|PF415_GUI_WINDOW_CREATED|PF415_GUI_DEVICE hr=[[:xdigit:]]+ fl=[[:xdigit:]]+|PF415_GUI_STAGE stage=(buffer|rtv|texture|present) hr=[[:xdigit:]]+|PF415_GUI_STAGE_FAIL stage=(register_or_metrics|window|wm_quit|click_timeout) code=[0-9]+|PF415_WIN64_D3D11_GUI_READY fl=b000|PF415_WIN64_REAL_LEFT_CLICK|PF415_WIN64_GUI_EXIT_OK present_count=[0-9]+)$/) {
          screen_count++; print marker415 > screenapp; fflush(screenapp)
          print "PF415_LIVE_APP_LOG: " marker415; fflush()
          if (marker415=="PF415_WIN64_D3D11_GUI_READY fl=b000") { print "PF415_LIVE_SYNTHETIC_PRESENT_READY"; fflush() }
        }
'''
guest=one(guest,'{ line=substr($0,1,1023) "\\n"\n','{ line=substr($0,1,1023) "\\n"\n'+marker_logic)
(d/'marker-logic415.awk').write_text('{'+marker_logic+'}\n')
guest=one(guest,'  wait "$collector"\n  pf353_fixture_report\n',
'''  wait "$collector"
  if test -f "$capture/screenapp"; then sed 's/^/PF415_APP_LOG: /' "$capture/screenapp"; fi
  pf353_fixture_report
''')

assert 'xwd -root' not in guest and '/pf326-live-probe <' not in guest
assert guest.count('echo PF355_DIRECT_SOURCE_UNMOUNTED')==1
assert guest.count('PF315_GUEST_PROCESS_EXIT=%s')==1
assert guest.index('PF315_GUEST_PROCESS_EXIT=%s')<guest.index('wait "$screen_pid"')
assert guest.count('run_wine /github/home/wine-wow64/bin/wineserver -w >/dev/null 2>&1')==1
assert guest.count('echo PF309_GAME_FILES_VERIFIED')==0
assert outer.count('echo PF309_GAME_FILES_VERIFIED')==1
(d/'init').write_text(outer)
(d/'init-guest').write_text(guest)
