import json,pathlib,sys
d=pathlib.Path(sys.argv[1]);out={}
for mode in ('PFS2','PFM3'):
 p=d/('evidence-'+mode.lower());a=json.loads((p/'tree430-result.json').read_text());q=json.loads((p/'benchmark-result.json').read_text())
 out[mode]=dict(guest=a,qpc=q)
for n in ('control.sha256','original.sha256','exact-source-inputs.sha256'):assert (d/'evidence-pfs2'/n).read_bytes()==(d/'evidence-pfm3'/n).read_bytes()
assert 'PF430_ACTUAL_C_GUEST_JAVA_WIRE_ORACLE_PASS' in (d/'evidence-pfm3'/'actual-wire-java-proof.txt').read_text()
out['scope']='Same-runner fixed synthetic integrity comparison, experimental PFM3 frame-bound tree and mandatory flat key, independent RGB SHA observer both modes, no Android/game FPS or production change.'
(d/'evidence-shared'/'comparison430.json').write_text(json.dumps(out,indent=2)+'\n')
print('PF430_MATCHED_INTEGRITY_HOST_PROOF_COMPLETE',json.dumps(out))
