"""Compare fixed workload metrics. Never equate runner timing with device/game FPS."""
import json,re,sys
from pathlib import Path
root=Path(sys.argv[1])
cases=[("nehalem-t2","Nehalem,-vmx",2),("nehalem-t8","Nehalem,-vmx",8),("haswell-t2","Haswell-noTSX,-vmx",2),("haswell-t8","Haswell-noTSX,-vmx",8)]
results={}
for case,model,threads in cases:
    name="perf-"+case
    try:
        def read(suffix):return (root/(name+suffix)).read_text(errors="replace")
        assert read("-qemu-exit.txt").strip()=="0","QEMU failure"
        log=read(".log").replace("\r","")
        assert "PF315_GUEST_PROCESS_EXIT=0" in log and "PF315_GUEST_SESSION_COMPLETE" in log,"guest failure"
        assert f"PF323_GUEST_GODOT_CLIENT_POLICY=llvmpipe,threads={threads},resolution=640x360,audio=Dummy" in log,"worker policy"
        assert "PF322_GUEST_LAUNCH_PROFILE=godot-gl-compatibility" in log,"renderer policy"
        assert re.search(r"OpenGL API .*Compatibility .*llvmpipe",log),"actual renderer"
        flags="avx:1,avx2:1" if case.startswith("haswell") else "avx:0,avx2:0"
        assert f"PF327_GUEST_CPU_FLAGS={flags}" in log,"CPU feature mismatch"
        assert read("-shader.txt").strip()=="PF322_GODOT_4_6_1_GL_SHADER_PIXELS_OK=16/16","shader readback"
        m=re.fullmatch(r"first_us=(\d+) bench_us=(\d+) frames=120 width=(\d+) height=(\d+)",read("-benchmark.txt").strip())
        assert m,"missing independent workload file"
        first,bench,w,h=map(int,m.groups())
        assert first>0 and bench>0 and w>=96 and h>=96,"invalid workload"
        policy=read("-policy.txt").strip()
        assert policy==f"model={model} threads={threads} vcpu=8 ram_mib=3072 accel=tcg,thread=single resolution=640x360",policy
        clock=json.loads(read(".clock.json"))
        elapsed=clock["first_green_us"]-clock["exec_begin_us"]
        assert 0<elapsed<clock["wall_us"],"missing observed green"
        results[case]={"status":"PASS","first_us":first,"benchmark_us":bench,"frames":120,"width":w,"height":h,"host_launch_to_sampled_green_us":elapsed,"wall_us":clock["wall_us"]}
    except (AssertionError,KeyError,ValueError,OSError) as e:
        results[case]={"status":"FAIL","reason":str(e)}
    print(f"PF327A_CASE={case} "+json.dumps(results[case],sort_keys=True))
passed=[v for v in results.values() if v["status"]=="PASS"]
if passed and len({(v["width"],v["height"]) for v in passed})!=1:
    print("PF327A_INCOMPARABLE_VIEWPORTS")
    (root/"performance.json").write_text(json.dumps(results,indent=2)+"\n")
    sys.exit(1)
if results["nehalem-t2"]["status"]=="PASS":
    baseline=results["nehalem-t2"]["benchmark_us"]
    for value in passed:value["speedup_vs_nehalem_t2"]=round(baseline/value["benchmark_us"],3)
(root/"performance.json").write_text(json.dumps(results,indent=2)+"\n")
assert len(passed)==4,"Incomplete matrix; compare only measured passing cases"
print("PF327A_FIXED_WORKLOAD_MATRIX_COMPLETE (ARM64 CI, not Android game performance)")
