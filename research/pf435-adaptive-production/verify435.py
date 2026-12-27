import json,pathlib,re,sys
d=pathlib.Path(sys.argv[1])/'evidence';g=(d/'guest.log').read_text();lines=g.splitlines()
j=json.loads((d/'frames.json').read_text());f=j['frames'];n=len(f);assert j['wire_mode']=='PFA4' and j['sender_digest_verified'] and 1<n<=48000
assert all(x['seq']==i+1 and x['sha256'] and x['metrics']['observer_sha_ns']>0 for i,x in enumerate(f))
assert all(x['kind']==0 for x in f if (x['seq']-1)%60==0)
names=('flat_key','flat_dynamic','flat_static','tree_rebuild','tree_dynamic','tree_static')
def mode(x):
 k=x['kind'];c=x['tiles']
 assert k in (0,1,2,3)
 return 0 if k==0 else (1 if c else 2) if k==1 else 3 if k==3 else 4 if c else 5
counts=[sum(mode(x)==i for x in f) for i in range(6)]
assert counts[0]>3 and counts[1]>=3 and counts[2]>0 and counts[3]>=2 and counts[4]>=3 and counts[5]>0
assert sum(x['kind']==0 and (x['seq']-1)%60!=0 for x in f)>=3
payload=sum(x['payload'] for x in f)
expected='PF435_MODE_COUNTS '+' '.join(k+'='+str(c) for k,c in zip(names,counts))+' payload_bytes='+str(payload)
assert lines.count(expected)==1
bins=[0]*6
for x in f:
 if x['kind'] and x['tiles']:
  y=x['first_dirty'];assert isinstance(y,int) and 0<=y<720
  bins[0 if y==0 else 1 if y<64 else 2 if y<128 else 3 if y<256 else 4 if y<512 else 5]+=1
q=re.findall(r'^PF425_DIRTY_ROWS row0=(\d+) row1_63=(\d+) row64_127=(\d+) row128_255=(\d+) row256_511=(\d+) row512_719=(\d+)$',g,re.M)
assert len(q)==1 and list(map(int,q[0]))==bins
s=re.findall(r'^PF435_STAGE ([a-z_]+) n=(\d+) sum_ns=(\d+) min_ns=(\d+) max_ns=(\d+)$',g,re.M)
assert tuple(x[0] for x in s)==('capture','compare','hash','send','ack','pace')+names
stages={}
for name,count,total,lo,hi in s:
 count,total,lo,hi=map(int,(count,total,lo,hi))
 expected_n=n-1 if name=='pace' else counts[names.index(name)] if name in names else n
 assert count==expected_n and 0<=lo<=hi and lo*count<=total<=hi*count
 if not count:assert total==lo==hi==0
 stages[name]=dict(n=count,sum_ns=total,mean_ms=total/count/1e6 if count else 0,min_ns=lo,max_ns=hi)
assert stages['hash']['sum_ns']==sum(stages[x]['sum_ns'] for x in names)
m=re.findall(r'^PF435_CAPTURE_PACING frames=(\d+) min_start_gap_ns=(\d+) backend=shm$',g,re.M)
assert len(m)==1 and int(m[0][0])==n and int(m[0][1])>=50000000
shm=re.findall(r'^PF418_SHM_READY version=\d+\.\d+ size=3686400 mode=0600 owner=1001 marked=1$',g,re.M);assert len(shm)==1
dual=re.findall(r'^PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK sha256=[0-9a-f]{64}$',g,re.M);assert len(dual)==1
terminal='PF416_GUEST_SCREEN_STREAM_DONE frames=%d taps=1 stop=1 keys=%d deltas=%d payload_bytes=%d'%(n,counts[0],n-counts[0],payload)
order=['PF416_SCREEN_HELPER_STAGED','PF315_GUEST_EXEC_BEGIN','PF416_SCREEN_WINE_UID_RAW_PORT_OPEN_DENIED','PF416_GUEST_SCREEN_PORT_READY','PF416_SCREEN_PRIVATE_NAMESPACE_ISOLATED','PF416_SCREEN_DEDICATED_UID_INHERITED_CHAR_FD_OK',shm[0],dual[0],'PF435_PRODUCTION_PFA4_ADAPTIVE_FRAME_BOUND','PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720','PF418_WINE_UID_SHM_ATTACH_DENIED errno=13','PF418_ROOT_LIVE_SEGMENT_PERMISSION_NEGATIVE_VERIFIED','PF416_GUEST_SCREEN_PARENT_FDS_CLOSED','PF435_SELECTED_WINEDEBUG_QUIET=-all','PF416_SELECTED_WINE_EXEC_READY','PF315_GUEST_PROCESS_EXIT=0','PF416_SELECTED_WINE_RETURNED',expected,'PF425_DIRTY_ROWS row0=%d row1_63=%d row64_127=%d row128_255=%d row256_511=%d row512_719=%d'%tuple(bins)]
order += ['PF435_STAGE %s n=%s sum_ns=%s min_ns=%s max_ns=%s'%x for x in s]
order += ['PF435_CAPTURE_PACING frames=%s min_start_gap_ns=%s backend=shm'%m[0],'PF418_SHM_DETACHED_AND_REMOVED',terminal,'PF418_ROOT_SHM_ID_GONE','PF416_GUEST_SCREEN_STREAM_CLEAN','PF315_GUEST_WINESERVER_DRAINED','PF355_DIRECT_SOURCE_UNMOUNTED','PF315_GUEST_SESSION_COMPLETE']
assert all(lines.count(x)==1 for x in order)
assert [lines.index(x) for x in order]==sorted(lines.index(x) for x in order)
assert not any('PF432_FRAME_COST' in x or 'EXPERIMENT_ONLY_PFA4' in x or 'PF325_GUEST_DIAGNOSTIC_POLICY=' in x for x in lines)
phase=re.findall(r'^PF318_APP_LOG: PF433_MIXED_PHASE_PASS sparse_a=(\d+) dense=(\d+) sparse_b=(\d+)$',g,re.M);assert len(phase)==1
qpc=json.loads((d/'benchmark-result.json').read_text());assert sum(map(int,phase[0]))==qpc['completed']
log=re.findall(r'^PF318_GUEST_LOG_BYTES=(\d+)$',g,re.M);assert len(log)==1
r=dict(frames=n,counts=dict(zip(names,counts)),payload_bytes=payload,stages=stages,min_start_gap_ns=int(m[0][1]),visible_transport_fps=j['visible_transport_fps'],qpc=qpc,phase_counts=list(map(int,phase[0])),bounded_log_bytes=int(log[0]),trace_scope='Selected quiet logging, no Wine trace or dialog evidence claimed',scope='One exact fixed host synthetic actual D3D11, independent RGB, no game/tablet/physical scanout FPS')
(d/'production435-result.json').write_text(json.dumps(r,indent=2)+'\n')
print('PF435_PRODUCTION_ADAPTIVE_QUIET_AGGREGATES_AND_EXACT_MARKER_ORDER_PASS',json.dumps(r))
