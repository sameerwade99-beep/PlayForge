#!/usr/bin/env python3
"""Same secure XShm path, alternating exact SHA256 implementations; host-only measured proof."""
import json,pathlib,re,statistics,math,sys
d=pathlib.Path(sys.argv[1]);serial=(d/"evidence/guest.log").read_text(errors="replace").splitlines()
rows=json.loads((d/"evidence/frames.json").read_text())["frames"]
pattern=re.compile(r"PF419_HASH_SAMPLE seq=([0-9]+) backend=(scalar|crypto) capture_us=([0-9]+) delta_us=([0-9]+) hash_us=([0-9]+) header_us=([0-9]+) send_us=([0-9]+) ack_us=([0-9]+) total_us=([0-9]+)")
samples={}
fields=("capture","delta","hash","header","send","ack","total")
for line in serial:
    m=pattern.fullmatch(line)
    if not m:continue
    seq=int(m[1]);assert seq not in samples and seq<=512
    assert m[2]==("scalar" if seq%2 else "crypto")
    v=dict(zip(fields,map(int,m.groups()[2:])))
    assert v["capture"]>0 and v["hash"]>0 and v["total"]>=sum(v[k] for k in fields[:-1])
    assert v["total"]-sum(v[k] for k in fields[:-1])<=5
    samples[seq]=v
assert len(rows)==len(samples) and set(samples)=={r["seq"] for r in rows}
pairs=[];dynamic=0
for a,b in zip(rows,rows[1:]):
    if a["seq"]%2==1 and b["seq"]==a["seq"]+1 and a["tag"]==b["tag"]=="green":
        pairs.append((a["seq"],b["seq"]));dynamic+=a["sha256"]!=b["sha256"]
assert len(pairs)>=8 and dynamic>=4,(len(pairs),dynamic)
def stats(values):
    x=sorted(values);return {"median_us":statistics.median(x),"p95_us":x[math.ceil(len(x)*.95)-1]}
metrics={f:{"scalar":stats(samples[p[0]][f] for p in pairs),"crypto":stats(samples[p[1]][f] for p in pairs)} for f in fields}
old=metrics["hash"]["scalar"];new=metrics["hash"]["crypto"]
gain=1-new["median_us"]/old["median_us"]
material=gain>=.15 and new["p95_us"]<=1.1*old["p95_us"]
expected=(d/"evidence/libcrypto-root.sha256").read_text().split()[0]
assert re.fullmatch("[0-9a-f]{64}",expected)
for marker in ("PF419_LIBCRYPTO_PACKAGE=3.0.20-1~deb12u2","PF419_LIBCRYPTO_FILE_SHA="+expected,"PF419_LIBCRYPTO_READY version_num=30000140 provider=default config=off","PF419_SHA_EMPTY_ABC_BOUNDARY_UNALIGNED_EXACT_PASS cases=15","PF419_SHA_FULL_STABLE_RGB_EXACT_PASS","PF418_ROOT_LIVE_SEGMENT_PERMISSION_NEGATIVE_VERIFIED","PF418_SHM_DETACHED_AND_REMOVED","PF418_ROOT_SHM_ID_GONE"):
    assert serial.count(marker)==1,marker
assert any(re.fullmatch(r"PF418_WINE_UID_SHM_ATTACH_DENIED errno=(1|13)",l) for l in serial)
assert any(re.fullmatch(r"PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK sha256=[0-9a-f]{64}",l) for l in serial)
byseq={r["seq"]:r for r in rows}
gap_pairs=[p for p in pairs if p[0]>1 and byseq[p[0]-1]["tag"]=="green"];assert len(gap_pairs)>=7
def gap_summary(side):
    x=[(byseq[p[side]]["verified_ns"]-byseq[p[side]-1]["verified_ns"])//1000 for p in gap_pairs]
    assert min(x)>0
    return stats(x)
visible=[r for r in rows if r["tag"] in ("blue","green")]
result={"pairs":len(pairs),"different_hash_adjacent_pairs":dynamic,"paired_sequences":pairs,"metrics":metrics,"monotonic_delivery_gap_pairs":len(gap_pairs),"monotonic_delivery_gaps":{"scalar":gap_summary(0),"crypto":gap_summary(1)},"authenticated_visible_frames":len(visible),"authenticated_visible_unique":len({r["sha256"] for r in visible}),"hash_median_reduction":gain,"material_gain":material,"material_rule":"hash median reduction >=15% and p95 <=110% of scalar","scope":"Same CPU-host actual Wine D3D11 benchmark, alternating exact full-frame SHA256 with XShm capture fixed for all frames and same 50ms sleep. Host verified frames, not physical Surface/game/Android FPS."}
(d/"evidence/hash-ab-result.json").write_text(json.dumps(result,indent=2)+"\n")
print("PF419_HASH_AB_PAIRED_VALIDATED pairs=%d dynamic_pairs=%d scalar_median_us=%.1f crypto_median_us=%.1f scalar_p95_us=%d crypto_p95_us=%d reduction=%.4f"%(len(pairs),dynamic,old["median_us"],new["median_us"],old["p95_us"],new["p95_us"],gain))
print("PF419_MONOTONIC_DELIVERY_GAPS pairs=%d scalar_median_us=%.1f crypto_median_us=%.1f scalar_p95_us=%d crypto_p95_us=%d"%(len(gap_pairs),gap_summary(0)["median_us"],gap_summary(1)["median_us"],gap_summary(0)["p95_us"],gap_summary(1)["p95_us"]))
print("PF419_HASH_MATERIAL_GAIN" if material else "PF419_HASH_NO_MATERIAL_GAIN")
