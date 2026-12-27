import json,pathlib,re,statistics,sys
d=pathlib.Path(sys.argv[1])/'evidence';mode=sys.argv[2];merkle=mode=='PFM3'
f=json.loads((d/'frames.json').read_text())['frames'];g=(d/'guest.log').read_text()
samples=[tuple(map(int,x)) for x in re.findall(r'^PF432_FRAME_COST seq=(\d+) kind=(\d+) tiles=(\d+) periodic=(\d+) dense=(\d+) gap_ns=(\d+) capture_ns=(\d+) hash_ns=(\d+)$',g,re.M)]
assert len(samples)==len(f) and all(x[0]==i+1 and x[1]==f[i]['kind'] for i,x in enumerate(samples))
assert all((x[5]==0 if x[0]==1 else x[5]>=50000000) and x[6]>0 and x[7]>=0 for x in samples)
for x in samples:
 seq,kind,tiles,p,dense,*_=x
 assert p==int(seq==1 or ((seq-1)%60==0 if merkle else seq%60==0))
 assert not(p and dense) and (kind==0)==bool(p or dense)
 if kind==1:assert tiles==f[seq-1]['tiles']
 if dense:assert tiles==240
phase=re.findall(r'^PF318_APP_LOG: PF432_DENSE_PHASE_PASS large=(\d+) dense=(\d+)$',g,re.M);assert len(phase)==1
q=json.loads((d/'benchmark-result.json').read_text());assert sum(map(int,phase[0]))==q['completed']
def stats(a):
 if not a:return None
 a=sorted(a);return dict(n=len(a),median_ms=statistics.median(a)/1e6,p95_ms=a[(95*len(a)+99)//100-1]/1e6,max_ms=max(a)/1e6)
groups={}
for name,pred in [('periodic_key',lambda x:x[3] and x[0]>1),('dense_key',lambda x:x[4]),('large_delta',lambda x:x[1]==1 and x[2]>=40),('other_dynamic',lambda x:x[1]==1 and 0<x[2]<40),('static',lambda x:x[1]==1 and x[2]==0)]:
 rows=[x for x in samples if pred(x) and f[x[0]-1]['tag']=='green']
 groups[name]=dict(n=len(rows),hash=stats([x[7] for x in rows]),capture=stats([x[6] for x in rows]),next_guest_start_gap=stats([samples[x[0]][5] for x in rows if x[0]<len(samples)]),next_host_verified_gap=stats([f[x[0]]['verified_ns']-f[x[0]-1]['verified_ns'] for x in rows if x[0]<len(f)]),tiles=sorted(set(x[2] for x in rows)))
assert groups['dense_key']['n']>=3 and groups['large_delta']['n']>=5 and groups['periodic_key']['n']>=1
r=dict(mode=mode,frames=len(f),phase_large=int(phase[0][0]),phase_dense=int(phase[0][1]),groups=groups,scope='Fixed synthetic host large striped motion and full-screen color cycle; per-frame sample buffered until STOP. No game/Android FPS claim.')
(d/'dense432-result.json').write_text(json.dumps(r,indent=2)+'\n')
print('PF432_DENSE_PERIODIC_ACTUAL_PROOF_PASS',json.dumps(r))
