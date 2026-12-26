#!/usr/bin/env python3
"""Same-session paired real X11 capture A/B; no tablet/game/display FPS inference."""
import json,pathlib,re,statistics,math,sys
d=pathlib.Path(sys.argv[1]);serial=(d/"evidence/guest.log").read_text(errors="replace").splitlines()
rows=json.loads((d/"evidence/frames.json").read_text())["frames"]
pattern=re.compile(r"PF418_CAPTURE_SAMPLE seq=([0-9]+) backend=(plain|shm) capture_us=([0-9]+) hash_delta_us=([0-9]+) send_us=([0-9]+) ack_us=([0-9]+) total_us=([0-9]+)")
samples={}
for line in serial:
    m=pattern.fullmatch(line)
    if not m:continue
    seq=int(m[1]);assert seq not in samples and seq<=512
    backend=m[2];assert backend==("plain" if seq%2 else "shm")
    v=dict(zip(("capture","hash_delta","send","ack","total"),map(int,m.groups()[2:])))
    assert v["capture"]>0 and v["total"]>=sum(v[k] for k in ("capture","hash_delta","send","ack"))
    assert v["total"]-sum(v[k] for k in ("capture","hash_delta","send","ack"))<=3
    samples[seq]=v
assert len(rows)==len(samples) and set(samples)=={r["seq"] for r in rows}
pairs=[];dynamic=0
for a,b in zip(rows,rows[1:]):
    if a["seq"]%2==1 and b["seq"]==a["seq"]+1 and a["tag"]==b["tag"]=="green":
        pairs.append((a["seq"],b["seq"]));dynamic+=a["sha256"]!=b["sha256"]
assert len(pairs)>=8 and dynamic>=4,(len(pairs),dynamic)
def summary(field,side):
    x=sorted(samples[p[side]][field] for p in pairs)
    return {"median_us":statistics.median(x),"p95_us":x[math.ceil(len(x)*.95)-1]}
metrics={f:{"plain":summary(f,0),"shm":summary(f,1)} for f in ("capture","hash_delta","send","ack","total")}
plain=metrics["capture"]["plain"];shm=metrics["capture"]["shm"]
gain=1-shm["median_us"]/plain["median_us"]
material=gain>=.15 and shm["p95_us"]<=1.1*plain["p95_us"]
assert serial.count("PF418_ROOT_LIVE_SEGMENT_PERMISSION_NEGATIVE_VERIFIED")==1
assert serial.count("PF418_SHM_DETACHED_AND_REMOVED")==1 and serial.count("PF418_ROOT_SHM_ID_GONE")==1
assert any(re.fullmatch(r"PF418_WINE_UID_SHM_ATTACH_DENIED errno=(1|13)",l) for l in serial)
assert any(re.fullmatch(r"PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK sha256=[0-9a-f]{64}",l) for l in serial)
# Host monotonic delivery gaps include preceding ACK, fixed sleep, acquisition, hash and receive.
# Restrict to pairs whose predecessors are also green, so no blue→green transition is timed.
byseq={r["seq"]:r for r in rows}
gap_pairs=[p for p in pairs if p[0]>1 and byseq[p[0]-1]["tag"]=="green"]
assert len(gap_pairs)>=7
def gap_summary(side):
    gaps=sorted((byseq[p[side]]["verified_ns"]-byseq[p[side]-1]["verified_ns"])//1000 for p in gap_pairs)
    assert min(gaps)>0
    return {"median_us":statistics.median(gaps),"p95_us":gaps[math.ceil(len(gaps)*.95)-1]}
visible=[r for r in rows if r["tag"] in ("blue","green")]
result={"pairs":len(pairs),"different_hash_adjacent_pairs":dynamic,"paired_sequences":pairs,"metrics":metrics,"monotonic_delivery_gap_pairs":len(gap_pairs),"monotonic_delivery_gaps":{"plain":gap_summary(0),"shm":gap_summary(1)},"authenticated_visible_frames":len(visible),"authenticated_visible_unique":len({r["sha256"] for r in visible}),"capture_median_reduction":gain,"material_gain":material,"material_rule":"capture median reduction >=15% and p95 <=110% of baseline","scope":"Same CPU-host actual Wine D3D11 benchmark, alternating adjacent visible green frames, fixed 50ms sleep unchanged. Partial total excludes sleep and touch; separate host monotonic delivery gaps capture full intervals. Host verified frames, not physical Surface/game/Android FPS."}
(d/"evidence/ab-result.json").write_text(json.dumps(result,indent=2)+"\n")
print("PF418_CAPTURE_AB_PAIRED_VALIDATED pairs=%d dynamic_pairs=%d plain_median_us=%.1f shm_median_us=%.1f plain_p95_us=%d shm_p95_us=%d reduction=%.4f"%(len(pairs),dynamic,plain["median_us"],shm["median_us"],plain["p95_us"],shm["p95_us"],gain))
print("PF418_MONOTONIC_DELIVERY_GAPS pairs=%d plain_median_us=%.1f shm_median_us=%.1f plain_p95_us=%d shm_p95_us=%d"%(len(gap_pairs),gap_summary(0)["median_us"],gap_summary(1)["median_us"],gap_summary(0)["p95_us"],gap_summary(1)["p95_us"]))
print("PF418_AB_MATERIAL_GAIN" if material else "PF418_AB_NO_MATERIAL_GAIN")
