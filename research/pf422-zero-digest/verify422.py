import json,pathlib,re,statistics,sys
d=pathlib.Path(sys.argv[1])/'evidence'
g=(d/'guest.log').read_text()
for x in ('PF418_WINE_UID_SHM_ATTACH_DENIED errno=13','PF418_ROOT_LIVE_SEGMENT_PERMISSION_NEGATIVE_VERIFIED','PF418_SHM_DETACHED_AND_REMOVED','PF418_ROOT_SHM_ID_GONE'):
 assert g.splitlines().count(x)==1,x
assert re.search(r'^PF418_SHM_READY version=\d+\.\d+ size=3686400 mode=0600 owner=1001 marked=1$',g,re.M)
assert re.search(r'^PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK sha256=[0-9a-f]{64}$',g,re.M)
m=re.findall(r'^PF420_CAPTURE_PACING frames=(\d+) min_start_gap_ns=(\d+) backend=shm scalar_sha=1$',g,re.M)
assert len(m)==1 and int(m[0][1])>=50000000,m
f=json.loads((d/'frames.json').read_text())['frames']
assert len(f)==int(m[0][0]) and all(x['seq']==i+1 for i,x in enumerate(f))
zero=[x for i,x in enumerate(f) if x['kind']==1 and x['payload']==0 and x['tiles']==0 and i>0 and x['sha256']==f[i-1]['sha256']]
assert len(zero)>=8 and len([x for x in f if x['kind']==1 and x['payload']>0])>=5
counts=re.findall(r'^PF422_ZERO_DIGEST_COUNTS eligible=(\d+) reused=(\d+) fresh=(\d+)$',g,re.M)
assert len(counts)==1
eligible,reused,fresh=map(int,counts[0]);assert eligible==len(zero) and reused==(eligible-4)//2 and fresh+reused==len(f)
pairs=[tuple(map(int,x)) for x in re.findall(r'^PF422_STATIC_PAIR seq=(\d+) sha_us=(\d+) reuse_ns=(\d+)$',g,re.M)]
actual=[tuple(map(int,x)) for x in re.findall(r'^PF422_STATIC_ACTUAL seq=(\d+) reuse=(0|1) digest_ns=(\d+)$',g,re.M)]
assert [x[0] for x in pairs]==[x['seq'] for x in zero[:4]]
assert [x[0] for x in actual]==[x['seq'] for x in zero[4:64]]
assert all(x[1]==(i%2) for i,x in enumerate(actual))
sha=[x[2]/1e6 for x in actual if x[1]==0];reuse=[x[2]/1e6 for x in actual if x[1]==1]
assert len(sha)>=2 and len(reuse)>=2
r=dict(total=len(f),eligible=eligible,reused=reused,fresh=fresh,eligible_fraction=eligible/len(f),paired_full_sha_ms=statistics.median(x[1]/1000 for x in pairs),paired_digest_copy_ms=statistics.median(x[2]/1e6 for x in pairs),actual_static_full_sha_ns=statistics.median(sha)*1e6,actual_static_reused_ns=statistics.median(reuse)*1e6,minimum_capture_start_gap_ns=int(m[0][1]),scope='exact static frames only; initial paired same-pixel check plus alternating actual static eligible cases. Dynamic and keyframes fresh. No game, physical display, or tablet FPS.')
(d/'zero422-result.json').write_text(json.dumps(r,indent=2)+'\n')
print('PF422_ZERO_DIGEST_EXACT_ACTUAL_PROOF_PASS',json.dumps(r))
