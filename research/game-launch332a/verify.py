"""Compare fixed workload metrics. Never equate runner timing with device/game FPS."""
import hashlib,json,re,statistics,sys
from pathlib import Path
root=Path(sys.argv[1])
groups={"nehalem-t2":("Nehalem,-vmx",2),"nehalem-t4":("Nehalem,-vmx",4),"nehalem-t8":("Nehalem,-vmx",8),"haswell-t2":("Haswell-noTSX,-vmx",2)}
cases=[(f"{group}-{repeat}",model,threads,group) for group,(model,threads) in groups.items() for repeat in ("a","b")]
results={}
for case,model,threads,group in cases:
    tcg="multi"
    name="perf-"+case
    try:
        def read(suffix):return (root/(name+suffix)).read_text(errors="replace")
        assert read("-qemu-exit.txt").strip()=="0","QEMU failure"
        log=read(".log").replace("\r","")
        assert "PF315_GUEST_PROCESS_EXIT=0" in log and "PF315_GUEST_SESSION_COMPLETE" in log,"guest failure"
        assert f"PF323_GUEST_GODOT_CLIENT_POLICY=llvmpipe,threads={threads},resolution=640x360,audio=Dummy" in log,"worker policy"
        assert "PF322_GUEST_LAUNCH_PROFILE=godot-gl-compatibility" in log,"renderer policy"
        assert re.search(r"OpenGL API .*Compatibility .*llvmpipe",log),"actual renderer"
        flags="avx:1,avx2:1" if group=="haswell-t2" else "avx:0,avx2:0"
        assert f"PF327_GUEST_CPU_FLAGS={flags}" in log,"CPU feature mismatch"
        assert read("-shader.txt").strip()=="PF322_GODOT_4_6_1_GL_SHADER_PIXELS_OK=16/16","shader readback"
        m=re.fullmatch(r"first_us=(\d+) bench_us=(\d+) frames=120 width=(\d+) height=(\d+)",read("-benchmark.txt").strip())
        assert m,"missing independent workload file"
        first,bench,w,h=map(int,m.groups())
        assert first>0 and bench>0 and w>=96 and h>=96,"invalid workload"
        policy=read("-policy.txt").strip()
        assert policy==f"model={model} threads={threads} vcpu=8 ram_mib=3072 accel=tcg,thread={tcg} resolution=640x360",policy
        clock=json.loads(read(".clock.json"))
        elapsed=clock["first_green_us"]-clock["exec_begin_us"]
        assert 0<elapsed<clock["wall_us"],"missing observed green"
        host_bench_end=clock["benchmark_done_us"]-clock["exec_begin_us"]
        assert 0<host_bench_end<=clock["wall_us"],"missing buffered benchmark trace"
        results[case]={"status":"PASS","tcg":tcg,"group":group,"model":model,"threads":threads,"host_exec_to_buffered_benchmark_trace_us":host_bench_end,"first_us":first,"benchmark_us":bench,"frames":120,"width":w,"height":h,"host_launch_to_sampled_green_us":elapsed,"wall_us":clock["wall_us"]}
    except (AssertionError,KeyError,ValueError,OSError) as e:
        results[case]={"status":"FAIL","reason":str(e)}
    print(f"PF332A_CASE={case} "+json.dumps(results[case],sort_keys=True))
passed=[v for v in results.values() if v["status"]=="PASS"]
if passed and len({(v["width"],v["height"]) for v in passed})!=1:
    print("PF332A_INCOMPARABLE_VIEWPORTS")
    (root/"performance.json").write_text(json.dumps(results,indent=2)+"\n")
    sys.exit(1)

# The two runs per group must use exactly the same boot. CPU-only changes
# must use the exact same t2 boot, and the thread variants may differ only
# in the declared worker count. Input archive/configuration is checked
# after every run by proof.sh.
pins={}
for case,model,threads,group in cases:
    lines=(root/("perf-"+case+"-boot.sha256")).read_text().splitlines()
    assert len(lines)==2
    pin=tuple(x.split()[0] for x in lines)
    assert all(re.fullmatch(r"[0-9a-f]{64}",x) for x in pin)
    if threads in pins: assert pins[threads]==pin,case
    pins[threads]=pin
assert len(set(pins.values()))==3
base=(root/"variant-t2-init-guest").read_text()
for threads in (4,8):
    s=(root/f"variant-t{threads}-init-guest").read_text()
    assert base.count("LP_NUM_THREADS=2")==1
    assert base.count("llvmpipe,threads=2,resolution=640x360,audio=Dummy")==1
    assert s==base.replace("LP_NUM_THREADS=2",f"LP_NUM_THREADS={threads}").replace("llvmpipe,threads=2,resolution=640x360,audio=Dummy",f"llvmpipe,threads={threads},resolution=640x360,audio=Dummy")
(root/"performance.json").write_text(json.dumps(results,indent=2)+"\n")
assert len(passed)==len(cases),"Incomplete matrix; no candidate promotion"
metrics=("benchmark_us","host_launch_to_sampled_green_us","wall_us")
def values(group,key): return [v[key] for v in passed if v["group"]==group]
def median(group,key):return statistics.median(values(group,key))
def drift(group,key):
    x=values(group,key)
    return round(max(x)/min(x),3)
summary={}
baseline="nehalem-t2"
for group in groups:
    summary[group]={}
    for key in metrics:
        a,b=median(baseline,key),median(group,key)
        summary[group][key]={"baseline_median_us":a,"candidate_median_us":b,"speedup":round(a/b,3),"repeat_ratio":drift(group,key)}
eligible=[]
for group,data in summary.items():
    if group==baseline: continue
    if (data["benchmark_us"]["speedup"]>=1.15 and data["wall_us"]["speedup"]>=1.10
        and data["host_launch_to_sampled_green_us"]["speedup"]>=0.95
        and all(data[k]["repeat_ratio"]<=1.25 for k in metrics)
        and all(summary[baseline][k]["repeat_ratio"]<=1.25 for k in metrics)):
        eligible.append(group)
recommendation=max(eligible,key=lambda g:summary[g]["wall_us"]["speedup"]) if eligible else baseline
report={"groups":summary,"recommendation":recommendation,"scope":"ARM64 CI fixed 120-frame workload; candidate screening only; no Android FPS or permission to promote"}
(root/"comparison.json").write_text(json.dumps(report,indent=2)+"\n")
print("PF332A_MTTCG_TUNING_COMPARISON="+json.dumps(report,sort_keys=True))
print("PF332A_FIXED_WORKLOAD_MATRIX_COMPLETE (ARM64 CI, not Android game FPS)")
