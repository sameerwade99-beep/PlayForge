import json,pathlib,statistics,sys
d=pathlib.Path(sys.argv[1])
out={}
for mode in ('PFS2','PFP2'):
 p=d/('evidence-'+mode.lower())
 a=json.loads((p/'aggregate427-result.json').read_text());b=json.loads((p/'benchmark-result.json').read_text());f=json.loads((p/'frames.json').read_text())
 assert a['wire_mode']==mode and f['wire_mode']==mode and a['sender_digest_verified']==(mode=='PFS2')
 rows=f['frames'];gaps=[(y['verified_ns']-x['verified_ns'])/1e6 for x,y in zip(rows,rows[1:]) if x['tag']==y['tag']=='green']
 assert len(gaps)>5 and min(gaps)>0
 out[mode]={'aggregate':a,'qpc':b,'host_transport_fps':f['visible_transport_fps'],'green_adjacent_median_ms':statistics.median(gaps),'green_adjacent_p95_ms':sorted(gaps)[(95*len(gaps)+99)//100-1],'green_adjacent_samples':len(gaps)}
for name in ('control.sha256','original.sha256','exact-source-inputs.sha256'):
 assert (d/'evidence-pfs2'/name).read_bytes()==(d/'evidence-pfp2'/name).read_bytes(),name
out['scope']='One same-runner sequential PFS2/PFP2 host-only synthetic trial. PFP2 checks structural framing and observational pixels, deliberately does NOT provide sender integrity; not production, not tablet, game or scanout FPS.'
(d/'evidence-shared'/'matched427-result.json').write_text(json.dumps(out,indent=2)+'\n')
print('PF427_MATCHED_HOST_ONLY_EXPERIMENT_COMPLETE',json.dumps(out))
