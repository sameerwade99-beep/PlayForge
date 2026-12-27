import json,pathlib,re,sys
d=pathlib.Path(sys.argv[1])/'evidence';mode=sys.argv[2];merkle=mode=='PFM3';assert mode in ('PFS2','PFM3')
g=(d/'guest.log').read_text()
for x in ('PF418_WINE_UID_SHM_ATTACH_DENIED errno=13','PF418_ROOT_LIVE_SEGMENT_PERMISSION_NEGATIVE_VERIFIED','PF418_SHM_DETACHED_AND_REMOVED','PF418_ROOT_SHM_ID_GONE'):
 assert g.splitlines().count(x)==1,x
assert re.search(r'^PF418_SHM_READY version=\d+\.\d+ size=3686400 mode=0600 owner=1001 marked=1$',g,re.M)
assert re.search(r'^PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK sha256=[0-9a-f]{64}$',g,re.M)
if merkle:
 assert g.splitlines().count('PF430_EXPERIMENT_ONLY_PFM3_FRAME_BOUND_TREE_FLAT_KEY')==1
 m=re.findall(r'^PF430_CAPTURE_PACING frames=(\d+) min_start_gap_ns=(\d+) backend=shm tree=1$',g,re.M)
else:m=re.findall(r'^PF420_CAPTURE_PACING frames=(\d+) min_start_gap_ns=(\d+) backend=shm scalar_sha=1$',g,re.M)
assert len(m)==1 and int(m[0][1])>=50000000
j=json.loads((d/'frames.json').read_text());assert j['wire_mode']==mode and j['sender_digest_verified']
f=j['frames'];n=len(f);assert n==int(m[0][0]) and all(x['seq']==i+1 and x['sha256'] and x['metrics']['observer_sha_ns']>0 for i,x in enumerate(f))
key=[x for x in f if x['kind']==0];zero=[x for i,x in enumerate(f) if x['kind']==1 and x['payload']==0 and x['tiles']==0 and i>0 and x['sha256']==f[i-1]['sha256']];dynamic=[x for x in f if x['kind']==1 and x['payload']>0]
assert len(key)>0 and len(zero)>0 and len(dynamic)>=5 and len(key)+len(zero)+len(dynamic)==n
if merkle:
 assert all(x['kind']==0 for x in f if (x['seq']-1)%60==0)
 c=re.findall(r'^PF430_TREE_FRAME_COUNTS changed_or_key=(\d+) static=(\d+) flat_keys=(\d+) dynamic=(\d+)$',g,re.M)
else:c=re.findall(r'^PF425_SHA_FRAME_COUNTS fresh=(\d+) reused_zero=(\d+) key=(\d+) dynamic=(\d+)$',g,re.M)
assert len(c)==1 and tuple(map(int,c[0]))==(len(key)+len(dynamic),len(zero),len(key),len(dynamic))
bins=[0]*6
for x in dynamic:
 y=x['first_dirty'];assert isinstance(y,int) and 0<=y<720
 bins[0 if y==0 else 1 if y<64 else 2 if y<128 else 3 if y<256 else 4 if y<512 else 5]+=1
q=re.findall(r'^PF425_DIRTY_ROWS row0=(\d+) row1_63=(\d+) row64_127=(\d+) row128_255=(\d+) row256_511=(\d+) row512_719=(\d+)$',g,re.M)
assert len(q)==1 and list(map(int,q[0]))==bins
s=re.findall(r'^PF425_STAGE ([a-z_]+) n=(\d+) sum_ns=(\d+) min_ns=(\d+) max_ns=(\d+)$',g,re.M)
assert len(s)==(10 if merkle else 8) and len({x[0] for x in s})==len(s)
stages={}
for name,count,total,lo,hi in s:
 count,total,lo,hi=map(int,(count,total,lo,hi))
 expected=n-1 if name=='pace' else len(key)+len(dynamic) if name in ('hash_fresh','tree_changed_or_key') else len(zero) if name in ('hash_reuse','tree_static') else len(key) if name=='tree_keys' else len(dynamic) if name=='tree_dynamic' else n
 assert count==expected and 0<=lo<=hi and lo*count<=total<=hi*count
 stages[name]=dict(n=count,sum_ns=total,mean_ms=total/count/1e6,min_ns=lo,max_ns=hi)
if merkle:
 assert stages['tree_and_flat']['sum_ns']==stages['tree_changed_or_key']['sum_ns']+stages['tree_static']['sum_ns']
 assert stages['tree_changed_or_key']['sum_ns']==stages['tree_keys']['sum_ns']+stages['tree_dynamic']['sum_ns']
else:assert stages['hash']['sum_ns']==stages['hash_fresh']['sum_ns']+stages['hash_reuse']['sum_ns']
r=dict(mode=mode,frames=n,key=len(key),zero=len(zero),dynamic=len(dynamic),dynamic_tiles_total=sum(x['tiles'] for x in dynamic),dynamic_tiles_max=max(x['tiles'] for x in dynamic),visible_transport_fps=j['visible_transport_fps'],stages=stages,scope='Host fixed synthetic only, PFM3 experimental frame-bound authenticated peer content hash, not PFS2 or production, independent RGB observation.')
(d/'tree430-result.json').write_text(json.dumps(r,indent=2)+'\n')
print('PF430_FIXED_HOST_FRAME_INTEGRITY_AND_STAGE_PROOF_PASS',json.dumps(r))
