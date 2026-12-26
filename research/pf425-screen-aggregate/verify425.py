import json,pathlib,re,sys
d=pathlib.Path(sys.argv[1])/'evidence'
g=(d/'guest.log').read_text()
for x in ('PF418_WINE_UID_SHM_ATTACH_DENIED errno=13','PF418_ROOT_LIVE_SEGMENT_PERMISSION_NEGATIVE_VERIFIED','PF418_SHM_DETACHED_AND_REMOVED','PF418_ROOT_SHM_ID_GONE'):
 assert g.splitlines().count(x)==1,x
assert re.search(r'^PF418_SHM_READY version=\d+\.\d+ size=3686400 mode=0600 owner=1001 marked=1$',g,re.M)
assert re.search(r'^PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK sha256=[0-9a-f]{64}$',g,re.M)
m=re.findall(r'^PF420_CAPTURE_PACING frames=(\d+) min_start_gap_ns=(\d+) backend=shm scalar_sha=1$',g,re.M)
assert len(m)==1 and int(m[0][1])>=50000000,m
f=json.loads((d/'frames.json').read_text())['frames']
n=len(f);assert n==int(m[0][0]) and all(x['seq']==i+1 for i,x in enumerate(f))
zero=[x for i,x in enumerate(f) if x['kind']==1 and x['payload']==0 and x['tiles']==0 and i>0 and x['sha256']==f[i-1]['sha256']]
key=[x for x in f if x['kind']==0]
dynamic=[x for x in f if x['kind']==1 and x['payload']>0]
assert len(zero)>=1 and len(key)>=1 and len(dynamic)>=5 and len(zero)+len(key)+len(dynamic)==n
c=re.findall(r'^PF425_SHA_FRAME_COUNTS fresh=(\d+) reused_zero=(\d+) key=(\d+) dynamic=(\d+)$',g,re.M)
assert len(c)==1 and tuple(map(int,c[0]))==(len(key)+len(dynamic),len(zero),len(key),len(dynamic))
bins=[0]*6
for x in dynamic:
 y=x['first_dirty'];assert isinstance(y,int) and 0<=y<720
 bins[0 if y==0 else 1 if y<64 else 2 if y<128 else 3 if y<256 else 4 if y<512 else 5]+=1
q=re.findall(r'^PF425_DIRTY_ROWS row0=(\d+) row1_63=(\d+) row64_127=(\d+) row128_255=(\d+) row256_511=(\d+) row512_719=(\d+)$',g,re.M)
assert len(q)==1 and list(map(int,q[0]))==bins
s=re.findall(r'^PF425_STAGE (capture|compare|hash|hash_fresh|hash_reuse|send|ack|pace) n=(\d+) sum_ns=(\d+) min_ns=(\d+) max_ns=(\d+)$',g,re.M)
assert len(s)==8 and len({a[0] for a in s})==8
stages={}
for name,count,total,low,high in s:
 count,total,low,high=map(int,(count,total,low,high))
 expected=(n-1 if name=='pace' else len(key)+len(dynamic) if name=='hash_fresh' else len(zero) if name=='hash_reuse' else n)
 assert count==expected and 0<=low<=high and low*count<=total<=high*count,(name,count,total,low,high)
 stages[name]=dict(n=count,sum_ns=total,min_ns=low,max_ns=high,mean_ms=total/count/1e6)
assert stages['hash']['sum_ns']==stages['hash_fresh']['sum_ns']+stages['hash_reuse']['sum_ns']
assert 'PF418_CAPTURE_SAMPLE' not in g and 'PF422_STATIC_' not in g
r=dict(frames=n,zero=len(zero),key=len(key),dynamic=len(dynamic),dirty_rows=bins,minimum_capture_start_gap_ns=int(m[0][1]),stages=stages,scope='Full independent SHA host every frame; production aggregate monotonic timing only, exact guest/pixel/source/security/cleanup. No device or physical FPS.')
(d/'aggregate425-result.json').write_text(json.dumps(r,indent=2)+'\n')
print('PF425_PRODUCTION_AGGREGATE_ZERO_SHA_EXACT_PROOF_PASS',json.dumps(r))
