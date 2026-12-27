import json,pathlib,sys
d=pathlib.Path(sys.argv[1])
out={}
for key,mode in [('timing-pfs2','PFS2'),('timing-pfp2','PFP2')]:
 p=d/('evidence-'+key)
 a=json.loads((p/'aggregate428-result.json').read_text());b=json.loads((p/'benchmark-result.json').read_text());f=json.loads((p/'frames.json').read_text());t=json.loads((p/'timing428-result.json').read_text())
 assert a['wire_mode']==mode and t['mode']==mode and f['trial']=='timing'
 out[mode]=dict(guest=a,qpc=b,receiver=t,transport_fps=f['visible_transport_fps'])
for name in ('control.sha256','original.sha256','exact-source-inputs.sha256'):
 assert (d/'evidence-timing-pfs2'/name).read_bytes()==(d/'evidence-timing-pfp2'/name).read_bytes()==(d/'evidence-correctness'/name).read_bytes(),name
out['scope']='Independent fixed fixture correctness admission precedes timing sessions. PFP2 no sender integrity. No observer SHA in either timing trial. Same runner sequential scenes, no tablet or game FPS guarantee.'
(d/'evidence-shared'/'comparison428.json').write_text(json.dumps(out,indent=2)+'\n')
print('PF428_CORRECTNESS_AND_SEPARATE_TIMING_PROOF_COMPLETE',json.dumps(out))
