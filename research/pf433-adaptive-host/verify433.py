import json,pathlib,re,statistics,sys
d=pathlib.Path(sys.argv[1])/'evidence';mode=sys.argv[2];merkle=mode=='PFA4'
f=json.loads((d/'frames.json').read_text())['frames'];g=(d/'guest.log').read_text()
samples=[tuple(map(int,x)) for x in re.findall(r'^PF432_FRAME_COST seq=(\d+) kind=(\d+) tiles=(\d+) periodic=(\d+) dense=(\d+) gap_ns=(\d+) capture_ns=(\d+) hash_ns=(\d+)$',g,re.M)]
assert len(samples)==len(f) and all(x[0]==i+1 and x[1]==f[i]['kind'] for i,x in enumerate(samples))
assert all((x[5]==0 if x[0]==1 else x[5]>=50000000) and x[6]>0 and x[7]>=0 for x in samples)
for x in samples:
 seq,kind,tiles,p,dense,*_=x
 assert p==int(seq==1 or ((seq-1)%60==0 if merkle else seq%60==0))
 assert not(p and dense) and (kind==0)==bool(p or dense)
 if kind!=0:assert tiles==f[seq-1]['tiles']
 if dense:assert tiles==240
phase=re.findall(r'^PF318_APP_LOG: PF433_MIXED_PHASE_PASS sparse_a=(\d+) dense=(\d+) sparse_b=(\d+)$',g,re.M);assert len(phase)==1
q=json.loads((d/'benchmark-result.json').read_text());assert sum(map(int,phase[0]))==q['completed']
def stats(a):
 if not a:return None
 a=sorted(a);return dict(n=len(a),median_ms=statistics.median(a)/1e6,p95_ms=a[(95*len(a)+99)//100-1]/1e6,max_ms=max(a)/1e6)
groups={}
for name,pred in [('periodic_key',lambda x:x[3] and x[0]>1),('dense_key',lambda x:x[4]),('sparse_dynamic',lambda x:x[1]!=0 and 0<x[2]<=16),('other_dynamic',lambda x:x[1]!=0 and x[2]>16),('static',lambda x:x[1]!=0 and x[2]==0),('tree_rebuild',lambda x:x[1]==3),('tree_incremental',lambda x:x[1]==2 and x[2]>0),('flat_sparse',lambda x:x[1]==1 and 0<x[2]<=16)]:
 rows=[x for x in samples if pred(x) and f[x[0]-1]['tag']=='green']
 groups[name]=dict(n=len(rows),hash=stats([x[7] for x in rows]),capture=stats([x[6] for x in rows]),next_guest_start_gap=stats([samples[x[0]][5] for x in rows if x[0]<len(samples)]),next_host_verified_gap=stats([f[x[0]]['verified_ns']-f[x[0]-1]['verified_ns'] for x in rows if x[0]<len(f)]),tiles=sorted(set(x[2] for x in rows)))
assert groups['dense_key']['n']>=3 and groups['sparse_dynamic']['n']>=5 and groups['periodic_key']['n']>=1
if merkle:assert groups['tree_rebuild']['n']>=2 and groups['tree_incremental']['n']>=3
r=dict(mode=mode,frames=len(f),phase_sparse_a=int(phase[0][0]),phase_dense=int(phase[0][1]),phase_sparse_b=int(phase[0][2]),groups=groups,scope='Fixed synthetic host sparse-dense-sparse motion; per-frame sample buffered until STOP. No game/Android FPS claim.')
(d/'dense432-result.json').write_text(json.dumps(r,indent=2)+'\n')
print('PF433_ADAPTIVE_MIXED_ACTUAL_PROOF_PASS',json.dumps(r))
