import json,pathlib,re,sys
d=pathlib.Path(sys.argv[1])/'evidence'
mode=sys.argv[2];trial=sys.argv[3];assert mode in ('PFS2','PFP2') and trial in ('correctness','timing');nohash=mode=='PFP2';correctness=trial=='correctness'
g=(d/'guest.log').read_text()
for x in ('PF418_WINE_UID_SHM_ATTACH_DENIED errno=13','PF418_ROOT_LIVE_SEGMENT_PERMISSION_NEGATIVE_VERIFIED','PF418_SHM_DETACHED_AND_REMOVED','PF418_ROOT_SHM_ID_GONE'):
 assert g.splitlines().count(x)==1,x
assert re.search(r'^PF418_SHM_READY version=\d+\.\d+ size=3686400 mode=0600 owner=1001 marked=1$',g,re.M)
if nohash:
 assert g.splitlines().count('PF427_EXPERIMENT_ONLY_PFP2_NO_FRAME_DIGEST')==1 and g.splitlines().count('PF427_INITIAL_DUAL_RGB_EQUAL_NO_DIGEST')==1
 assert 'PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK' not in g
 m=re.findall(r'^PF427_CAPTURE_PACING frames=(\d+) min_start_gap_ns=(\d+) backend=shm nohash=1$',g,re.M)
else:
 assert re.search(r'^PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK sha256=[0-9a-f]{64}$',g,re.M)
 m=re.findall(r'^PF420_CAPTURE_PACING frames=(\d+) min_start_gap_ns=(\d+) backend=shm scalar_sha=1$',g,re.M)

assert len(m)==1 and int(m[0][1])>=50000000,m
j=json.loads((d/'frames.json').read_text());assert j['wire_mode']==mode and j['trial']==trial and j['sender_digest_verified']==(not nohash)
f=j['frames']
n=len(f);assert n==int(m[0][0]) and all(x['seq']==i+1 for i,x in enumerate(f))
zero=[x for i,x in enumerate(f) if x['kind']==1 and x['payload']==0 and x['tiles']==0 and i>0 and ((nohash and not correctness) or x['sha256']==f[i-1]['sha256'])]
key=[x for x in f if x['kind']==0]
dynamic=[x for x in f if x['kind']==1 and x['payload']>0]
assert len(zero)>=1 and len(key)>=1 and len(dynamic)>=5 and len(zero)+len(key)+len(dynamic)==n
if nohash:
 c=re.findall(r'^PF427_NOHASH_FRAME_COUNTS nonzero_or_key=(\d+) zero=(\d+) key=(\d+) dynamic=(\d+)$',g,re.M)
 assert 'PF425_SHA_FRAME_COUNTS' not in g
else:c=re.findall(r'^PF425_SHA_FRAME_COUNTS fresh=(\d+) reused_zero=(\d+) key=(\d+) dynamic=(\d+)$',g,re.M)
assert len(c)==1 and tuple(map(int,c[0]))==(len(key)+len(dynamic),len(zero),len(key),len(dynamic))
bins=[0]*6
for x in dynamic:
 y=x['first_dirty'];assert isinstance(y,int) and 0<=y<720
 bins[0 if y==0 else 1 if y<64 else 2 if y<128 else 3 if y<256 else 4 if y<512 else 5]+=1
q=re.findall(r'^PF425_DIRTY_ROWS row0=(\d+) row1_63=(\d+) row64_127=(\d+) row128_255=(\d+) row256_511=(\d+) row512_719=(\d+)$',g,re.M)
assert len(q)==1 and list(map(int,q[0]))==bins
s=re.findall(r'^PF425_STAGE (capture|compare|hash|hash_fresh|hash_reuse|nohash|nohash_nonzero_or_key|nohash_zero|send|ack|pace) n=(\d+) sum_ns=(\d+) min_ns=(\d+) max_ns=(\d+)$',g,re.M)
assert len(s)==8 and len({a[0] for a in s})==8
stages={}
for name,count,total,low,high in s:
 count,total,low,high=map(int,(count,total,low,high))
 expected=(n-1 if name=='pace' else len(key)+len(dynamic) if name in ('hash_fresh','nohash_nonzero_or_key') else len(zero) if name in ('hash_reuse','nohash_zero') else n)
 assert count==expected and 0<=low<=high and low*count<=total<=high*count,(name,count,total,low,high)
 stages[name]=dict(n=count,sum_ns=total,min_ns=low,max_ns=high,mean_ms=total/count/1e6)
if nohash:assert stages['nohash']['sum_ns']==stages['nohash_nonzero_or_key']['sum_ns']+stages['nohash_zero']['sum_ns']
else:assert stages['hash']['sum_ns']==stages['hash_fresh']['sum_ns']+stages['hash_reuse']['sum_ns']
assert 'PF418_CAPTURE_SAMPLE' not in g and 'PF422_STATIC_' not in g
r=dict(frames=n,zero=len(zero),key=len(key),dynamic=len(dynamic),dirty_rows=bins,minimum_capture_start_gap_ns=int(m[0][1]),stages=stages,wire_mode=mode,trial=trial,sender_digest_verified=not nohash,scope='PFP2 sender integrity NOT CHECKED. Observer RGB SHA in correctness only; timing PFP2 zero SHA, PFS2 sender verification only. Exact guest/source/security/cleanup. No device or physical FPS.')
(d/'aggregate428-result.json').write_text(json.dumps(r,indent=2)+'\n')
print('PF428_EXPERIMENT_AGGREGATE_PROOF_PASS',json.dumps(r))
if correctness:
 assert nohash and len({x['sha256'] for x in f if x['tag']=='blue'})>=2 and len({x['sha256'] for x in f if x['tag']=='green'})>=2
 assert all(x['metrics']['observer_sha_ns']>0 for x in f)
 print('PF428_FIXED_FIXTURE_CORRECTNESS_ADMISSION_PASS')
else:
 assert all(x['metrics']['observer_sha_ns']==0 for x in f)
 if nohash:assert all(x['sha256'] is None and x['metrics']['sender_sha_ns']==0 and x['metrics']['sender_digest_compare_ns']==0 for x in f)
 active=[x for x in f if x['tag']=='green' and x['op']==0]
 assert len(active)>=5
 groups={}
 for label,subset in [('key',[x for x in active if x['kind']==0]),('dynamic',[x for x in active if x['kind']==1 and x['payload']>0]),('static',[x for x in active if x['kind']==1 and x['payload']==0])]:
  sums={k:sum(x['metrics'][k] for x in subset) for k in ('wait_first_read_ns','transfer_read_ns','read_calls','read_bytes','reconstruct_ns','sender_sha_ns','sender_digest_compare_ns','observer_sha_ns','ready_to_ack_ns','ack_write_ns')}
  assert sums['read_bytes']==sum(x['payload']+104 for x in subset)
  groups[label]=dict(n=len(subset),payload_bytes=sum(x['payload'] for x in subset),**sums)
 assert sum(x['n'] for x in groups.values())==len(active)
 t=dict(mode=mode,active_green_frames=len(active),kinds=groups,scope='Host positive first-byte blocking read, subsequent cumulative blocking reads, reconstruction, sender SHA only, ready-to-ACK response complete. No actual Android Surface or physical scanout; observer SHA absent. Active green after tap includes warmup; QPC measured separately.')
 (d/'timing428-result.json').write_text(json.dumps(t,indent=2)+'\n')
 print('PF428_FINE_RECEIVER_TIMING_COMPLETE',json.dumps(t))
