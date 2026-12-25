#!/usr/bin/env python3
"""PF395 strict approval of retained compiled DEX and exact reviewed source."""
import hashlib,json,pathlib,re,sys
d,src,pins=map(pathlib.Path,sys.argv[1:])
p=json.loads((d/'dex-inventory.json').read_text());r=json.loads(pins.read_text())
assert p["old_classes"]==9579 and p["new_classes"]==9591
assert p["exact_relocated_classes"]==612 and p["mapped_methods"]==1073
assert p["relocation_failures"] in ([],0)
assert len(p["exact_debug_remaps"])==69
assert p["unchanged_semantic"]==["com/playforge/playforge/SyntheticSession390.smali","com/playforge/playforge/UpdateCenterActivity.smali"]
assert p["residual"]==r and len(r)==27
q=json.loads((d/'dex-relocation-proof.json').read_text())
assert q['failures']==[] and len(q['classes'])==612 and len(q['methods'])==1073
assert all(x['exact'] for x in q['classes']+q['methods'])
assert len({x['old'] for x in q['classes']})==len({x['new'] for x in q['classes']})==612
assert len({tuple(x['old']) for x in q['methods']})==len({tuple(x['new']) for x in q['methods']})==1073
assert json.loads((d/'unmatched-old-collision-aliases.json').read_text())==[]
assert any(x['old'].endswith("SyntheticSession390$$ExternalSyntheticBackportWithForwarding0.smali") and x['new'].endswith("SelectedDesktopSession395$$ExternalSyntheticBackportWithForwarding0.smali") for x in q['classes'])
for n in ("handle$lambda$10(","handle$lambda$11("):
    assert any(x['old'][0]==x['new'][0]=="GameLibrary301" and x['old'][1].startswith(n) and x['old']==x['new'] for x in q['methods'])
sha=lambda s:hashlib.sha256(s.encode()).hexdigest()
texts={}
for n,v in r.items():
    x=(d/'class-diffs'/(v['key']+'.old')).read_text()
    y=(d/'class-diffs'/(v['key']+'.new')).read_text()
    assert sha(x)==v['old_sha256'] and sha(y)==v['new_sha256'],n
    assert v['methods'] or v['fields'],n
    texts[n.rsplit('/',1)[-1]]=(x,y)
def S(name,old=False):return (src/('old-kotlin' if old else 'new-kotlin')/(name+'.kt')).read_text()
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def methods(s):return {m[1].split()[-1]:m.group(0) for m in re.finditer(r"(?ms)^\.method ([^\n]+)\n(.*?)^\.end method[ \t]*$",s)}
def semantic(s):
    return '\n'.join(l for l in s.splitlines() if l.strip() and not re.match(r'^\s*\.(line|local|end local|restart local|prologue|epilogue)\b',l))
for n in ('AndroidDirectBridge355','ApprovedUpdatePolicy','DeltaPfd394','DesktopCallbackEvidence394','DesktopModule393','GraphicsRoute391','OfflineDelta394','SyntheticFixture390','SyntheticSession390','UpdateCenterActivity','ZinkModule389'):
    assert S(n)==S(n,True),n
for name,expected in {
'DesktopGameRoute395':'3f27b749ed08160feacdd6723c6b36381d747e17d9fe347808beb2646664e4b1',
'DesktopRoute393':'6f5a56bea850a797da9ae9a8b27712fa83ccf82db9075ebbf66c3f1da79d7230',
'DirectChoiceStyle394':'f618fc05a36b660eee7206f02f3e274b27846b86b607bf56d5e2cbf0aebb6970',
'FixedSession315':'5649f9cfd47d28dd64d16495fdb33e4f0ddeef316c88efca43e53f818c1a2e99',
'GameLibrary301':'abf8c048e29739dd930ff072a1da6a16db76f1ad1099c13fa517f1654cb63890',
'GraphicsInventory360':'334637c67b6a17994a2b5f5609776f819424dcdd91ab099fa9b1de13455c4b58',
'MainActivity':'f3ef747a3ae6cfe3f012a72ad295fd77850e120bdbedfbcad7f4b4a732db0201',
'SelectedDesktopSession395':'98a622f784dac6cf53d58d11e1345d04817a283b902f92dd6202767bce42f8ec'
}.items():assert sha(S(name))==expected,name
for name,expected in {
'DesktopRoute393':'4b73491d584fce58463f2ea8cd4d001b6b4e24ef15d7ff2758bbcaa2b7076996',
'DirectChoiceStyle394':'e99dad9a0dbc101e151642fca5cee2bdd555f8fabc1459adf55d1329807ce5c1',
'FixedSession315':'0b6254f7ed1db71b55f1998176d3c0f3bd891f052b5d024415909feb733586cc',
'GameLibrary301':'8c15e0ab03c4cbbf020c49ed71de03d8143e4568aff97939373942e5a5e94eed',
'GraphicsInventory360':'87bee92129436f2c2956f812863450da10067dc55a13c42ec8968d5d65bb9a72',
'MainActivity':'969ebe7751a2086ccff09d8d95ae01aceeac5204703b1a63505bce0653a01589'
}.items():assert sha(S(name,True))==expected,name

for k,h in {"922b1636f06164e4":"779efe7897bd551837432fcd1fe200591f479121a91c928bff8ba47565b2c266","7a5ebc95fc415078":"4e2334e2cb1c39fc51bc95869b471345ec407c9369fdc8e429c3bec3030fbc5f","f28e0f2e2896499d":"e4f38869aaf38556691234ed55d090861d82ffa7fa17f7aa67e96f4e411183dc","5da66b68089c3ce2":"fb3b308824c72a598888e8384b6d12e03ec440667dbb1eb1843051b96c1bfee5","4f3002b58e6a9002":"e21f14f546d3b08e995414dbd08f9ce48867d1f3b3cc38c8b43a264e184c3ac7","d8f70ad85bea47f0":"a799f49ed155d0a89a56a5fa003dcf6e3c4d854911fb106e514920f73883f594","b3bf495f9ebdd352":"b10475869f9cdd47e85a649c729c2a3ea89d84f6d2dc66e8f5802ec4f314c107","1282d9f7a814b6d4":"d4443ba863c4dc3be80b56b0601aa5da07e4cdafb19f6b243a61b3ae3cdea609","6aed8123090e2034":"6a4489c818157ac79b8d72eca383425898143d8b50d651411f70cac237a649e5","913e022b2a50fb8e":"103a27637717b1aef020949df344eecb0545357154bbaac3ff68c221ecf5b82f","ce620087f9c8ad9c":"831334c42c912e22dc1a788176ac5b912d3b8fc5eafafeee16c96ee4ecd2ded4","424fdd3ec61a72e4":"c079bb9ba7c5f687d5d93382917a4a404f94ac8aedd640f6422563ca291a0b77","c5fa21c95eeb9f7d":"f9bc125b7ef38f7845de8008196708655a8fbad53f25074e7826ae799a6c5f03","29bf3c8299f15133":"8282ceceb4f3be493be412c3c4c08eae1a97e8b6f0f24edd9d56722a792f9580","d22eb20c423b331b":"83e029724eb0c0e4cf40ffb521fc3385f3bdaa9f82fe4068c713447169db4fdb","e4a3adab73192000":"429b7406e104fcf93fd4acef684edf80b04b62d5ac0591029c0fd6f66df81313","a26f845abfc993b7":"ded41d5784b65f9ddfdf797b78ffea36090035ac7ee34d9e19992d2176541ca0","91f2ea75b1eeb3c9":"3466c6ed5712fc28eda8bd2a1d0c8430bf018866605495c21cbfbf544a05d556","a9268321db1588f6":"2d15a696e23110ff58d18d99bbaad6fca55ea3bd87e0b7c2ae6f4905e3354f3e","2a2f754624962e44":"99300fffcdcd4a5377844e76308637d9846a1196025430e9237501a4b73c6255","73f6cf3c1fd3e311":"7281a242972eabeea7f0578b89c506db89554da2889f2b857e1fc16a72830394","38313e0455bed827":"74e2ea849be1fbff2bd9e3cb9c51175d5bebfe973a760bf9017e0488542a16c3","9768476cead3ec7b":"e3222b9a09566262338a8ff165bbf39307fff4589653dd8bba0d4194d7a4a6c5","c788dca08504d18b":"32a04bdacaf186c1d47518125eb9625ce226315f55c357df0bf21cbf35db2727","680d5cbfa391c175":"55275ebc20c11c4b60796098cc9fd1a51db875b80f697a9fbfc6d198a56f5cd6","6c9150295a78caec":"82ffb69fc1d0b091d4e6a0df2e9e46b8f03a18fdaeaa73761d95fe170f18191e","12e92ccfd9a84419":"a233c745f9041959f4e530c60e2ff69b8dfced97cebd7362e770b8d20375948a"}.items():
    assert sha((d/'class-diffs'/(k+'.diff')).read_text())==h,k
# Original module and root/transport proofs have not changed.
g=S('GameLibrary301');f=S('FixedSession315');m=S('MainActivity')
assert 'choices.check(normal.id)' in g
for token in ('choices.checkedRadioButtonId!=normal.id && choices.checkedRadioButtonId!=desktopGame.id','choices.checkedRadioButtonId==desktop.id || choices.checkedRadioButtonId==desktopGame.id','runDirectGame355(Uri.EMPTY,emptyList(),SyntheticFixture390.ENTRY,true,zinkOnly,desktopOnly)','runDirectGame355(grant,docs,entry,false,false,desktopOnly)','8 vCPU, 4 GiB guest RAM, 1280x720 guest desktop','Saved per-game CPU/RAM/resolution settings are not applied','Steam/Rockstar authentication and online play are not supported'):
    assert token in g,token
start=g.index('if(synthetic!=null) {');end=g.index('}else{',start)
assert 'stageCandidates' not in g[start:end] and 'Uri.EMPTY' in g[start:end]
assert 'DesktopModule393.verify(activity)' in g[end:] and g.index('DesktopModule393.verify(activity)',end)<g.index('stageCandidates(grant)',end)
assert 'val grant=Uri.parse(row.getString("grant"))' in g[end:] and 'check(checkGrant(grant))' in g[end:]
assert 'AndroidDirectBridge355.Document(path,bytes,c.uri)' in g[end:]
for token in ('grant==android.net.Uri.EMPTY && documents.isEmpty() && entry==SyntheticFixture390.ENTRY','else AndroidDirectBridge355.prepare(contentResolver,cache,grant,documents,guard)','bridge.requireWin64Entry(entry)','DirectConfig355.requireMemory','PowerManager.THERMAL_STATUS_SEVERE','wineCandidateBusy.set(false)'):
    assert token in m,token
for token in ('private val desktop393:Boolean=false','direct355.requireSyntheticNoReads390()','DesktopGameRoute395.requireRoute(raw,serial)','DesktopRoute393.requireMatrix(serial)','SelectedDesktopSession395.require().check()',
              'PLAYFORGE_FIXED_SYNC_IO','PLAYFORGE_DATA_DISK_PATH','"-nic", "none"','LibraryVirgl353.requireRoute(routeSerial391)'):
    assert token in f,token
assert f.count('DesktopModule393.requireCurrent(activity,desktopModule)')==4
print("PF395_EXACT_SOURCE_DEFAULT_SYNTHETIC_SELECTED_BOUNDARIES")

# Original desktop matrix semantics unchanged; only select desktop-specific
# report parser via literal true. Non-desktop one-argument wrapper passes false.
old,new=map(methods,texts['DesktopRoute393.smali'])
name="requireMatrix(Ljava/lang/String;)V"
x=once(old[name],"    invoke-virtual {v0, p1}, Lcom/playforge/playforge/GraphicsInventory360;->report(Ljava/lang/String;)Ljava/lang/String;",
    "    const/4 v1, 0x1\n\n    invoke-virtual {v0, p1, v1}, Lcom/playforge/playforge/GraphicsInventory360;->report(Ljava/lang/String;Z)Ljava/lang/String;")
assert x==new[name]
inventory=methods(texts['GraphicsInventory360.smali'][1])
wrapper=inventory['report(Ljava/lang/String;)Ljava/lang/String;']
assert 'const/4' in wrapper and '0x0' in wrapper and '->report(Ljava/lang/String;Z)Ljava/lang/String;' in wrapper
for token in ('Memory info (GL_ATI_meminfo):','Memory info (GL_NVX_gpu_memory_info):',' - total: [0-9]{1,10} MB, largest block: [0-9]{1,10} MB','4.6 (Core Profile) Mesa 25.2.8','4.60'):
    assert token in texts['GraphicsInventory360.smali'][1],token
fixed=methods(texts['FixedSession315.smali'][1]);main=fixed['run()Ljava/util/Map;']
for token in ('DesktopGameRoute395;->requireSelection(ZZZZ)V','DesktopGameRoute395;->requireRoute(Ljava/lang/String;Ljava/lang/String;)V',
              '->requireSyntheticNoReads390()V','DesktopRoute393;->requireMatrix(Ljava/lang/String;)V',
              'LibraryVirgl353;->requireRoute(Ljava/lang/String;)V','PF395_ANDROID_SELECTED_GAME_DESKTOP_ROUTE_VERIFIED_NO_GAME_CERTIFICATION',
              'PF390_ANDROID_SYNTHETIC_ZERO_SELECTED_SOURCE_REQUESTS','PF394_ANDROID_WINE_D3D11_FL11_0_16_PIXEL_MATRIX_COMPLETE_NO_GAME_CERTIFICATION'):
    assert token in main,token
assert main.count('DesktopModule393;->requireCurrent(')==4
assert 'SelectedDesktopSession395$State;->check()V' in fixed['checkDeadline(JJ)V']
game_route=texts['DesktopGameRoute395.smali'][1]
for token in ('PF394_DESKTOP_OWNER_BOUND','PF394_DESKTOP_VIRGL_INIT_BEGIN','PF394_DESKTOP_VIRGL_INIT_RETURN','PF315_GUEST_EXEC_BEGIN',
              'DesktopCallbackEvidence394;->requireProof(Ljava/lang/String;)V','PF360_ONLY_FIXED_SYNTHETIC_EXECUTABLE','PF360_D3D_MATRIX_BEGIN','PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED',
              'Desktop callback marker outside trusted pre-execution boundary'):
    assert token in game_route,token
print("PF395_EXACT_DESKTOP_REPORT_AND_PREEXEC_CALLBACK_SOURCE_SCOPE_OK")

# Source/DEX lifecycle gate: only the selected route receives cancellation.
mm=methods(texts['MainActivity.smali'][1])
assert 'SelectedDesktopSession395;->stopActiveOnBackground()V' in mm['onStop()V']
for token in ('->destroyForcibly()','->onStop()V','->linuxBootForeground:Z'):
    assert token in mm['onStop()V'],token
state=methods(texts['SelectedDesktopSession395$State.smali'][1])
for token in ('LibraryLive328;->stop(J)Z','CancellationSignal;->cancel()V'):
    assert token in state['stop()V'],token
for token in ('CancellationSignal;->isCanceled()Z','->isFinishing()Z','->isDestroyed()Z','->deadline:J','->prepDeadline:J','->getStopRequested()Z'):
    assert token in state['check()V'],token
assert 'SelectedDesktopSession395$State;->stop()V' in methods(texts['SelectedDesktopSession395.smali'][1])['stopActiveOnBackground()V']
gl=methods(texts['GameLibrary301.smali'][1])
stage=gl['stageCandidates(Landroid/net/Uri;Landroid/os/CancellationSignal;Lkotlin/jvm/functions/Function0;)Ljava/util/List;']
for token in ('ContentResolver;->query(Landroid/net/Uri;[Ljava/lang/String;Ljava/lang/String;[Ljava/lang/String;Ljava/lang/String;)','ContentResolver;->query(Landroid/net/Uri;[Ljava/lang/String;Ljava/lang/String;[Ljava/lang/String;Ljava/lang/String;Landroid/os/CancellationSignal;)'):
    assert token in stage,token
    assert token in next(v for k,v in gl.items() if k.startswith('handle$lambda$20$0(')),token
default=gl['stageCandidates$default(Lcom/playforge/playforge/GameLibrary301;Landroid/net/Uri;Landroid/os/CancellationSignal;Lkotlin/jvm/functions/Function0;ILjava/lang/Object;)Ljava/util/List;']
assert 'const/4 p2, 0x0' in default and '0x4' in default
print("PF395_STRICT_DEX_SOURCE_SCOPE_LEGACY_FULL_PINNING_SYNTHETIC_ZERO_READS_OK")
