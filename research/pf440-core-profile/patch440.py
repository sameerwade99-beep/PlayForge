#!/usr/bin/env python3
"""Research-only same-profile CPU observation. No production changes."""
import pathlib,sys,hashlib
d=pathlib.Path(sys.argv[1])
def rep(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
p=pathlib.Path('research/pf438-private-user-production/win64_user438.c')
s=p.read_text()
s=rep(s,'uint64_t samples[SAMPLE_CAP],sum_us=0;','uint64_t samples[SAMPLE_CAP],sum_us=0,submit_ticks=0,present_ticks=0,event_ticks=0;')
s=rep(s,'        hr=IDXGISwapChain_Present(swap,0,0);','        uint64_t before_present; if(!stamp(&before_present)){failure=30;goto cleanup;}\n        hr=IDXGISwapChain_Present(swap,0,0);')
s=rep(s,'samples[count++]=us;sum_us+=us;','submit_ticks+=before_present-frame_begin;present_ticks+=wait_start-before_present;event_ticks+=frame_end-wait_start; samples[count++]=us;sum_us+=us;')
s=rep(s,'    printf("PF417_BENCHMARK_PASS schema=1', '    printf("PF440_QPC_STAGES n=%u submit_us=%llu present_us=%llu event_wait_us=%llu\\n",count,(unsigned long long)microseconds(submit_ticks),(unsigned long long)microseconds(present_ticks),(unsigned long long)microseconds(event_ticks));fflush(stdout);\n    printf("PF417_BENCHMARK_PASS schema=1')
if sys.argv[2]=='pe':(d/'win64-profile440.c').write_text(s)
if sys.argv[2]=='pe':sys.exit(0)
s=(d/'bootdelta/init-guest').read_text()
assert hashlib.sha256(s.encode()).hexdigest()=='dd8e08cc87fe6ce782832b2c961776c35b7868eb8499b5451a0ce78b1c6665c3'
s=rep(s,'-v game_diag="$pf353_fixture"','-v game_diag="$pf353_fixture" -v profile_trigger="$capture/profile440"')
s=rep(s,'{ line=substr($0,1,1023) "\\n"','{ profile_line=$0; sub(/\\r$/,"",profile_line); if(profile_line=="PF417_BENCH_MEASURE_BEGIN") {print "PF440_MEASURE_BEGIN"; fflush(); print "1" > profile_trigger; close(profile_trigger)}\n        line=substr($0,1,1023) "\\n"')
s=rep(s,'  echo PF416_SELECTED_WINE_EXEC_READY\n  if run_wine','''  echo PF416_SELECTED_WINE_EXEC_READY
  (
    i=0
    while test ! -f "$capture/profile440" && test "$i" -lt 120; do sleep 1; i=$((i+1)); done
    if test -f "$capture/profile440"; then
      i=0
      while test "$i" -lt 13; do
        stamp=$(cut -d " " -f1 /proc/uptime)
        awk -v t="$stamp" -v i="$i" '/^cpu[0-9]+ / {print "PF440_GUEST_CPU sample=" i " uptime=" t " " $0} /^procs_running / {print "PF440_GUEST_RUNNABLE sample=" i " " $2}' /proc/stat
        i=$((i+1)); sleep 1
      done
    fi
  ) </dev/null &
  pf440_sampler=$!
  if run_wine''')
s=rep(s,'  exec 3<&-\n  printf', '  kill "$pf440_sampler" 2>/dev/null || :; wait "$pf440_sampler" || :\n  exec 3<&-\n  printf')
(d/'bootdelta/init-guest').write_text(s)

# exact host observer, read only and isolated to authenticated child
h=pathlib.Path('research/pf436-keyboard-host/host436.py').read_text()
h=rep(h,'import sys,os,socket,struct,subprocess,time,hashlib,pathlib,json,re','import sys,os,socket,struct,subprocess,time,hashlib,pathlib,json,re,threading\nfrom profile440 import sample')
h=rep(h,'d=pathlib.Path(sys.argv[1]);cmd=sys.argv[2:]','d=pathlib.Path(sys.argv[1]);cmd=sys.argv[2:]; profile_stop=threading.Event(); profile_thread=None')
h=rep(h,'            mtr[\'ack_write_ns\']=','            if op==3 and key_index==len(input_codes) and profile_thread is None:\n                profile_thread=threading.Thread(target=sample,args=(child.pid,log,d/"evidence/host-threads440.json",profile_stop),daemon=True);profile_thread.start()\n            mtr[\'ack_write_ns\']=')
h=rep(h,'finally:\n    if c:c.close()','finally:\n    profile_stop.set()\n    if profile_thread:profile_thread.join(timeout=3)\n    if c:c.close()')
h=h.replace('pathlib.Path(__file__).resolve().parent.parent', '(pathlib.Path.cwd()/"research")')
(d/'host440.py').write_text(h)
