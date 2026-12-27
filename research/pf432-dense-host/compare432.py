import json,pathlib,sys
d=pathlib.Path(sys.argv[1]);out={}
for mode in ('PFS2','PFM3'):
 p=d/('evidence-'+mode.lower());out[mode]=dict(dense=json.loads((p/'dense432-result.json').read_text()),qpc=json.loads((p/'benchmark-result.json').read_text()),guest=json.loads((p/'tree430-result.json').read_text()))
for n in ('control.sha256','original.sha256','exact-source-inputs.sha256'):assert (d/'evidence-pfs2'/n).read_bytes()==(d/'evidence-pfm3'/n).read_bytes()
out['scope']='Host-only same dense synthetic, actual broad motion and full-screen changing clear, periodic keys separate, no production or game/device FPS claim.'
(d/'evidence-shared'/'comparison432.json').write_text(json.dumps(out,indent=2)+'\n')
print('PF432_MATCHED_DENSE_MOTION_PROOF_COMPLETE',json.dumps(out))
