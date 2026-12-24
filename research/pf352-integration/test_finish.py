#!/usr/bin/env python3
"""Replay all six transformed exact inventory/hash loops on synthetic archives.
No signed APK, no actual renderer payload substitution in these unit fixtures."""
import ast, pathlib, os, re, sys, tempfile, types
from patch_finish import transform, RENDERER, PIN, SIZE
f,a=map(pathlib.Path,sys.argv[1:3])
nf,na=transform(f.read_bytes(),a.read_bytes())
class Zip:
    def __init__(self,entries): self.entries=entries
    def namelist(self): return list(self.entries)
    def getinfo(self,n): return types.SimpleNamespace(file_size=self.entries[n][0])
def extract(s,tag):
    body=re.search(r"<<'"+tag+r"'\n(.*?)\n"+tag+r"\n",s,re.S).group(1)
    tree=ast.parse(body)
    prot=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=="protected"]
    ctx=[x for x in tree.body if isinstance(x,ast.With) and any(isinstance(k,ast.For) for k in x.body)]
    assert len(prot)==len(ctx)==1,tag
    rows=[]
    for x in ctx[0].body:
        rows.append(x)
        if isinstance(x,ast.For): break
    assert isinstance(rows[-1],ast.For)
    return compile(ast.Module(body=prot+rows,type_ignores=[]),tag,"exec")
other="lib/arm64-v8a/libplayforge_test.so"
otherlib="lib/arm64-v8a/libvirglrenderer.so"
asset="assets/diagnostic/control.bin"
oldhash="f"*64
with tempfile.TemporaryDirectory() as td:
    os.environ["RUNNER_TEMP"]=td
    root=pathlib.Path(td)/"pf348-renderer-evidence";root.mkdir()
    (root/"original-renderer-pin.txt").write_text(oldhash+"\n")
    cases=0
    for tag,script,added,name in [
      ("PY329",nf,{"assets/library330/trusted.bin","assets/library334/trusted.bin","assets/library338/trusted.bin"},None),
      ("PY330",nf,{"assets/library330/trusted.bin","assets/library334/trusted.bin","assets/library338/trusted.bin"},"assets/library330/trusted.bin"),
      ("PY331",nf,{"assets/library334/trusted.bin","assets/library338/trusted.bin"},None),
      ("PY334",nf,{"assets/library334/trusted.bin","assets/library338/trusted.bin"},"assets/library334/trusted.bin"),
      ("PY335",nf,{"assets/library338/trusted.bin"},None),
      ("PY",na,{"assets/library338/trusted.bin"},"assets/library338/trusted.bin")]:
        code=extract(script,tag)
        base={RENDERER:(123,oldhash),other:(500,"a"*64),otherlib:(300,"b"*64),asset:(400,"c"*64)}
        new={**base,RENDERER:(SIZE,PIN),**{k:(10,"d"*64) for k in added}}
        def check(label,old,now,pass_expected):
            global cases
            try:
                exec(code,{"old":Zip(old),"new":Zip(now),"digest":lambda z,n:z.entries[n][1],"name":name})
            except AssertionError:
                assert not pass_expected,(tag,label)
            else:
                assert pass_expected,(tag,label)
            cases+=1
        check("positive",base,new,True)
        check("wrong-old",{**base,RENDERER:(123,"0"*64)},new,False)
        check("wrong-new",base,{**new,RENDERER:(SIZE,"0"*64)},False)
        check("wrong-new-size",base,{**new,RENDERER:(SIZE-1,PIN)},False)
        check("unrelated-native-mutated",base,{**new,other:(500,"0"*64)},False)
        check("unrelated-virgl-mutated",base,{**new,otherlib:(300,"0"*64)},False)
        check("unrelated-asset-size",base,{**new,asset:(401,"c"*64)},False)
        check("missing-renderer-old",{k:v for k,v in base.items() if k!=RENDERER},new,False)
        check("missing-renderer-new",base,{k:v for k,v in new.items() if k!=RENDERER},False)
        check("missing-unrelated",base,{k:v for k,v in new.items() if k!=other},False)
        check("extra-unrelated",base,{**new,"assets/diagnostic/unapproved.bin":(1,"0"*64)},False)
        print("PF352_FINISH_LOOP_TEST",tag,"11/11")
    assert cases==66
    print("PF352_FINISH_ALL_EXACT_DELTA_CASES_PASS",cases)
