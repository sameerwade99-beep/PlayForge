#!/usr/bin/env python3
"""Validate the actual selected PE's bounded QPC benchmark report, never infer tablet or game FPS."""
import json,pathlib,re,sys
d=pathlib.Path(sys.argv[1]);lines=(d/"evidence/guest.log").read_text(errors="replace").splitlines()
prefix="PF318_APP_LOG: PF417_BENCHMARK_PASS "
found=[line[len(prefix):] for line in lines if line.startswith(prefix)]
assert len(found)==1,("bounded app benchmark marker count",len(found))
fields=("schema","completed","presents","elapsed_us","warmup_us","fps_x1000","min_us","p50_us","p95_us","max_us","mean_us","gpu_event","present_interval")
pattern=" ".join(k+r"=([0-9]{1,18})" for k in fields)
m=re.fullmatch(pattern,found[0]);assert m,found[0]
x=dict(zip(fields,map(int,m.groups())))
assert x["schema"]==1 and x["gpu_event"]==1 and x["present_interval"]==0
n=x["completed"];elapsed=x["elapsed_us"]
assert 0<n==x["presents"]<=4096
assert 12000000<=elapsed<=15000000 and 2000000<=x["warmup_us"]<=4000000
assert x["fps_x1000"]==(n*1000000000+elapsed//2)//elapsed
assert 0<x["min_us"]<=x["p50_us"]<=x["p95_us"]<=x["max_us"]<=elapsed
assert x["min_us"]<=x["mean_us"]<=x["max_us"]
assert x["mean_us"]*n<=elapsed+n//2
assert not any("PF417_BENCHMARK_FAIL " in line for line in lines)
assert lines.count("PF315_GUEST_PROCESS_EXIT=0")==1
assert lines.count("PF355_DIRECT_SOURCE_UNMOUNTED")==1
x["scope"]="Host CPU-emulated exact Wine D3D11 synthetic GPU-event completed workload + successful Present return, serialized. Measured phase only; not game or physical display FPS."
(d/"evidence/benchmark-result.json").write_text(json.dumps(x,indent=2)+"\n")
print("PF417_QPC_SUMMARY_ARITHMETIC_AND_PERCENTILES_PASS")
print("PF417_HOST_BENCHMARK_RESULT "+found[0])
