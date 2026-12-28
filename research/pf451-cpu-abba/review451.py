#!/usr/bin/env python3
"""Review exact PF451 inventory and resolve all 36 symbolic mapping failures.
No build or signer; exact artifact is already pinned by workflow. The reviewed
changed existing methods are constructor/default call sites, fixed menu, and
the diagnostic-only guarded branches in FixedSession315.run."""
import pathlib,sys,hashlib,json,re
p=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2])
pins={
'dex-inventory.json':'2546e3b9fb385a0548ed5b67a879a23ff1d51d20cf4ccfa1ca2c1ad64fb99535',
'dex-relocation-proof.json':'75094b839eadd6af5ae8031e5d4f44c768a73f139be361d21ff5d8c3baebffc5',
'source-delta451.json':'d76369d787b3150741f8a484f87dc4a0268372ae213445471c80f43e5777a56b',
'shell-noncode-inventory.json':'51f8ae7e1ef6754714745e43b6dcc876bc4adc0cbf5c4b1aa30371c3d0ad439c',
'code-entry-pins.json':'46ae8821a644628bd958c066342e113e782ba92eaaa740efcc9271e1bd277c08',
'fixture451-pin.json':'5063f15d75000da8fcf256b26ea8552b12ff782586f42ea59b7afab27331b3b1',
'retained-helper-pins.json':'396047ec29a560c3298d10ef394a00c35e9bc9fc1859d4b670f62fa674a14ffb'}
for n,s in pins.items():assert hashlib.sha256((p/n).read_bytes()).hexdigest()==s,n
d=json.loads((p/'dex-inventory.json').read_text())
assert d['old_classes']==9844 and d['new_classes']==9869 and d['mapped_methods']==1258
assert len(d['residual'])==30 and len(d['relocation_failures'])==36 and len(d['exact_debug_remaps'])==70
prefix='com/playforge/playforge/'
old_allowed={'AndroidDirectBridge355$Companion','AndroidDirectBridge355','FixedSession315','GameLibrary301','MainActivity'}
old=set();new=set()
for n,r in d['residual'].items():
    assert n.startswith(prefix) and n.endswith('.smali')
    name=n[len(prefix):-6]
    for side in ('old','new'):
        b=(p/'class-diffs'/f"{r['key']}.{side}").read_bytes()
        assert hashlib.sha256(b).hexdigest()==r[f'{side}_sha256'],(n,side)
    assert r['new_sha256']!=hashlib.sha256(b'').hexdigest()
    if r['old_sha256']==hashlib.sha256(b'').hexdigest():
        assert name.startswith(('CpuAbba451','GameLibrary301$','MainActivity$')),name
        new.add(name)
    else:old.add(name)
assert old==old_allowed and len(new)==25
def methods(key,side):
    s=(p/'class-diffs'/f'{key}.{side}').read_text()
    return {x.splitlines()[0].split()[-1]:x for x in re.findall(r'^\.method [^\n]+\n.*?^\.end method',s,re.M|re.S)}
def norm(s):
    return '\n'.join(re.sub(r'/(?:from16|16|jumbo)\b','',l) for l in s.splitlines() if not re.match(r'^\s*\.(?:line|local|end local|restart local|prologue|epilogue)\b',l) and l.strip())
a=methods('a9268321db1588f6','old');b=methods('a9268321db1588f6','new')
resolved=[]
for kind,oldm,newm in d['relocation_failures']:
    assert kind=='method' and oldm==newm and oldm[0]=='MainActivity'
    name=oldm[1];assert norm(a[name])==norm(b[name]),name
    resolved.append(name)
assert len(resolved)==36
def by_prefix(m,name):
    return next(v for k,v in m.items() if k.startswith(name+'('))
def constructor_call(m):
    match=re.search(r'invoke-direct/range \{v([0-9]+) \.\. v([0-9]+)\}, Lcom/playforge/playforge/FixedSession315;-><init>\(',m)
    assert match
    return int(match.group(2)),m[:match.start()],m[match.start():].splitlines()[0]
def const_mask(m):
    last,pre,call=constructor_call(m)
    hits=re.findall(r'^\s*const(?:/[^ ]+)? v'+str(last-1)+r', (0x[0-9a-f]+)$',pre,re.M)
    return int(hits[-1],16),call
for name,expected in [('runDirectGame355',0x40000),('runPreparedGame317',0x7c000),('testFixedProfile309',0x7fe00)]:
    oldmask,oldcall=const_mask(by_prefix(a,name));newmask,newcall=const_mask(by_prefix(b,name))
    assert oldmask==expected and newmask==expected|0x80000,(name,oldmask,newmask)
    assert 'CpuAbba451$Arm;' not in oldcall and 'CpuAbba451$Arm;' in newcall
oldperf=constructor_call(by_prefix(a,'runPerfNoHash426'))[2]
newperf=const_mask(by_prefix(b,'runPerfNoHash426'))
assert 'CpuAbba451$Arm;' not in oldperf and newperf[0]==0x80000
assert const_mask(by_prefix(b,'runCpuAbba451'))[0]==0x40000
bridge=methods('06e133c9b31e1d50','new')
default=by_prefix(bridge,'openManifest$default')
assert re.search(r'and-int/lit8 p6, p6, 0x10.*?const/4 p5, 0x0',default,re.S)
for name in ['prepare','prepareSynthetic390','preparePerf426']:
    assert '->openManifest$default(' in by_prefix(bridge,name)
fixed=by_prefix(bridge,'prepareCpu451')
assert 'CpuAbba451;->manifest(' in fixed and 'const/4 v5, 0x0' in fixed and 'const/4 v6, 0x1' in fixed and '->openManifest(' in fixed
f=methods('5da66b68089c3ce2','new')
ctor=next(v for k,v in f.items() if k.startswith('<init>(') and 'CpuAbba451$Arm;)V' in k)
assert re.search(r'->cpu451:Lcom/playforge/playforge/CpuAbba451\$Arm;.*?if-eqz.*?->getCpu\(\)I.*?const/16 v1, 0x8.*?->cpu:I',ctor,re.S)
run=f['run()Ljava/util/Map;']
for s in ['CpuAbba451;->requireAdmission(','->getFixedCpu451()Z','DirectConfig355;->write(','CpuAbba451;->config(','CpuAbba451;->requireCommand(','CpuAbba451;->measured(','PF451 diagnostic proof incomplete','PF421_ANDROID_LIVE_TERMINATION_FACTS','Unreviewed profile']:
    assert s in run,s
proof={'scope':'PF451 fixed synthetic CPU ABBA only; no game or FPS certification','old_residual_classes':sorted(old),'new_residual_classes':sorted(new),'normalized_relocation_resolution':resolved,'old_constructor_masks_plus_new_default_null':True,'new_fixed_bridge_only':True,'retained_false_path_cpu8':True,'confirmed_reviewed_inventory_sha256':pins['dex-inventory.json']}
(out/'method-review451.json').write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')
print('PF451_METHOD_REVIEW_36_DEBUG_WIDTH_EQUIVALENT_5_SCOPED_EXISTING_25_NEW_DEFAULTS_RETAINED_OK')
