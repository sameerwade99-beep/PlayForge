import json,pathlib,re,statistics,sys
d=pathlib.Path(sys.argv[1])/'evidence'
g=(d/'guest.log').read_text()
for x in ('PF418_WINE_UID_SHM_ATTACH_DENIED errno=13','PF418_ROOT_LIVE_SEGMENT_PERMISSION_NEGATIVE_VERIFIED','PF418_SHM_DETACHED_AND_REMOVED','PF418_ROOT_SHM_ID_GONE'):
 assert g.splitlines().count(x)==1,x
assert re.search(r'^PF418_SHM_READY version=\d+\.\d+ size=3686400 mode=0600 owner=1001 marked=1$',g,re.M)
assert re.search(r'^PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK sha256=[0-9a-f]{64}$',g,re.M)
m=re.findall(r'^PF420_CAPTURE_PACING frames=(\d+) min_start_gap_ns=(\d+) backend=shm scalar_sha=1$',g,re.M)
assert len(m)==1 and int(m[0][1])>=50000000,m
assert 'PF418_CAPTURE_SAMPLE' not in g
def stats(n):
 j=json.loads((d/n).read_text())
 f=j['frames']
 assert len(f)>10 and all(x['seq']==i+1 for i,x in enumerate(f))
 q=[(b['verified_ns']-a['verified_ns'])/1e6 for a,b in zip(f,f[1:]) if a['tag']==b['tag']=='green']
 assert len(q)>10 and min(q)>0
 return dict(frames=len(f),green_adjacent_gaps=len(q),median_gap_ms=statistics.median(q),p95_gap_ms=sorted(q)[min(len(q)-1,(95*len(q)+99)//100-1)],visible_transport_fps=j['visible_transport_fps'])
prior=stats('pf419-prior-frames.json'); now=stats('frames.json')
assert now['frames']==int(m[0][0])
r={'prior_mixed_hash_fixed_sleep':prior,'current_scalar_deadline':now,'minimum_capture_start_gap_ns':int(m[0][1]),'median_gap_reduction':1-now['median_gap_ms']/prior['median_gap_ms'],'scope':'Separate hosted runs, not controlled pacing-only A/B; host transport intervals only.'}
(d/'production420-result.json').write_text(json.dumps(r,indent=2)+'\n')
print('PF420_SECURE_SHM_SCALAR_PACING_AND_TERMINAL_PROOF_PASS',json.dumps(r))
