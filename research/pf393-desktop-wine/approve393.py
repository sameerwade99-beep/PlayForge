#!/usr/bin/env python3
"""PF393 approval only of exact reviewed residual bytecode and independently compiled source."""
import hashlib,json,pathlib,re,sys
d,src,pins=map(pathlib.Path,sys.argv[1:])
p=json.loads((d/'dex-inventory.json').read_text());r=json.loads(pins.read_text())
assert p["old_classes"]==9553 and p["new_classes"]==9562
assert p["exact_relocated_classes"]==586 and p["mapped_methods"]==1036
assert p["relocation_failures"]==[] or p["relocation_failures"]==0
assert len(p["exact_debug_remaps"])==27 and p["unchanged_semantic"]==[]
assert p["residual"]==r and len(r)==16
q=json.loads((d/'dex-relocation-proof.json').read_text())
assert q['failures']==[] and len(q['classes'])==586 and len(q['methods'])==1036
assert all(x['exact'] for x in q['classes']+q['methods'])
assert len({x['old'] for x in q['classes']})==len({x['new'] for x in q['classes']})==586
assert len({tuple(x['old']) for x in q['methods']})==len({tuple(x['new']) for x in q['methods']})==1036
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
g=S('GameLibrary301');oldg=S('GameLibrary301',True)
assert 'choices.check(normal.id)' in g and 'val desktopOnly=choices.checkedRadioButtonId==desktop.id' in g
assert 'runDirectGame355(grant,docs,entry,false,false)' in oldg
assert g.count('runDirectGame355(grant,docs,entry,false,false,false)')==1
assert g.count('runDirectGame355(Uri.EMPTY,emptyList(),SyntheticFixture390.ENTRY,true,zinkOnly,desktopOnly)')==1
start=g.index('if(synthetic!=null) {');end=g.index('}else{',start)
assert 'stageCandidates' not in g[start:end] and 'Uri.EMPTY' in g[start:end]
assert 'val grant=Uri.parse(row.getString("grant"))' in g[end:] and 'stageCandidates(grant)' in g[end:]
for n in ('AndroidDirectBridge355','SyntheticSession390','SyntheticFixture390','GraphicsInventory360','ZinkModule389'):
    assert S(n)==S(n,True),n
m=S('MainActivity')
assert 'grant==android.net.Uri.EMPTY && documents.isEmpty() && entry==SyntheticFixture390.ENTRY' in m
assert 'else AndroidDirectBridge355.prepare(contentResolver,cache,grant,documents,guard)' in m
f=S('FixedSession315')
for token in ('private val desktop393:Boolean=false','(!(zink389||desktop393) || graphicsDiagnostic360)','direct355.requireSyntheticNoReads390()',
              'if(graphicsDiagnostic360)SyntheticSession390.require().check()','LibraryVirgl353.displayArgs(accelerated353).let{if(desktop393)DesktopRoute393.displayArgs(it) else it}',
              'verifyFile(engine, if (accelerated353) LibraryVirgl353.enginePin else enginePin, deadline)',
              'if(desktopModule!=null)File(desktopModule.directory,DesktopModule393.engineName) else engine',
              'if(desktop393)DesktopRoute393.requireRoute(serial) else LibraryVirgl353.requireRoute(routeSerial391)',
              'DesktopRoute393.requireMatrix(serial)'):
    assert token in f,token
assert f.count('DesktopModule393.requireCurrent(activity,desktopModule)')==4
# Executable legacy caller changes exactly new default bit, false register, and expanded constructor.
a,b=map(methods,texts['MainActivity.smali'])
for n in ("testFixedProfile309(I)Ljava/util/Map;","runPreparedGame317(Lkotlin/Pair;ZZZ)Ljava/util/Map;"):
    x=a[n]
    if n.startswith("test"):
        for old,new in ((".locals 27",".locals 28"),("const v25, 0x1fe00","const v26, 0x3fe00"),("const/16 v26, 0x0","const/16 v27, 0x0"),("const/16 v24, 0x0\n\n    move-object v7","const/16 v24, 0x0\n\n    const/16 v25, 0x0\n\n    move-object v7"),("{v7 .. v26}","{v7 .. v27}")):
            x=once(x,old,new)
    else:
        for old,new in ((".locals 24",".locals 25"),("const v22, 0x1c000","const v23, 0x3c000"),("const/16 v23, 0x0","const/16 v24, 0x0"),("const/16 v21, 0x0\n\n    move-object/from16 v14","const/16 v21, 0x0\n\n    const/16 v22, 0x0\n\n    move-object/from16 v14"),("{v4 .. v23}","{v4 .. v24}")):
            x=once(x,old,new)
    x=once(x,"Lcom/playforge/playforge/AndroidDirectBridge355;ZZILkotlin/jvm/internal/DefaultConstructorMarker;)V","Lcom/playforge/playforge/AndroidDirectBridge355;ZZZILkotlin/jvm/internal/DefaultConstructorMarker;)V")
    assert x==b[n],n
    print("PF393_EXACT_LEGACY_DEFAULT_DESKTOP_FALSE_DALVIK",n)
fixed=methods(texts['FixedSession315.smali'][1])
stub=next(v for n,v in fixed.items() if n.startswith("<init>") and "DefaultConstructorMarker" in n)
assert 'const/4 v3, 0x0' in stub and 'const/high16 v1, 0x20000' in stub and 'move/from16 v21, v3' in stub and 'move/from16 v21, p18' in stub
main=fixed['run()Ljava/util/Map;']
for mark in ('->desktop393:Z','->requireSyntheticNoReads390()V','->displayArgs(Ljava/util/List;)Ljava/util/List;',
             '->scope(Ljava/lang/String;Z)Ljava/lang/String;','->requireMatrix(Ljava/lang/String;)V',
             'PF393_ANDROID_WINE_D3D11_FL11_0_16_PIXEL_MATRIX_COMPLETE_NO_GAME_CERTIFICATION',
             '->requireRoute(Ljava/lang/String;)V','PF390_ANDROID_SYNTHETIC_ZERO_SELECTED_SOURCE_REQUESTS'):
    assert mark in main,mark
assert main.count('DesktopModule393;->requireCurrent(')==4
gm=methods(texts['GameLibrary301.smali'][1])
worker=next(v for n,v in gm.items() if n.startswith('handle$lambda$19$0('))
assert worker.count('Lkotlin/jvm/functions/Function6;->invoke(')==2
assert worker.index('Landroid/net/Uri;->EMPTY')<worker.index('->stageCandidates(')
assert worker.index('->end(Lcom/playforge/playforge/SyntheticSession390$State;)V')<worker.index('->stageCandidates(')
last=worker.rsplit('Lkotlin/jvm/functions/Function6;->invoke(',1)[0][-950:]
assert last.count('invoke-static/range {v16 .. v16}, Ljava/lang/Boolean;->valueOf(Z)')==3 and 'const/16 v16, 0x0' in last
print("PF393_ACTUAL_LEGACY_DIRECT_GAME_THREE_FALSE_FLAGS",last)
module=texts['DesktopModule393.smali'][1]
for literal in ('com.playforge.diagnostics.desktop392','15e3782c0fd30f7e1cc5163ff0a900e5a045858fc63c116762d024c5238786cb',
                '123c95f8365b72db94e89921daf51a0f5fa917154b866cb51ea21b4e11118733','libplayforge_qemu_desktop392.so','/data/app/','ZINK_DEBUG','norp','->getApkContentsSigners()','->lstat('):
    assert literal in module,literal
for denied in ('Ljava/net/','Landroid/content/ContentResolver;','->getFilesDir(','->getCacheDir(','Ljava/io/FileOutputStream;','Ljava/lang/Runtime;->exec'):
    assert denied not in module,denied
assert 'GL_ARB_derivative_control' in texts['DesktopRoute393.smali'][1]
assert 'PF360_GLXINFO_B_BEGIN' in texts['GraphicsRoute391.smali'][1]
print("PF393_STRICT_DEX_SOURCE_SCOPE_LEGACY_FULL_PINNING_SYNTHETIC_ZERO_READS_OK")
