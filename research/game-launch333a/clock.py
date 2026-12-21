"""Bounded monotonic host timestamps for trusted markers, QEMU output preserved."""
import json,subprocess,sys,time,resource
from pathlib import Path
log,metrics,*cmd=sys.argv[1:]
start=time.monotonic_ns()
events={}
p=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
try:
    with open(log,"wb") as out:
        for raw in p.stdout:
            out.write(raw)
            line=raw.decode("utf-8",errors="replace").strip()
            now=(time.monotonic_ns()-start)//1000
            if line=="PF315_GUEST_EXEC_BEGIN":events.setdefault("exec_begin_us",now)
            if line.startswith("PF324_GUEST_X11_OBSERVATION="):
                import re
                m=re.search(r" green=(\d+) red=(\d+) ",line)
                if m and int(m[1])>100:events.setdefault("first_green_us",now)
            if line.endswith("PF327_GODOT_BENCHMARK_DONE frames=120"):events.setdefault("benchmark_done_us",now)
            if line.startswith("PF315_GUEST_PROCESS_EXIT="):events.setdefault("process_exit_us",now)
    rc=p.wait()
finally:
    if p.poll() is None:p.kill();p.wait()
    events["wall_us"]=(time.monotonic_ns()-start)//1000
    events["host_peak_child_rss_kib"]=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    Path(metrics).write_text(json.dumps(events,sort_keys=True)+"\n")
sys.exit(rc)
