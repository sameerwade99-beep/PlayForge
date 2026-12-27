import json,pathlib,re,sys
d=pathlib.Path(sys.argv[1])/'evidence'
lines=(d/'guest.log').read_text().splitlines()
f=json.loads((d/'frames.json').read_text())['frames']
p=json.loads((d/'production435-result.json').read_text())
n=len(f);assert p['frames']==n
def one(pattern):
 x=[l for l in lines if re.fullmatch(pattern,l)];assert len(x)==1,(pattern,len(x));return x[0]
m=one(r'PF443_RAW_COUNTS frames=\d+ raw_static=\d+ raw_padding_only=\d+ converted_tiles=\d+')
frames,static,padding,converted=map(int,re.findall(r'=([0-9]+)',m))
assert frames==n
keys=sum(x['kind']==0 for x in f)
dirty=sum(x['tiles'] for x in f if x['kind']!=0)
zero=sum(x['kind']!=0 and x['tiles']==0 for x in f)
assert static+padding==zero and 240*keys+dirty+padding<=converted<=240*(n-static)
assert static>0 and converted<240*n # fixed synthetic admission only
stages={}
order=['PF435_PRODUCTION_PFA4_ADAPTIVE_FRAME_BOUND','PF439_KEYBOARD_CONTROL_PFK3_ASCII_ESCAPE_ONLY','PF443_RAW_ACKED_BGRX_CHANGED_RGB','PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720',m]
for name in ('transfer','snapshot','prepare','commit'):
 l=one(r'PF443_STAGE '+name+r' n=\d+ sum_ns=\d+ min_ns=\d+ max_ns=\d+')
 c,total,lo,hi=map(int,re.findall(r'=([0-9]+)',l))
 assert c==(n-1 if name=='commit' else n) and 0<=lo<=hi and lo*c<=total<=hi*c
 stages[name]=dict(n=c,sum_ns=total,min_ns=lo,max_ns=hi,mean_ms=total/c/1e6);order.append(l)
assert sum(stages[k]['sum_ns'] for k in ('transfer','snapshot','prepare'))==p['stages']['capture']['sum_ns']
order += [one(r'PF435_CAPTURE_PACING frames=\d+ min_start_gap_ns=\d+ backend=shm'),'PF418_SHM_DETACHED_AND_REMOVED','PF416_GUEST_SCREEN_STREAM_CLEAN']
assert all(lines.count(l)==1 for l in order)
assert [lines.index(l) for l in order]==sorted(lines.index(l) for l in order)
assert not any(s in '\n'.join(lines) for s in ('PF442_RAW_COUNTS','PF442_STAGE','PF442_FULL_SAME_CAPTURE_RGB_ORACLE_MISMATCH'))
r=dict(frames=n,raw_static=static,raw_padding_only=padding,converted_tiles=converted,keys=keys,dirty_tiles=dirty,stages=stages)
(d/'raw443-result.json').write_text(json.dumps(r,indent=2)+'\n')
print('PF443_PRODUCTION_RAW_ACKED_BGRX_COUNTS_AND_ORDER_PASS',json.dumps(r))
