"""Compare fixed workload metrics. Never equate runner timing with device/game FPS."""
import hashlib,json,re,statistics,sys
from pathlib import Path
root=Path(sys.argv[1])
cases=[("single-a","single"),("multi-a","multi"),("multi-b","multi"),("single-b","single")]
results={}
for case,tcg in cases:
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
        assert policy==f"model={model} threads={threads} vcpu=8 ram_mib=3072 accel=tcg,thread={tcg} resolution=640x360",policy
        clock=json.loads(read(".clock.json"))
        elapsed=clock["first_green_us"]-clock["exec_begin_us"]
        assert 0<elapsed<clock["wall_us"],"missing observed green"
        host_bench_end=clock["benchmark_done_us"]-clock["exec_begin_us"]
        assert 0<host_bench_end<=clock["wall_us"],"missing buffered benchmark trace"
        results[case]={"status":"PASS","tcg":tcg,"host_exec_to_buffered_benchmark_trace_us":host_bench_end,"first_us":first,"benchmark_us":bench,"frames":120,"width":w,"height":h,"host_launch_to_sampled_green_us":elapsed,"wall_us":clock["wall_us"]}
    except (AssertionError,KeyError,ValueError,OSError) as e:
        results[case]={"status":"FAIL","reason":str(e)}
    print(f"PF331A_CASE={case} "+json.dumps(results[case],sort_keys=True))
passed=[v for v in results.values() if v["status"]=="PASS"]
if passed and len({(v["width"],v["height"]) for v in passed})!=1:
    print("PF331A_INCOMPARABLE_VIEWPORTS")
    (root/"performance.json").write_text(json.dumps(results,indent=2)+"\n")
    sys.exit(1)

# All four launches must use exactly the same guest initramfs and game input.
pins=[]
for case,_ in cases:
    lines=(root/("perf-"+case+"-boot.sha256")).read_text().splitlines()
    assert len(lines)==2
    pins.append(tuple(x.split()[0] for x in lines))
assert len(set(pins))==1,"guest images differ between cases"
(root/"performance.json").write_text(json.dumps(results,indent=2)+"\n")
assert len(passed)==4,"Incomplete matrix; do not promote a candidate"
def median(mode,key):return statistics.median(v[key] for v in passed if v["tcg"]==mode)
summary={}
for key in ("benchmark_us","host_exec_to_buffered_benchmark_trace_us","host_launch_to_sampled_green_us","wall_us"):
    a,b=median("single",key),median("multi",key)
    summary[key]={"single_median_us":a,"multi_median_us":b,"speedup":round(a/b,3)}
bench=summary["benchmark_us"]["speedup"]
host=summary["wall_us"]["speedup"]
startup=summary["host_launch_to_sampled_green_us"]["speedup"]
# Trace output can be buffered until shutdown; use total host wall time instead.
# Conservative candidate selection, not permission to promote to Android.
summary["recommendation"]="REVIEW_MULTI" if bench>=1.15 and host>=1.10 and startup>=0.90 else "KEEP_SINGLE"
(root/"comparison.json").write_text(json.dumps(summary,indent=2)+"\n")
print("PF331A_TCG_COMPARISON="+json.dumps(summary,sort_keys=True))
print("PF331A_FIXED_WORKLOAD_MATRIX_COMPLETE (ARM64 CI, not Android game FPS)")
