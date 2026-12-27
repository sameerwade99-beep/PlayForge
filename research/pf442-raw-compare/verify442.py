import json,pathlib,re,sys
d=pathlib.Path(sys.argv[1])/'evidence';g=(d/'guest.log').read_text();j=json.loads((d/'production435-result.json').read_text())
n=j['frames'];mode=int(sys.argv[2])
m=re.findall(r'^PF442_RAW_COUNTS mode=(\d+) oracle_frames=(\d+) raw_static=(\d+) raw_padding_only=(\d+) converted_tiles=(\d+)$',g,re.M)
assert len(m)==1
md,oracle,static,padding,converted=map(int,m[0]);assert md==mode and oracle==n
assert n<=48000 and 0<=static+padding<=n and 0<converted<=n*240
if mode==0:assert static==padding==0 and converted==n*240
else:assert static>0 and converted<n*240
assert "PF442_FULL_SAME_CAPTURE_RGB_ORACLE_MISMATCH" not in g
s=re.findall(r'^PF442_STAGE (\w+) n=(\d+) sum_ns=(\d+) min_ns=(\d+) max_ns=(\d+)$',g,re.M)
assert tuple(x[0] for x in s)==('transfer','snapshot','prepare','oracle','commit')
res={}
for name,c,total,lo,hi in s:
 c,total,lo,hi=map(int,(c,total,lo,hi))
 assert c==(n-1 if name=='commit' else n) and 0<=lo<=hi and lo*c<=total<=hi*c
 res[name]=dict(n=c,sum_ns=total,min_ns=lo,max_ns=hi,mean_ms=total/c/1e6)
assert mode or res['snapshot']['sum_ns']==0
r=dict(mode=mode,frames=n,oracle_frames=oracle,raw_static=static,raw_padding_only=padding,converted_tiles=converted,stages=res,work_mean_ms=sum(res[k]['sum_ns'] for k in ('snapshot','prepare','commit'))/n/1e6,qpc=j['qpc'],transport=j['visible_transport_fps'])
(d/'raw442-result.json').write_text(json.dumps(r,indent=2)+'\n')
print("PF442_ACTUAL_SAME_CAPTURE_FULL_RGB_ORACLE_ALL_FRAMES_PASS",json.dumps(r))
