#!/usr/bin/env python3
"""Replay the original signed PF355 Flutter source only, then verify authenticated source hashes.
No APK/compiler/native engine/guest build or signing. Disposable pristine 61769 checkout only.
Historical fragments execute only reviewed Dart mutations, with exact source blob and range pins."""
import argparse, ast, base64, hashlib, io, json, os, pathlib, re, runpy, subprocess, sys, tempfile, zipfile
from pathlib import Path
from replay_early395 import run as early_run
from replay_mid395 import run as mid_run
HERE=Path(__file__).resolve().parent
M=json.loads((HERE/"replay_manifest395.json").read_text())
BASE="61769cc1741aa584339620b0e190a48eeca24c05"
ORIGINAL="e13caf29592f0a538c320c12bdd104e1dc8a796f"
REPO="sameerwade99-beep/PlayForge"
RUNTIME="lib/features/runtime/presentation/runtime_tools_screen.dart"
GAME="lib/features/library/presentation/game_library_screen.dart"
LIVE="lib/features/library/presentation/library_live_328.dart"
TEST="test/game_library301_test.dart"
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def exact(p,digest):
    b=Path(p).read_bytes()
    if sha(b)!=digest:raise ValueError((str(p),sha(b),digest))
    return b
def fetch(item):
    # Authenticated repository path at historical commit, and exact independent Git blob.
    raw=subprocess.check_output(["gh","api",f"repos/{REPO}/contents/{item['path']}?ref={item['ref']}","--jq",".content"])
    b=base64.b64decode(raw)
    if blob(b)!=item["blob"]:raise ValueError(("source blob",item["path"],blob(b),item["blob"]))
    return b
def artifact(aid,run,digest,size):
    info=json.loads(subprocess.check_output(["gh","api",f"repos/{REPO}/actions/artifacts/{aid}"]))
    assert info["workflow_run"]["id"]==run and info["digest"]=="sha256:"+digest and not info["expired"] and info["size_in_bytes"]==size
    b=subprocess.check_output(["gh","api",f"repos/{REPO}/actions/artifacts/{aid}/zip"])
    assert len(b)==size and sha(b)==digest
    return zipfile.ZipFile(io.BytesIO(b))
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
def body_for(node,start):
    for field,value in ast.iter_fields(node):
        if isinstance(value,list):
            if any(isinstance(x,ast.stmt) and getattr(x,"lineno",-1)==start for x in value):
                return value
            for x in value:
                if isinstance(x,ast.AST):
                    found=body_for(x,start)
                    if found is not None:return found
        elif isinstance(value,ast.AST):
            found=body_for(value,start)
            if found is not None:return found
    return None
def nodes_for(source,ranges):
    tree=ast.parse(source)
    out=[]
    for start,end in ranges:
        seq=body_for(tree,start)
        assert seq is not None,("range start",start)
        selected=[n for n in seq if isinstance(n,ast.stmt) and start<=n.lineno<=end]
        assert selected and selected[0].lineno==start,("range selection",start,end)
        out.extend(selected)
    return out
def inventory():
    return {str(p):sha(p.read_bytes()) for folder in (Path("lib"),Path("test")) for p in folder.rglob("*.dart")}
def run_nodes(source,ranges,env,label,allowed=None):
    # Explicit ranges are independently pinned to source blob; omit native statements,
    # do not execute historical script's build entry point.
    before=inventory()
    module=ast.Module(body=nodes_for(source,ranges),type_ignores=[])
    exec(compile(module,label,"exec"),env,env)
    after=inventory()
    changed={p for p in before.keys()|after.keys() if before.get(p)!=after.get(p)}
    if allowed is not None:assert changed<=set(allowed),(label,changed,allowed)
    print(json.dumps({"stage":label,"changed":sorted(changed),"after":{p:after[p] for p in changed if p in after}},sort_keys=True))
def env_for(tmp,here):
    return {"Path":Path,"pathlib":pathlib,"re":re,"once":once,"tmp":tmp,"TEMP":tmp,
            "here":here,"HERE":here,"bundle":tmp/"src301","__file__":str(here/"source.py"),
            "__name__":"pf395_replay_fragment"}
def fmt(dart,*paths):
    subprocess.run([dart,"format",*paths],check=True)
def file_for(items,path):
    return next(x for x in items if x["path"]==path)
def heredoc(source,lineno):
    lines=source.splitlines(True)
    begin=max(i for i in range(lineno-1) if "<<'PY'" in lines[i])
    end=next(i for i in range(lineno-1,len(lines)) if lines[i].strip()=="PY")
    return "".join(lines[begin+1:end]),begin+1 # source body first line uses relative 1; absolute begin+2
def python_heredoc(source,tag):
    marker="<<'"+tag+"'"
    lines=source.splitlines(True)
    indices=[i for i,l in enumerate(lines) if marker in l]
    assert len(indices)==1,(tag,indices)
    begin=indices[0]
    end=next(i for i in range(begin+1,len(lines)) if lines[i].strip()==tag)
    return "".join(lines[begin+1:end])
def execute_dart_heredoc(source,tag,label):
    before=inventory()
    code=python_heredoc(source,tag)
    exec(compile(code,label,"exec"),{"Path":Path,"pathlib":pathlib,"re":re})
    after=inventory()
    assert all(k.startswith("test/") for k in before.keys()|after.keys() if before.get(k)!=after.get(k))
def section190(tmp):
    for item in M["early"]:
        s=fetch(item).decode()
        allowed=[RUNTIME]
        if item["n"]=="192": allowed += ["lib/features/runtime/presentation/forward_control_192_panel.dart","test/forward_control_192_panel_test.dart"]
        run_nodes(s,item["ranges"],env_for(tmp,tmp),f"PF{item['n']}_DART_ONLY",allowed)
def section269(tmp):
    for item in M["attachments"]:
        dest=tmp/item["dest"];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(fetch(item))
    for item in M["chain"]:
        n=item["n"];d=tmp/("src"+n);d.mkdir(exist_ok=True)
        s=fetch(item).decode()
        allowed=[RUNTIME]
        if n=="284":allowed+=["test/virgl284_test.dart"]
        if n=="301":allowed+=["lib/features/home/presentation/home_screen.dart","lib/features/settings/presentation/settings_screen.dart","test/engine_options_test.dart","test/widget_test.dart"]
        run_nodes(s,item["ranges"],env_for(tmp,d),f"PF{n}_DART_ONLY",allowed)
        if n=="271":
            Path("test/virgl271_test.dart").write_bytes((d/"test271.txt").read_bytes()+(d/"canvas271.dart").read_bytes())
        if n=="274":
            Path("test/virgl274_test.dart").write_bytes((d/"test274.txt").read_bytes()+(d/"raw274.dart").read_bytes())
def section_library(tmp,dart):
    for path in (GAME,TEST):
        Path(path).write_bytes(fetch(file_for(M["late"],path)))
    # library305.sh copied initial Dart files, changed native only in integrate.py,
    # then ran the exact two historical test heredocs and three format/fix passes.
    lib305=fetch(file_for(M["late"],".github/scripts/library-305.sh")).decode()
    execute_dart_heredoc(lib305,"PY","PF305_IMPORT_FIX")
    execute_dart_heredoc(lib305,"PYTEST","PF305_EXACT_TEST_FIXTURE")
    for _ in range(3):
        fmt(dart,GAME,TEST,RUNTIME,"test/engine_options_test.dart","test/virgl284_test.dart",
            "test/widget_test.dart","test/app_settings_store_test.dart","test/runtime_tools_screen_test.dart")
        subprocess.run([dart,"fix","--apply","--code=curly_braces_in_flow_control_structures"],check=True)
    base308=fetch(file_for(M["late"],".github/scripts/integrate-preview-308-base311.sh")).decode()
    code,offset=heredoc(base308,45)
    run_nodes(code,[[45-offset,117-offset]],env_for(tmp,tmp),"PF308_BASE311_DART_ONLY",[GAME,TEST])
    fmt(dart,GAME,TEST)
    for item in M["library"]:
        n=item["n"];s=fetch(item).decode()
        code,offset=heredoc(s,item["start"])
        ranges=[]
        if item.get("helper"):ranges.append([item["helper"]-offset,item["helper"]-offset])
        ranges.append([item["start"]-offset,item["end"]-offset])
        run_nodes(code,ranges,env_for(tmp,tmp),f"PF{n}_LIBRARY_DART_ONLY",[GAME,TEST])
        fmt(dart,GAME,*([TEST] if n!=325 else []))
    # PF328–330: specific live source replacements and one exact game/test transform.
    Path(LIVE).write_bytes(fetch(file_for(M["late"],"research/android-profile328/library_live_328.dart")))
    s=fetch(file_for(M["late"],"research/android-profile328/patch.py")).decode()
    run_nodes(s,[[23,23],[110,131]],env_for(tmp,tmp),"PF328_DART_ONLY",[GAME,TEST])
    fmt(dart,GAME,LIVE)
    Path(LIVE).write_bytes(fetch(file_for(M["late"],"research/android-profile329/library_live_328.dart")))
    Path("test/library_live_329_test.dart").write_bytes(fetch(file_for(M["late"],"research/android-profile329/library_live_329_test.dart")))
    fmt(dart,LIVE,"test/library_live_329_test.dart")
    Path(LIVE).write_bytes(fetch(file_for(M["late"],"research/android-profile330/library_live_328.dart")))
    fmt(dart,LIVE)
    # PF353 source gate pinned the preceding actual PF352 game library source.
    exact(GAME,"d8a464e48b46534d991a90e2b8103a5a1a516eadcfecf2ac0940758990e00b66")
def section338_340_352(tmp):
    # Exact 338 Dart transform only, native/guest pin checks were independently completed.
    s=fetch(file_for(M["late"],"research/android-profile338/patch338.py")).decode()
    ns=env_for(tmp,tmp)
    exec(compile(ast.Module(body=nodes_for(s,[[25,25],[211,211]]),type_ignores=[]),"PF338_DART_FUNCTIONS","exec"),ns,ns)
    p=Path(RUNTIME);p.write_text(ns["dart"](p.read_text()))
    # Exact PF340 source-only original integration, not the rest of Android build.
    d=tmp/"pf340-unified";d.mkdir()
    for f in ("integrate.py","unified_diagnostics_340.dart","panel.dart.inc","unified_diagnostics_340_test.dart"):
        (d/f).write_bytes(fetch(file_for(M["late"],"research/pf340-unified/"+f)))
    subprocess.run([sys.executable,"-B",str(d/"integrate.py")],check=True)
    # Recreate exact pinned PF345→352 manual UI integration generator as original workflow.
    stage=tmp/"pf345-integration"
    for item in M["gui"]:
        path=stage/item["path"];path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(fetch(item))
    generated=tmp/"pf343"/"integrate.py";generated.parent.mkdir()
    subprocess.run([sys.executable,"-B",str(stage/"research/pf345-android/prepare_integration.py"),str(generated)],check=True)
    for label in ("pf346-local-readback","pf347-readback","pf348-integration","pf349-integration","pf352-integration"):
        subprocess.run([sys.executable,"-B",str(stage/f"research/{label}/prepare_integration.py"),str(generated)],check=True)
    # Execute only exact generated one/ui functions, not native/guest/archive steps.
    source=generated.read_text();tree=ast.parse(source)
    functions=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name in ("one","ui")]
    assert {x.name for x in functions}=={"one","ui"}
    ns=env_for(tmp,generated.parent)
    exec(compile(ast.Module(body=functions,type_ignores=[]),str(generated),"exec"),ns,ns)
    p.write_text(ns["ui"](p.read_text()))
def final_pins():
    # Actual 353/355 protected-Dart source evidence, but final game replaced by the exact
    # separately authenticated generated compiler source. No reconstructed APK or native assets.
    z=artifact(17803246952,51671300098,"8fa56d0d2bd5420b55610291e41ca03dd4686d672bdec5b3e9e4c1f6d169c8d1",8150)
    pins=json.loads(z.read("protected-dart-source.json"))
    assert pins[RUNTIME]=="0426743832dc6fea166980e454237fa47868dee01b26c23119e52c64b284e745"
    direct={}
    for line in z.read("direct-dart.sha256").decode().splitlines():
        digest,path=line.split();direct[path]=digest
    assert direct[GAME]=="0c33811f256e76bd0e169e0cf7ccd316c82ddda493b306983fa676c08be27079"
    # Verify every untouched old Dart pin including tests before final exact game overlay.
    for path,digest in pins.items():
        if path!=GAME: exact(path,digest)
    Path("test/game_library353_viewport_test.dart").write_bytes(fetch(file_for(M["late"],"research/pf353-android/game_library353_viewport_test.dart")))
    Path("test/game_library355_direct_test.dart").write_bytes(fetch(file_for(M["late"],"research/pf355-direct-storage/game_library355_direct_test.dart")))
    z353=artifact(17780350673,51614592915,"524a2c13c51562540974018dba06439aaf6635b30fdf293d4a9fbe40a64a8a1f",156638)
    assert sha(z353.read("game_library_screen.dart"))==pins[GAME]
    z2=artifact(17811291750,51688934205,"1a5348168140ee8afca51904272555bdd3511b9e735314643ff40695744466ea",909773)
    b=z2.read(GAME); assert sha(b)==direct[GAME];Path(GAME).write_bytes(b)
    for p,d in direct.items(): exact(p,d)
    print("PF396_COMPLETE_AUTHENTICATED_PROTECTED_DART_PINS_OK",len(set(pins)|set(direct)))
def run(root,branding,dart,flutter,output):
    assert __debug__,"Historical assert guards are required"
    root=Path(root).resolve();branding=Path(branding).resolve();output=Path(output).resolve()
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==BASE
    before_native={str(p.relative_to(root)):sha(p.read_bytes()) for p in (root/"android").rglob("*") if p.is_file()}
    early_run(root,branding,apply=True)
    old=os.getcwd()
    with tempfile.TemporaryDirectory(prefix="pf396-replay-") as name:
        tmp=Path(name)
        os.chdir(root)
        try:
            section190(tmp)
            subprocess.run([flutter,"pub","get"],check=True)
            # Original dependencies/toolchain; reject unintended upgrades.
            lock=Path("pubspec.lock").read_text()
            assert re.search(r"(?ms)^  material_ui:\n.*?^    version: \"1\.14\.0\"",lock)
            assert re.search(r"(?ms)^  intl:\n.*?^    version: \"0\.20\.3\"",lock)
            mid_run(root,dart)
            section269(tmp)
            section_library(tmp,dart)
            section338_340_352(tmp)
            final_pins()
            inv=inventory()
            output.parent.mkdir(parents=True,exist_ok=True)
            output.write_text(json.dumps({"original_run":51688934205,"original_head":ORIGINAL,"dart_sha256":inv},indent=2,sort_keys=True))
        finally:
            # Preserve source-only checkpoint for exact failure diagnosis; never an APK.
            import shutil
            checkpoint=output.parent/"last-source-checkpoint"
            checkpoint.mkdir(parents=True,exist_ok=True)
            for folder in ("lib","test","assets"):
                if Path(folder).is_dir():shutil.copytree(folder,checkpoint/folder,dirs_exist_ok=True)
            for name in ("pubspec.yaml","pubspec.lock","analysis_options.yaml"):
                if Path(name).is_file():shutil.copy2(name,checkpoint/name)
            os.chdir(old)
    after_native={str(p.relative_to(root)):sha(p.read_bytes()) for p in (root/"android").rglob("*") if p.is_file()}
    assert before_native==after_native,"Native source or assets changed in Dart-only replay"
    print("PF396_HISTORICAL_FLUTTER_SOURCE_REPLAY_OK")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root");p.add_argument("--branding-zip",required=True);p.add_argument("--dart",required=True);p.add_argument("--flutter",required=True);p.add_argument("--proof",required=True)
    a=p.parse_args();run(a.root,a.branding_zip,a.dart,a.flutter,a.proof)
