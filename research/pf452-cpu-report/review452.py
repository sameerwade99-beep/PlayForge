#!/usr/bin/env python3
"""Strict exact PF452 scoped DEX review after zero relocation failures.
No build/sign and no omitted residual methods. Review of exact compiled source
confirmed terminal sentinel and bounded diagnostic telemetry only."""
import pathlib,sys,hashlib,json
p=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2])
pins={
'dex-inventory.json':'0fe3e455c8661771c2d3bcc402709a26140f9dd967c94f48414b8ebbefe88a23',
'dex-relocation-proof.json':'4cf07fe33d102ed6a03e0da4383282d310924712dc117384c063fabff0b4a4cc',
'source-delta452.json':'d61b82dbc2f1e328605fd7384f9f912f891fbeff2c1255d88022850a5c29c39a',
'shell-noncode-inventory.json':'0f92d4575701609d1f7bd295d6bb25f2dc50898f4341b6533101a46a513bf38c',
'code-entry-pins.json':'4d248098548520798429d81cef443a182831aafb5b7213f406ea5f33f28d6cc1',
'retained-fixture451-pin.json':'5063f15d75000da8fcf256b26ea8552b12ff782586f42ea59b7afab27331b3b1',
'retained-helper-pins.json':'396047ec29a560c3298d10ef394a00c35e9bc9fc1859d4b670f62fa674a14ffb'}
for n,s in pins.items():assert hashlib.sha256((p/n).read_bytes()).hexdigest()==s,n
d=json.loads((p/'dex-inventory.json').read_text())
assert d['old_classes']==9869 and d['new_classes']==9871 and d['exact_relocated_classes']==798 and d['mapped_methods']==1284
assert d['relocation_failures']==[] and len(d['exact_debug_remaps'])==59 and len(d['residual'])==5
assert json.loads((p/'dex-relocation-proof.json').read_text())['failures']==[]
prefix='com/playforge/playforge/'
expected={
'CpuAbba451$EvidenceFailure':{'<init>','getGate'},
'CpuAbba451$Gate':{'$values','<clinit>','<init>','getEntries','valueOf','values'},
'CpuAbba451':{'measured$countPattern','measured','requireEvidence'},
'FixedSession315':{'run'},
'MainActivity':{'runCpuAbba451'}}
assert {n[len(prefix):-6] for n in d['residual'] if n.startswith(prefix) and n.endswith('.smali')}==set(expected)
added=set();existing=set()
for n,r in d['residual'].items():
    name=n[len(prefix):-6];assert {m.split('(')[0] for m in r['methods']}==expected[name]
    for side in ('old','new'):
        b=(p/'class-diffs'/f"{r['key']}.{side}").read_bytes()
        assert hashlib.sha256(b).hexdigest()==r[f'{side}_sha256'],(n,side)
    assert r['new_sha256']!=hashlib.sha256(b'').hexdigest()
    if r['old_sha256']==hashlib.sha256(b'').hexdigest():added.add(name)
    else:
        assert r['fields']==[],name
        existing.add(name)
assert added=={'CpuAbba451$EvidenceFailure','CpuAbba451$Gate'}
assert existing=={'CpuAbba451','FixedSession315','MainActivity'}
source=json.loads((p/'source-delta452.json').read_text());assert set(source['changed'])=={'CpuAbba451.kt','FixedSession315.kt','MainActivity.kt'} and source['changed_tests']==['CpuAbba451Test.kt'] and source['source_base']=='PF451'
non=json.loads((p/'shell-noncode-inventory.json').read_text());assert non=={'old_noncode':257,'new_noncode':257,'added':[],'removed':[],'changed':[]}
proof={'scope':'PF452 mandatory terminal sentinel and bounded fixed CPU diagnostic gates only','old_residual_classes':sorted(existing),'new_residual_classes':sorted(added),'relocation_failures':0,'exact_methods':{n:sorted(v) for n,v in expected.items()},'reviewed_inventory_sha256':pins['dex-inventory.json']}
(out/'method-review452.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
print('PF452_METHOD_REVIEW_ZERO_RELOCATION_FAILURES_3_SCOPED_EXISTING_2_NEW_NO_DEFAULT_CHANGE_OK')
