#!/usr/bin/env python3
"""Strict approval of exact independently compiled diagnostics and reviewed retained DEX.
No broad class allowlist or ignored relocation failures."""
import hashlib,json,pathlib,re,sys
d,src,pins=map(pathlib.Path,sys.argv[1:])
p=json.loads((d/'dex-inventory.json').read_text())
r=json.loads(pins.read_text())
assert p["old_classes"]==9535 and p["new_classes"]==9553
assert p["exact_relocated_classes"]==577 and p["mapped_methods"]==1026
assert p["relocation_failures"]==[] or p["relocation_failures"]==0
assert len(p["exact_debug_remaps"])==69 and p["unchanged_semantic"]==[]
assert p["residual"]==r and len(r)==32
q=json.loads((d/'dex-relocation-proof.json').read_text())
assert q['failures']==[] and len(q['classes'])==577 and len(q['methods'])==1026
assert all(x['exact'] for x in q['classes']+q['methods'])
assert len({x['old'] for x in q['classes']})==len({x['new'] for x in q['classes']})==577
assert len({tuple(x['old']) for x in q['methods']})==len({tuple(x['new']) for x in q['methods']})==1026
sha=lambda s:hashlib.sha256(s.encode()).hexdigest()
texts={}
for n,v in r.items():
    x=(d/'class-diffs'/(v['key']+'.old')).read_text()
    y=(d/'class-diffs'/(v['key']+'.new')).read_text()
    assert sha(x)==v['old_sha256'] and sha(y)==v['new_sha256'],n
    texts[n.rsplit('/',1)[-1]]=(x,y)
    # Every residual has an exact complete old/new body pin and named method/field delta.
    assert v['methods'] or v['fields'],n
# Independent compiler proof replays precisely the source delta. Examine its
# old and new source branches and corresponding complete DEX bodies.
def S(name,old=False):return (src/('old-kotlin' if old else 'new-kotlin')/(name+'.kt')).read_text()
g=S('GameLibrary301'); oldg=S('GameLibrary301',True)
assert 'runDirectGame355(grant,docs,entry,graphicsOnly,zinkOnly)' in oldg
assert g.count('runDirectGame355(Uri.EMPTY,emptyList(),SyntheticFixture390.ENTRY,true,zinkOnly)')==1
assert g.count('runDirectGame355(grant,docs,entry,false,false)')==1
start=g.index('if(synthetic!=null) {');end=g.index('}else{',start)
assert 'stageCandidates' not in g[start:end] and 'Uri.EMPTY' in g[start:end]
assert 'val grant=Uri.parse(row.getString("grant"))' in g[end:] and 'stageCandidates(grant)' in g[end:]
b=S('AndroidDirectBridge355'); assert 'return openManifest(cacheDir,manifest,cancel,false)' in b
assert 'openManifest(cacheDir,SyntheticFixture390.manifest(fixture,cancel),cancel,true)' in b
assert 'if(syntheticNoReads390)throw IOException("Synthetic inventory forbids source read requests")' in b
assert 'directHeaders356.get()==0' in b and 'directStage356.get()=="CLEAN_EOF"' in b
m=S('MainActivity');assert 'grant==android.net.Uri.EMPTY && documents.isEmpty() && entry==SyntheticFixture390.ENTRY' in m
assert 'else AndroidDirectBridge355.prepare(contentResolver,cache,grant,documents,guard)' in m
f=S('FixedSession315');assert 'direct355.requireSyntheticNoReads390()' in f
assert 'if(graphicsDiagnostic360)SyntheticSession390.require().check()' in f
assert 'else LibraryLive328.attach()' in f
s=S('SyntheticSession390');assert 'const val OVERALL_MS=18L*60*1000' in s and 'const val PREP_MS=3L*60*1000' in s and 'const val BOOT_MS=10L*60*1000' in s
assert 'live.stop(live.token)' in s and 'LibraryLive328.detach(s.live)' in s
gcode=texts['GameLibrary301.smali'][1]
for marker in ('Landroid/net/Uri;->EMPTY:Landroid/net/Uri;','PF390-fixture.exe','->stageCandidates(Landroid/net/Uri;)Ljava/util/List;','->runDirectGame355:Lkotlin/jvm/functions/Function5;','->begin(Landroid/app/Activity;)Lcom/playforge/playforge/SyntheticSession390$State;'):
    assert marker in gcode,marker
# Actual generated branch worker has both distinct invocations; old SAF calls
# remain after the synthetic result/cleanup only, not in the synthetic branch.
method=re.search(r'(?ms)^\.method private static final handle\$lambda\$18\$0\([^\n]+\n.*?^\.end method$',gcode).group(0)
assert method.count('Lkotlin/jvm/functions/Function5;->invoke(')==2
assert method.index('Landroid/net/Uri;->EMPTY')<method.index('->stageCandidates(')
assert method.index('->end(Lcom/playforge/playforge/SyntheticSession390$State;)V')<method.index('->stageCandidates(')
for side in method.split('Lkotlin/jvm/functions/Function5;->invoke(')[:2]:
    print("PF390_ACTUAL_CALL_SITE",side[-1450:])
bc=texts['AndroidDirectBridge355$Companion.smali'][1];assert '->openManifest(Ljava/io/File;Lcom/playforge/playforge/DirectGameManifest355;Lkotlin/jvm/functions/Function0;Z)' in bc
for name,markers in (
 ('AndroidDirectBridge355.smali',('Synthetic inventory forbids source read requests','Synthetic source read/peer/close proof failed','requireSyntheticNoReads390()V')),
 ('MainActivity.smali',('->prepareSynthetic390','->prepare(Landroid/content/ContentResolver;','->verifySyntheticRaw338Source390')),
 ('FixedSession315.smali',('->requireSyntheticNoReads390()V','PF390_ANDROID_SYNTHETIC_ZERO_SELECTED_SOURCE_REQUESTS','->getStopRequested()Z')),
 ('SyntheticSession390$State.smali',('->stop(J)Z','PF390_SYNTHETIC_APP_OWNED_SOURCE_NO_SAF_SCAN','Synthetic inventory overall timeout (18 minutes)'))):
    x=texts[name][1]
    for mark in markers:assert mark in x,(name,mark)
print("PF390_STRICT_DEX_SOURCE_SCOPE_LEGACY_FULL_PINNING_SYNTHETIC_ZERO_READS_OK")
