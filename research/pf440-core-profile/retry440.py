#!/usr/bin/env python3
"""Retry only measurement observer startup; original PF440 PE unchanged."""
import pathlib,sys,hashlib
d=pathlib.Path(sys.argv[1])
p=d/'bootdelta/init-guest'
s=p.read_text()
assert hashlib.sha256(s.encode()).hexdigest()=='6e294f2fb92ba33f2e06086b30e1fb3a205620590c169f609cc489e85fc8b761'
a=s.index('  (\n    i=0\n    while test ! -f "$capture/profile440"')
b=s.index('  pf440_sampler=$!',a)
old=s[a:b]
new='''  (
    i=0
    while test "$i" -lt 120; do
      stamp=$(cut -d " " -f1 /proc/uptime)
      slot=$((i%20))
      awk -v t="$stamp" -v i="$i" '/^cpu[0-9]+ / {print "PF440_GUEST_CPU sample=" i " uptime=" t " " $0} /^procs_running / {print "PF440_GUEST_RUNNABLE sample=" i " " $2}' /proc/stat > "$capture/profile440.tmp"
      mv "$capture/profile440.tmp" "$capture/profile440.$slot"
      i=$((i+1)); sleep 1
    done
  ) </dev/null &
'''
s=s[:a]+new+s[b:]
a='  kill "$pf440_sampler" 2>/dev/null || :; wait "$pf440_sampler" || :\n'
assert s.count(a)==1
s=s.replace(a,a+'''  printf 'PF440_GUEST_EXIT_UPTIME=%s\\n' "$(cut -d " " -f1 /proc/uptime)"
  for profile in "$capture"/profile440.[0-9] "$capture"/profile440.[0-9][0-9]; do
    if test -f "$profile"; then cat "$profile"; fi
  done
''')
p.write_text(s)
