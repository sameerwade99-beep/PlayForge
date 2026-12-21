"""Compare fixed workload metrics. Never equate runner timing with device/game FPS."""
import hashlib,json,re,statistics,sys,shlex
from pathlib import Path
root=Path(sys.argv[1])
groups={"default":"tcg,thread=multi","cache128":"tcg,thread=multi,tb-size=128","cache256":"tcg,thread=multi,tb-size=256"}
cases=[(f"{group}-{rep}",group,accel) for group,accel in groups.items() for rep in ("a","b")]
results={}
for case,group,accel in cases:
    model="Nehalem,-vmx";threads=2
    name="perf-"+case
    try:
        def read(suffix):return (root/(name+suffix)).read_text(errors="replace")
        assert read("-qemu-exit.txt").strip()=="0","QEMU failure"
        log=read(".log").replace("\r","")
        assert "PF315_GUEST_PROCESS_EXIT=0" in log and "PF315_GUEST_SESSION_COMPLETE" in log,"guest failure"
        assert f"PF323_GUEST_GODOT_CLIENT_POLICY=llvmpipe,threads={threads},resolution=640x360,audio=Dummy" in log,"worker policy"
        assert "PF322_GUEST_LAUNCH_PROFILE=godot-gl-compatibility" in log,"renderer policy"
        assert re.search(r"OpenGL API .*Compatibility .*llvmpipe",log),"actual renderer"
        flags="avx:0,avx2:0"
        assert f"PF327_GUEST_CPU_FLAGS={flags}" in log,"CPU feature mismatch"
        assert read("-shader.txt").strip()=="PF322_GODOT_4_6_1_GL_SHADER_PIXELS_OK=16/16","shader readback"
        m=re.fullmatch(r"first_us=(\d+) bench_us=(\d+) frames=120 width=(\d+) height=(\d+)",read("-benchmark.txt").strip())
        assert m,"missing independent workload file"
        first,bench,w,h=map(int,m.groups())
        assert first>0 and bench>0 and w>=96 and h>=96,"invalid workload"
        policy=read("-policy.txt").strip()
        assert policy==f"model={model} threads={threads} vcpu=8 ram_mib=3072 accel={accel} resolution=640x360",policy
        command=shlex.split(read(".log.command.txt"))
        for option,value in (("-accel",accel),("-cpu",model),("-smp","8"),("-m","3072")):
            assert command.count(option)==1 and command[command.index(option)+1]==value,option
        clock=json.loads(read(".clock.json"))
        assert clock["host_peak_child_rss_kib"]>0,"missing host child RSS"
        elapsed=clock["first_green_us"]-clock["exec_begin_us"]
        assert 0<elapsed<clock["wall_us"],"missing observed green"
        host_bench_end=clock["benchmark_done_us"]-clock["exec_begin_us"]
        assert 0<host_bench_end<=clock["wall_us"],"missing buffered benchmark trace"
        results[case]={"status":"PASS","group":group,"accel":accel,"host_peak_child_rss_kib":clock["host_peak_child_rss_kib"],"host_exec_to_buffered_benchmark_trace_us":host_bench_end,"first_us":first,"benchmark_us":bench,"frames":120,"width":w,"height":h,"host_launch_to_sampled_green_us":elapsed,"wall_us":clock["wall_us"]}
    except (AssertionError,KeyError,ValueError,OSError) as e:
        results[case]={"status":"FAIL","reason":str(e)}
    print(f"PF333A_CASE={case} "+json.dumps(results[case],sort_keys=True))
passed=[v for v in results.values() if v["status"]=="PASS"]
if passed and len({(v["width"],v["height"]) for v in passed})!=1:
    print("PF333A_INCOMPARABLE_VIEWPORTS")
    (root/"performance.json").write_text(json.dumps(results,indent=2)+"\n")
    sys.exit(1)

# The guest boot and input archive are invariant across every cache choice.
pins=[]
for case,group,accel in cases:
    lines=(root/("perf-"+case+"-boot.sha256")).read_text().splitlines()
    assert len(lines)==2
    pins.append(tuple(x.split()[0] for x in lines))
assert len(set(pins))==1,"guest images differ between cases"
(root/"performance.json").write_text(json.dumps(results,indent=2)+"\n")
assert len(passed)==len(cases),"Incomplete matrix; no candidate promotion"
metrics=("benchmark_us","host_launch_to_sampled_green_us","wall_us","host_peak_child_rss_kib")
def values(group,key):return [v[key] for v in passed if v["group"]==group]
def median(group,key):return statistics.median(values(group,key))
def drift(group,key):
    x=values(group,key)
    return round(max(x)/min(x),3)
summary={}
for group in groups:
    summary[group]={}
    for key in metrics:
        a,b=median("default",key),median(group,key)
        summary[group][key]={"baseline_median":a,"candidate_median":b,"speedup":round(a/b,3),"repeat_ratio":drift(group,key)}
eligible=[]
for group,data in summary.items():
    if group=="default":continue
    # This stage targets startup as well as overall execution, not just the workload.
    if (data["host_launch_to_sampled_green_us"]["speedup"]>=1.10
        and data["wall_us"]["speedup"]>=1.10
        and data["benchmark_us"]["speedup"]>=0.95
        and data["host_peak_child_rss_kib"]["speedup"]>=0.80
        and all(data[k]["repeat_ratio"]<=1.25 and summary["default"][k]["repeat_ratio"]<=1.25 for k in metrics)):
        eligible.append(group)
recommendation=max(eligible,key=lambda g:summary[g]["wall_us"]["speedup"]) if eligible else "default"
report={"groups":summary,"recommendation":recommendation,"scope":"ARM64 CI fixed 120-frame workload and host child RSS; no Android game FPS, device memory or promotion claim"}
(root/"comparison.json").write_text(json.dumps(report,indent=2)+"\n")
print("PF333A_TCG_CACHE_COMPARISON="+json.dumps(report,sort_keys=True))
print("PF333A_FIXED_WORKLOAD_MATRIX_COMPLETE (ARM64 CI, not Android game FPS)")
