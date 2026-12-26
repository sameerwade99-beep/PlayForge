#!/usr/bin/env python3
"""Experiment-only overlay on exact approved PF416 production delta. Do not install this in app."""
import hashlib,pathlib,sys
d=pathlib.Path(sys.argv[1])
def exact(n,size,sha):
 b=(d/n).read_bytes();assert len(b)==size and hashlib.sha256(b).hexdigest()==sha,n
 return b.decode()
def one(t,a,b):
 assert t.count(a)==1,a[:80]
 return t.replace(a,b)
outer=exact("init-original418",5430,"ae9acbf64aabdad9db64986adc8d6713730be8c392de510f95ac1d8a71f4381a")
guest=exact("init-guest-original418",19606,"827e36f0fe6f26d5789c2b44af81d49f7da9ad7a130c6a68cd84a7aa399fd496")
outer=one(outer,"for screen_asset in pf416-capture pf416-launch; do","for screen_asset in pf416-capture pf416-launch pf418-shm-deny; do")
guest=one(guest,'    echo PF416_GUEST_SCREEN_PARENT_FDS_CLOSED\n',
'''    # Test only: root identifies the one live UID1001 screen SHM segment, no pixel reads.
    screen_shmid=$(awk '$1==0 && $4==3686400 && $7>=2 && $8==1001 && $9==1001 {n++;x=$2} END{if(n==1) print x;else exit 1}' /proc/sysvipc/shm) || screen_fail
    case "$screen_shmid" in ''|*[!0-9]*) screen_fail;; esac
    setpriv --reuid=1000 --regid=1000 --clear-groups --no-new-privs /pf418-shm-deny "$screen_shmid" || screen_fail
    awk -v sid="$screen_shmid" '$2==sid && $4==3686400 && $7>=2 && $8==1001 && $9==1001 {ok=1} END{exit(ok?0:1)}' /proc/sysvipc/shm || screen_fail
    echo PF418_ROOT_LIVE_SEGMENT_PERMISSION_NEGATIVE_VERIFIED
    echo PF416_GUEST_SCREEN_PARENT_FDS_CLOSED
''')
guest=one(guest,'  if test "$screen_rc" -eq 0; then\n    echo PF416_GUEST_SCREEN_STREAM_CLEAN\n',
'''  if test "$screen_rc" -eq 0; then
    if awk -v sid="$screen_shmid" '$2==sid {found=1} END{exit(found?1:0)}' /proc/sysvipc/shm; then
      echo PF418_ROOT_SHM_ID_GONE
    else
      screen_rc=18
    fi
  fi
  if test "$screen_rc" -eq 0; then
    echo PF416_GUEST_SCREEN_STREAM_CLEAN
''')
assert guest.count("PF315_GUEST_PROCESS_EXIT=%s")==1
assert guest.index("PF315_GUEST_PROCESS_EXIT=%s")<guest.index("screen_wait=0")
assert guest.count("echo PF355_DIRECT_SOURCE_UNMOUNTED")==2
(d/"init").write_text(outer);(d/"init-guest").write_text(guest)
