import json,pathlib,re,sys,statistics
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
assert g.splitlines().count('PF426_ACTUAL_GUEST_CPUID_SSSE3=1')==1
assert g.splitlines().count('PF426_INITIAL_REAL_XIMAGE_SCALAR_SIMD_RGB_EQUAL')==1
lines=re.findall(r'^PF426_CONVERT_SAMPLE seq=(\d+) simd=(0|1) transfer_ns=(\d+) convert_ns=(\d+) cross=(0|1) start_gap_ns=(\d+)$',g,re.M)
assert len(lines)==n
samples={int(x[0]):tuple(map(int,x[1:])) for x in lines}
assert len(samples)==n
for seq,(simd,transfer,convert,cross,gap) in samples.items():
 assert simd==int(seq%2==0) and transfer>0 and convert>0 and cross==int(seq%17==0)
 assert (gap==0 if seq==1 else gap>=50000000)
pairs=[]
for i in range(0,n-1,2):
 a,b=f[i],f[i+1]
 # Matched neighboring active dynamic frames; exclude periodic same-XImage dual checks and their adjacent interval.
 if a['tag']==b['tag']=='green' and a['kind']==b['kind']==1 and a['payload']>0 and b['payload']>0 and i>0:
  sa=samples[a['seq']];sb=samples[b['seq']]
  if sa[3] or sb[3] or samples[a['seq']-1][3]:continue
  assert sa[0]==0 and sb[0]==1
  pairs.append((sa,sb,(a['verified_ns']-f[i-1]['verified_ns'])/1e6,(b['verified_ns']-a['verified_ns'])/1e6))
assert len(pairs)>=10
def summarize(a):
 assert a and min(a)>=0
 return dict(median=statistics.median(a),p95=sorted(a)[min(len(a)-1,(95*len(a)+99)//100-1)])
out={'actual_guest_ssse3':True,'frames':n,'matched_pairs':len(pairs),'same_image_dual_checks':sum(x[3] for x in samples.values())}
for k in (0,1):
 label='scalar' if k==0 else 'ssse3'
 out[label]={'transfer_ms':summarize([x[k][1]/1e6 for x in pairs]),'conversion_ms':summarize([x[k][2]/1e6 for x in pairs]),'host_verified_gap_ms':summarize([x[k+2] for x in pairs])}
a=out['scalar']['conversion_ms']['median']; b=out['ssse3']['conversion_ms']['median'];out['conversion_median_reduction']=1-b/a
out['material_gain']=(a-b>=1.0 and b<=a*0.75)
out['scope']='Actual same hosted QEMU XShm secure guest, matched active dynamic pairs. Translation/host CPU performance only, not Android or game/display FPS.'
(d/'conversion426-result.json').write_text(json.dumps(out,indent=2)+'\n')
print('PF426_MATCHED_ACTUAL_GUEST_CONVERSION_PROOF_PASS',json.dumps(out))

