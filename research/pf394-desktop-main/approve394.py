#!/usr/bin/env python3
"""PF394 review exact independently compiled source and retained smali. No broad class allowlist."""
import hashlib,json,pathlib,re,sys
d,src,pins=map(pathlib.Path,sys.argv[1:])
p=json.loads((d/'dex-inventory.json').read_text());r=json.loads(pins.read_text())
assert p["old_classes"]==9562 and p["new_classes"]==9579
assert p["exact_relocated_classes"]==605 and p["mapped_methods"]==1060
assert p["relocation_failures"] in ([],0)
assert len(p["exact_debug_remaps"])==17 and p["unchanged_semantic"]==[]
assert p["residual"]==r and len(r)==27
q=json.loads((d/'dex-relocation-proof.json').read_text())
assert q['failures']==[] and len(q['classes'])==605 and len(q['methods'])==1060
assert all(x['exact'] for x in q['classes']+q['methods'])
assert len({x['old'] for x in q['classes']})==len({x['new'] for x in q['classes']})==605
assert len({tuple(x['old']) for x in q['methods']})==len({tuple(x['new']) for x in q['methods']})==1060
aliases=json.loads((d/'unmatched-old-collision-aliases.json').read_text())
assert len(aliases)==1 and aliases[0][0]==['UpdateCenterActivity','onCreate$lambda$9$0(Lcom/playforge/playforge/UpdateCenterActivity;Landroid/view/View;)V']
sha=lambda s:hashlib.sha256(s.encode()).hexdigest()
texts={}
for n,v in r.items():
    x=(d/'class-diffs'/(v['key']+'.old')).read_text()
    y=(d/'class-diffs'/(v['key']+'.new')).read_text()
    assert sha(x)==v['old_sha256'] and sha(y)==v['new_sha256'],n
    assert v['methods'] or v['fields'] or n.endswith('/UpdateCenterActivity$Companion.smali'),n
    texts[n.rsplit('/',1)[-1]]=(x,y)
def S(name,old=False):return (src/('old-kotlin' if old else 'new-kotlin')/(name+'.kt')).read_text()
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def methods(s):return {m[1].split()[-1]:m.group(0) for m in re.finditer(r"(?ms)^\.method ([^\n]+)\n(.*?)^\.end method[ \t]*$",s)}
for n in ('AndroidDirectBridge355','ApprovedUpdatePolicy','DesktopRoute393','GraphicsInventory360','GraphicsRoute391','MainActivity','SyntheticFixture390','SyntheticSession390','ZinkModule389'):
    assert S(n)==S(n,True),n

for name,expected in {
'DesktopModule393':'dfbabc9123dad798e6fc0221eef4391c6b46a26e42dec4bcefb6194effc59569',
'FixedSession315':'0b6254f7ed1db71b55f1998176d3c0f3bd891f052b5d024415909feb733586cc',
'GameLibrary301':'8c15e0ab03c4cbbf020c49ed71de03d8143e4568aff97939373942e5a5e94eed',
'DirectChoiceStyle394':'e99dad9a0dbc101e151642fca5cee2bdd555f8fabc1459adf55d1329807ce5c1',
'DesktopCallbackEvidence394':'02d8ed8da4013ccd005cbb9c783c726bbff504b4720ebb431db95a1560a2faef',
'DeltaPfd394':'2ec3386f2a27f1ebeb60dd2afd413968794a68e33f3e7818219cb3031033208c',
'OfflineDelta394':'266dc06229ccf80160e47189dd9b275011fe17096ccc9fe69c5c209fe6c6c778',
'UpdateCenterActivity':'f57b74712d9bc6e374394300bb4cf54f418c18c49d16bb92fccce0fa07acaa05',
'ApprovedUpdatePolicy':'eccc4435cf99275c2e600e810f26f88eb4fb172c2c6570b7b2863a28a9462427'
}.items():
    assert sha(S(name))==expected,name
for name,expected in {
'DesktopModule393':'da47906a747e19921b79065693f4f7ee12951b876dd0bea26d353e1bc166370c',
'FixedSession315':'97bad0c7da9015eed9b5f548d32c1552a3a04dd5763e9f3c30b0fe0f9a1e17f1',
'GameLibrary301':'d751116ae289ecf647d75e32dd2e49e9a06091d7448fe90fdc7c7200c528ca1d',
'UpdateCenterActivity':'a28ff0f4b88376a4a7f9ab21d9edebba7c04146626d40c827769dcdce286a183'
}.items():
    assert sha(S(name,True))==expected,name

# The five graphics classes are independently reviewed exact source/DEX.
for k,h in {
'b10dcfb2e0d7ed83':'362d2427c41495e75dd733a4d402ab861db5a0887a0ac0268178824e7ae74aae',
'5da66b68089c3ce2':'b24b4b88a2c062e4b12c9bd345253ea25fe56de1e459ffac171f29ce1acb78ef',
'424fdd3ec61a72e4':'0e64a1fb0cb03377c0a2a87c56b7606e5407986806b808833d47d74ba9f8f0f9',
'b2ca3aaa4e0140a5':'ccbb76a4bb62ea6a01845343b67611f49a382cafd838d7de9d6b1034fe193bb3',
'f28e0f2e2896499d':'cd04cf8629554f406999f39ef03e65d8a5f2dc37e73319ce9d6d021f7986ce1d'
}.items():
    assert sha((d/'class-diffs'/(k+'.diff')).read_text())==h,k
f=S('FixedSession315')
for token in ('private val desktop393:Boolean=false','direct355.requireSyntheticNoReads390()',
              'DesktopCallbackEvidence394.requireProof(raw)','DesktopRoute393.requireRoute(serial)',
              'DesktopRoute393.requireMatrix(serial)','PF394_ANDROID_WINE_D3D11_FL11_0_16_PIXEL_MATRIX_COMPLETE_NO_GAME_CERTIFICATION'):
    assert token in f,token
assert f.count('DesktopModule393.requireCurrent(activity,desktopModule)')==4
main=methods(texts['FixedSession315.smali'][1])['run()Ljava/util/Map;']
for token in ('->requireSyntheticNoReads390()V','DesktopCallbackEvidence394;->requireProof(Ljava/lang/String;)V',
              'DesktopRoute393;->requireRoute(Ljava/lang/String;)V','DesktopRoute393;->requireMatrix(Ljava/lang/String;)V',
              'PF390_ANDROID_SYNTHETIC_ZERO_SELECTED_SOURCE_REQUESTS','PF394_ANDROID_WINE_D3D11_FL11_0_16_PIXEL_MATRIX_COMPLETE_NO_GAME_CERTIFICATION'):
    assert token in main,token
assert main.count('DesktopModule393;->requireCurrent(')==4
g=S('GameLibrary301')
assert 'choices.check(normal.id)' in g and 'DirectChoiceStyle394.content(choices,listOf(normal,original,zink,desktop))' in g
assert g.count('runDirectGame355(grant,docs,entry,false,false,false)')==1
assert g.count('runDirectGame355(Uri.EMPTY,emptyList(),SyntheticFixture390.ENTRY,true,zinkOnly,desktopOnly)')==1
start=g.index('if(synthetic!=null) {');end=g.index('}else{',start)
assert 'stageCandidates' not in g[start:end] and 'Uri.EMPTY' in g[start:end]
assert 'val grant=Uri.parse(row.getString("grant"))' in g[end:] and 'stageCandidates(grant)' in g[end:]
module=texts['DesktopModule393.smali'][1]
for literal in ('com.playforge.diagnostics.desktop394','92713b8248910a096e02cb33bdba7a516ab005850c93382d3fb3ffe37f6764da',
                'dd11002cb60bbc17aaf05b42835960e0e529f94e5d275b345aa3a3eafcd6b663','libplayforge_qemu_desktop394.so','/data/app/','ZINK_DEBUG','norp','->getApkContentsSigners()','->lstat('):
    assert literal in module,literal
for denied in ('Ljava/net/','Landroid/content/ContentResolver;','->getFilesDir(','->getCacheDir(','Ljava/io/FileOutputStream;','Ljava/lang/Runtime;->exec'):
    assert denied not in module,denied
callback=texts['DesktopCallbackEvidence394.smali'][1]
for token in ('PF394_DESKTOP_OWNER_BOUND','PF394_DESKTOP_CREATE_RESULT','PF394_DESKTOP_CURRENT_RESULT','PF394_DESKTOP_VIRGL_INIT_BEGIN','PF394_DESKTOP_VIRGL_INIT_RETURN'):
    assert token in callback,token
print("PF394_EXACT_GRAPHICS_DESKTOP_ONLY_LEGACY_SOURCE_GUARDS_OK")

# Exact legacy semantic equality (debug annotations only).
def semantic(s):
    return '\n'.join(l for l in s.splitlines() if l.strip() and not re.match(r'^\s*\.(line|local|end local|restart local|prologue|epilogue)\b',l))
old,new=map(methods,texts['ApprovedUpdates.smali'])
for n in old:
    if n.startswith(('checkUpdate(','connect(','current(','download(','trusted(')):
        assert n in new and semantic(old[n])==semantic(new[n]),n
old,new=map(methods,texts['UpdateCenterActivity.smali'])
for n in old:
    if n.startswith(('installNow()','checkNow$lambda$0(','downloadNow$lambda$0(','downloadNow$lambda$0$0(','downloadNow$lambda$0$0$0(','work$lambda$0(','dp(','t(')):
        assert n in new and semantic(old[n])==semantic(new[n]),n
compold,compnew=texts['UpdateCenterActivity$Companion.smali']
assert 'LOCAL_DELTA_REQUEST' not in compold and 'LOCAL_DELTA_REQUEST' in compnew
assert all(semantic(v)==semantic(methods(compnew)[k]) for k,v in methods(compold).items())
assert len(methods(compold))==len(methods(compnew))
print("PF394_EXACT_LEGACY_UPDATE_NETWORK_AND_COMPANION_METADATA_OK")

for k,h in {"a0a61e2296b79106":"a3b97d0f75f4bbbb8d31395214ce0985eeb144f47ad3df23045643ea1b0dff5d","8d4237351769b5d4":"6132309dceb6a5b5a0e32855a526dfaf52e5e72dbe3439e1b87860e5e67ccf67","35183acc0d08355d":"2710f1b64b3081ab3816be0960439c9cd412f9b8679f059c0a9f6fe1143f4989","a8673195bc7c4e41":"62db39d96e1cf2fbc4dc02331e4506532d311c22aea220eb2d3f059672c6185f","67b547c4209db0c9":"5941277b69e8fd127e829b1b5ac990d69b0484ba8d0e51df1a5721d06d45e8ef","227ada1bdeca76d2":"0d98f1968f1f747aea35d8902f28f2c3d1c087c67bf95e085867d02035ecd377","5499627c2c1b2ae1":"ed028da3d21f42ff28ba6c00318347a058c8c04c2a49f5e305a15100f1dfded6","d3c4a7484e840b64":"4ed28e43fbda9f5db015fc39697813aff80f2c32227c26b335ec2020ca648600","e0895aa5d1de1d30":"615e04dafb47ee3f1e439a9c54e20b21368fb1f0d7e7e53778e373c0f71d2131","91f2658bdf735097":"2d563575a20c58dd91778d43e34757bfe499ee824fa5755d898f5f893fc41e16","3245754778bb70d0":"ea0636341b5f585a1fe79b196a73cae6837101b40d5d6fb33461ad227c813ee7","25db069b1406eae2":"f61e1912d66e24b1b158431716c9fb1bbcba08d9526e428da0d729b2bde539c9","2cb8b55af18de019":"b3bd661e7583072b772f4268eeddb7ba45df7315ead5f4d896920b09844df446","7bca7883dd2d6bad":"b75062d2a40de536e0950aecbd9253041d3252585047ab38c870aae07c031bec","1f29732183eafa95":"5b41c424db19ba52cd813825a845ab589f89bd03180ad065ca05aa5f3aa45be0","a85375e8d9110594":"11fca84af6153572d41cc80bc98623e2e942b9f59ec4c3775fa40a43457ff5ec","52ad7741a8a8e6dd":"41917e834d8d2a0055066e5745fd589424fbf5b4b563c17a8150982c4c74a72f","d61893e1a5ddaef8":"e0a71bdffa673793d555aaac0c5d7e1921f047370a4c0117c74a0d05bf73dd9b","9cb8eccf39c3ccd3":"dfc8b75bf0a9514545563c3fa9949f1160f0e343b25393f958046e6b35b6e64e","0581774f6c21c1c4":"7d72ba0a4b07033557c1064cdc3375914b1222254786acad3fc79ad5892ee241","5879c1a54e07dd3a":"af1660f3d87877c447a5189d0447903649f8994393cbd49cb738476921fe6e58","6521dd93854e0930":"169f328fd0ef9fbdf053d82e5657e6d7b99192eba068c9deeced842974aec244"}.items():
    assert sha((d/'class-diffs'/(k+'.diff')).read_text())==h,k
update=texts['UpdateCenterActivity.smali'][1]
for literal in ('android.intent.action.OPEN_DOCUMENT','android.intent.category.OPENABLE','android.intent.extra.LOCAL_ONLY','android.intent.action.VIEW','application/vnd.android.package-archive','OfflineDelta394;->prepare(','OfflineDelta394;->release(','Landroid/os/CancellationSignal;->cancel()V','Landroidx/core/content/FileProvider;->getUriForFile(','->startActivityForResult('):
    assert literal in update,literal
for token in ('Intent.ACTION_OPEN_DOCUMENT','Intent.EXTRA_LOCAL_ONLY, true','Intent.FLAG_GRANT_READ_URI_PERMISSION','startActivityForResult(intent, LOCAL_DELTA_REQUEST)','if (busy || workerBusy.get()) return','uri.scheme != "content"','offlineInstallerOpened = true','ApprovedUpdates.verify(this, apk, u)','hasWindowFocus()'):
    assert token in S('UpdateCenterActivity'),token
offline=texts['OfflineDelta394.smali'][1]
for literal in ('/data/app/','base.apk','approved-updates','pending.pfd','pending.apk','verified.apk','Landroid/system/Os;->lstat(','Landroid/system/Os;->poll(','Landroid/content/ContentResolver;->openFileDescriptor(','DeltaPfd394;->apply(','ApprovedUpdates;->verify(','->getPackageArchiveInfo(','->renameTo('):
    assert literal in offline,literal
for denial in ('Ljava/net/','Landroid/content/Intent;','->startActivity(','Ljava/lang/Runtime;->exec','->takePersistableUriPermission('):
    assert denial not in offline,denial
pfd=texts['DeltaPfd394.smali'][1]
assert '0x5f5e100L' in pfd and '0x7fffffffL' in pfd and '0x2000' in pfd
for denial in ('Ljava/net/','Landroid/','Ljava/lang/Runtime;->exec'):
    assert denial not in pfd
print("PF394_EXACT_LOCAL_DELTA_OFFLINE_BOUNDED_SAF_ORIGINAL_SIGNER_INSTALLER_OK")
print("PF394_STRICT_DEX_SOURCE_SCOPE_LEGACY_FULL_PINNING_SYNTHETIC_ZERO_READS_OK")
