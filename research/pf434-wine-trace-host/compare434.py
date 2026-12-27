import json,pathlib,re,sys
d=pathlib.Path(sys.argv[1]);out={}
for cond in ('traced','quiet'):
 p=d/('evidence-'+cond);g=(p/'guest.log').read_text()
 assert (g.count('PF434_EXPERIMENT_ONLY_SELECTED_WINEDEBUG=-all')==1)==(cond=='quiet')
 assert (g.count('PF325_GUEST_DIAGNOSTIC_POLICY=timeout:2400,verbose:yes,winedebug:+timestamp,+loaddll')==1)==(cond=='traced')
 # Only bounded captured log bytes, not total Wine trace volume.
 l=re.findall(r'^PF318_GUEST_LOG_BYTES=(\d+)$',g,re.M);assert len(l)==1
 out[cond]=dict(mixed=json.loads((p/'dense432-result.json').read_text()),qpc=json.loads((p/'benchmark-result.json').read_text()),guest=json.loads((p/'tree430-result.json').read_text()),cpu=json.loads((p/'cpu434.json').read_text()),bounded_wine_log_bytes=int(l[0]),wine_trace_dialog_scope='disabled_selected_executable_not_evidence' if cond=='quiet' else 'existing_traced_policy_not_a_game_certification')
 assert out[cond]['cpu']['trace_mode']==cond
for n in ('control.sha256','original.sha256','exact-source-inputs.sha256'):assert (d/'evidence-traced'/n).read_bytes()==(d/'evidence-quiet'/n).read_bytes()
out['scope']='Host-only same exact PFA4 reporter/fixture/cadence, only selected Wine logging and truthful marker changed; no tablet/game/physical scanout FPS, no production.'
(d/'evidence-shared'/'comparison434.json').write_text(json.dumps(out,indent=2)+'\n')
print('PF434_MATCHED_SELECTED_WINE_TRACE_PROOF_COMPLETE',json.dumps(out))
