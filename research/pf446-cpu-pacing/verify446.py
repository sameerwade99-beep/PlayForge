import json,pathlib,re,sys
d=pathlib.Path(sys.argv[1])/'evidence';g=(d/'guest.log').read_text();lines=g.splitlines()
j=json.loads((d/'frames.json').read_text());f=j['frames'];n=len(f);assert j['wire_mode']=='PFA4' and j['sender_digest_verified'] and 1<=n<=48000
assert all(x['seq']==i+1 and x['sha256'] and x['metrics']['observer_sha_ns']>0 for i,x in enumerate(f))
assert all(x['kind']==0 for x in f if (x['seq']-1)%60==0)
names=('flat_key','flat_dynamic','flat_static','tree_rebuild','tree_dynamic','tree_static')
def mode(x):
 k=x['kind'];c=x['tiles']
 assert k in (0,1,2,3)
 return 0 if k==0 else (1 if c else 2) if k==1 else 3 if k==3 else 4 if c else 5
counts=[sum(mode(x)==i for x in f) for i in range(6)]
assert counts[0]>=1 and sum(counts)==n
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
pace=int(sys.argv[2]);assert pace in (50,500)
assert len(m)==1 and int(m[0][0])==n and (int(m[0][1])>=pace*1000000 if n>1 else int(m[0][1])==0)
shm=re.findall(r'^PF418_SHM_READY version=\d+\.\d+ size=3686400 mode=0600 owner=1001 marked=1$',g,re.M);assert len(shm)==1
dual=re.findall(r'^PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK sha256=[0-9a-f]{64}$',g,re.M);assert len(dual)==1
terminal='PF416_GUEST_SCREEN_STREAM_DONE frames=%d taps=0 stop=1 keys=%d deltas=%d payload_bytes=%d'%(n,counts[0],n-counts[0],payload)
order=['PF416_SCREEN_HELPER_STAGED','PF315_GUEST_EXEC_BEGIN','PF416_SCREEN_WINE_UID_RAW_PORT_OPEN_DENIED','PF416_GUEST_SCREEN_PORT_READY','PF416_SCREEN_PRIVATE_NAMESPACE_ISOLATED','PF416_SCREEN_DEDICATED_UID_INHERITED_CHAR_FD_OK',shm[0],dual[0],'PF435_PRODUCTION_PFA4_ADAPTIVE_FRAME_BOUND','PF439_KEYBOARD_CONTROL_PFK3_ASCII_ESCAPE_ONLY','PF443_RAW_ACKED_BGRX_CHANGED_RGB','PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720','PF418_WINE_UID_SHM_ATTACH_DENIED errno=13','PF418_ROOT_LIVE_SEGMENT_PERMISSION_NEGATIVE_VERIFIED','PF416_GUEST_SCREEN_PARENT_FDS_CLOSED','PF435_SELECTED_WINEDEBUG_QUIET=-all','PF416_SELECTED_WINE_EXEC_READY','PF315_GUEST_PROCESS_EXIT=0','PF416_SELECTED_WINE_RETURNED',expected,'PF425_DIRTY_ROWS row0=%d row1_63=%d row64_127=%d row128_255=%d row256_511=%d row512_719=%d'%tuple(bins)]
order += ['PF435_STAGE %s n=%s sum_ns=%s min_ns=%s max_ns=%s'%x for x in s]
order += ['PF435_CAPTURE_PACING frames=%s min_start_gap_ns=%s backend=shm'%m[0],'PF418_SHM_DETACHED_AND_REMOVED',terminal,'PF418_ROOT_SHM_ID_GONE','PF416_GUEST_SCREEN_STREAM_CLEAN','PF315_GUEST_WINESERVER_DRAINED','PF355_DIRECT_SOURCE_UNMOUNTED','PF315_GUEST_SESSION_COMPLETE']
assert all(lines.count(x)==1 for x in order)
assert [lines.index(x) for x in order]==sorted(lines.index(x) for x in order)
assert not any('PF432_FRAME_COST' in x or 'EXPERIMENT_ONLY_PFA4' in x or 'PF325_GUEST_DIAGNOSTIC_POLICY=' in x for x in lines)

keys=counts[0];dirty=sum(x['tiles'] for x in f if x['kind']);zero=counts[2]+counts[5]
raw=re.findall(r'^PF443_RAW_COUNTS frames=(\d+) raw_static=(\d+) raw_padding_only=(\d+) converted_tiles=(\d+)$',g,re.M)
assert len(raw)==1
frames,static,padding,converted=map(int,raw[0]);assert frames==n and static+padding==zero and 240*keys+dirty+padding<=converted<=240*(n-static)
rs=re.findall(r'^PF443_STAGE (\w+) n=(\d+) sum_ns=(\d+) min_ns=(\d+) max_ns=(\d+)$',g,re.M)
assert tuple(x[0] for x in rs)==('transfer','snapshot','prepare','commit')
raw_stages={}
for name,count,total,lo,hi in rs:
 count,total,lo,hi=map(int,(count,total,lo,hi));assert count==(n-1 if name=='commit' else n) and 0<=lo<=hi and lo*count<=total<=hi*count
 raw_stages[name]=dict(n=count,sum_ns=total,mean_ms=total/count/1e6 if count else 0)
assert sum(raw_stages[k]['sum_ns'] for k in ('transfer','snapshot','prepare'))==stages['capture']['sum_ns']
assert lines.count('PF439_KEYBOARD_COUNTS keys=0 printable=0 backspace=0 enter=0 escape=0')==1
assert lines.count('PF438_SOURCE_USER_VIEW_ABSENT')==1
assert len(re.findall(r'^PF438_PRIVATE_LOOP_CAP_OK backing=8388608 filesystem=[1-9][0-9]*$',g,re.M))==1
assert lines.count('PF438_RO_PROJECTION_READY source_binds=2 user_only_rw=1')==1
assert lines.count('PF438_PROJECTION_IDENTITIES_CAP_OK')==lines.count('PF438_PROJECTION_ALL_MOUNTS_AND_LOOP_CLEAN')==1
assert lines.index('PF438_RO_PROJECTION_READY source_binds=2 user_only_rw=1')<lines.index('PF315_GUEST_EXEC_BEGIN')<lines.index('PF315_GUEST_PROCESS_EXIT=0')<lines.index('PF438_PROJECTION_IDENTITIES_CAP_OK')<lines.index('PF438_PROJECTION_ALL_MOUNTS_AND_LOOP_CLEAN')<lines.index('PF355_DIRECT_SOURCE_UNMOUNTED')
for marker in ('PF309_DATA_DISK_READ_ONLY_OK','PF309_RAW_DISK_HASH_OK','PF309B_SCRATCH_FORMATTED_IN_GUEST','PF309_GAME_FILES_VERIFIED','PF355_CONTROL_METADATA_ONLY','PF309_GUEST_PROFILE_OK','PF250C_GLX_VIRGL_OK','PF353_NATIVE_X11_REFERENCE_PASS','PF353_GAME_ACCELERATED_READY','PF355_DIRECT_SOURCE_MOUNT_READY','PF355_DIRECT_ENTRY_READY'):
 assert lines.count(marker)==1,marker
assert not any('PF444_CPU_FAIL' in l for l in lines)
prefix='PF318_APP_LOG: '
app=[x[len(prefix):] for x in lines if x.startswith(prefix)]
assert app.count('PF444_WINDOWS_X64_CPU_BEGIN')==app.count('PF444_CPU_UNTIMED_WORK_OK hash=73a565af87967ad7 fp=1024539309')==app.count('PF444_WINDOWS_X64_CPU_COMPLETE_NO_GAME_OR_FPS')==1
q=re.findall(r'^PF444_QPC_FREQUENCY=([1-9][0-9]*)$','\n'.join(app),re.M);assert len(q)==1
samples=[]
for i in range(1,4):
 assert app.count(f'PF444_CPU_TIMED_ROUND_BEGIN={i}')==1
 m=re.findall(fr'^PF396_CPU round={i} hash=73a565af87967ad7 fp=1024539309 elapsed_ns=([1-9][0-9]*)$','\n'.join(app),re.M);assert len(m)==1
 samples.append(int(m[0]))
assert 0<min(samples)<=max(samples)<=61_000_000_000
import statistics
r=dict(pace_ms=pace,frames=n,keys=keys,static=zero,raw_static=static,raw_padding_only=padding,converted_tiles=converted,stages=stages,raw_stages=raw_stages,samples_ns=samples,median_ns=int(statistics.median(samples)),timed_sum_ns=sum(samples),child_cpu_seconds=j['child_cpu_seconds'],child_wall_seconds=j['child_wall_seconds'],transport_per_second=j['transport_per_second'],selected_frames=sum(x['selected_started'] for x in f),scope='Host fixed pure CPU workload under exact quiet PFA4 VM; display activity may include startup/console, host CPU total includes boot/cleanup, no tablet or game FPS')
(d/'pacing446-result.json').write_text(json.dumps(r,indent=2)+'\n')
print('PF446_ACTUAL_CPU_CHECKSUMS_PFA4_PACE_AND_CLEANUP_PASS',json.dumps(r))
