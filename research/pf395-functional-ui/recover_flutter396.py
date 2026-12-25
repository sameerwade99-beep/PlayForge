#!/usr/bin/env python3
"""PF396 direct recovery of exact retained signed Flutter sources, using approved PF353
source replay producer plus PF355 final Dart overlay. Cross-check independent full replay checkpoint.
No APK packaging, no native build or guest assets. Disposable pristine historical checkout."""
import argparse, base64, hashlib, io, json, os, pathlib, re, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
REPO="sameerwade99-beep/PlayForge"
BASE="61769cc1741aa584339620b0e190a48eeca24c05"
GAME="lib/features/library/presentation/game_library_screen.dart"
RUNTIME="lib/features/runtime/presentation/runtime_tools_screen.dart"
HOME="lib/features/home/presentation/home_screen.dart"
MANIFEST=[
  {
    "path": ".github/workflows/preview-352-virgl.yml",
    "ref": "71a9aa4a8a9491ddc097f09e98e8c5f73b4ceb55",
    "dest": "old-workflow.yml",
    "blob": "0540f37acf2836eb43504d0f8248f33c4e50b367"
  },
  {
    "path": ".github/scripts/restricted-preview-315.sh",
    "ref": "71a9aa4a8a9491ddc097f09e98e8c5f73b4ceb55",
    "dest": "restricted.sh",
    "blob": "dcb14fcb8bb4d89845ffe0a5845c2d350d835a95"
  },
  {
    "path": ".github/scripts/preview-223-vulkan-surface-reviewed.sh",
    "ref": "11a5eb84460484bbd0f5165b311c056d7805aa73",
    "dest": "vulkan.sh",
    "blob": "accab0ef7b5d67ed14a0f02b929156d14847f664"
  },
  {
    "path": ".github/scripts/library-305.sh",
    "ref": "71a9aa4a8a9491ddc097f09e98e8c5f73b4ceb55",
    "dest": "library305.sh",
    "blob": "87680d2e3f1e7ae46bc82ac56e6ad15f5f4b2ec1"
  },
  {
    "path": ".github/scripts/integrate-preview-192.py",
    "ref": "d0347c6a3d1650f6a44cb088af6a67b633b0d356",
    "dest": "forward.py",
    "blob": "89fabf9c86528bfbd6134445207fb98c95e99338"
  },
  {
    "path": "research/options301/integrate301.py",
    "ref": "71adc64aba6d09ec5a036cd2482d51340eb3a26b",
    "dest": "options301.py",
    "blob": "52ef0885478586a6a6be718a9bb1dc7ec0a8507e"
  },
  {
    "path": "research/pf353-android/prepare_flutter_replay.py",
    "ref": "a13749a2883da0f15acd2f582108ed122e806486",
    "dest": "prepare_flutter_replay.py",
    "blob": "81bf90e83bcdff42a0a7b4be0ec415d91a8723db"
  },
  {
    "path": "research/pf353-android/game_library353_viewport_test.dart",
    "ref": "e13caf29592f0a538c320c12bdd104e1dc8a796f",
    "dest": "game_library353_viewport_test.dart",
    "blob": "8aa84749c3d993c2bcbd87955edbd8c6570b634d"
  },
  {
    "path": "research/pf355-direct-storage/game_library355_direct_test.dart",
    "ref": "e13caf29592f0a538c320c12bdd104e1dc8a796f",
    "dest": "game_library355_direct_test.dart",
    "blob": "c1e05353d24b7b4be2e524cabdf7f45d9d72a0b2"
  }
]
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def fetch(i):
    b=base64.b64decode(subprocess.check_output(["gh","api",f"repos/{REPO}/contents/{i['path']}?ref={i['ref']}","--jq",".content"]))
    assert blob(b)==i["blob"],i["path"]
    return b
def artifact(aid,size,digest,run=None):
    info=json.loads(subprocess.check_output(["gh","api",f"repos/{REPO}/actions/artifacts/{aid}"]))
    assert info["size_in_bytes"]==size and not info["expired"] and info["digest"]=="sha256:"+digest
    if run is not None:assert info["workflow_run"]["id"]==run
    b=subprocess.check_output(["gh","api",f"repos/{REPO}/actions/artifacts/{aid}/zip"])
    assert len(b)==size and sha(b)==digest
    print("PF396_ARCHIVE_PIN_OK",aid,info["workflow_run"]["id"],digest)
    return zipfile.ZipFile(io.BytesIO(b))
def unpack(z,d):
    d.mkdir()
    for info in z.infolist():
        p=d/info.filename
        assert p.resolve().is_relative_to(d.resolve()) and not p.is_symlink(),info.filename
        if info.is_dir():p.mkdir(parents=True,exist_ok=True)
        else:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(info))
def canonical(b,dart):
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"source.dart";p.write_bytes(b)
        subprocess.run([dart,"format",str(p)],check=True,capture_output=True)
        return p.read_bytes()
def exactly(path,digest):
    b=Path(path).read_bytes();assert sha(b)==digest,(path,sha(b),digest)
    return b
def crosscheck(checkpoint,dart,producer,archive):
    # This independent full historical replay succeeded through the last source stage.
    # Its archive contained the actual source tree before the previous-format checkpoint.
    missing='''              Card(
                  child: ListTile(
                leading: const Icon(Icons.speed),
                title: Text(
                    t('اختبار Vulkan المباشر', 'Native Vulkan Surface test')),
                subtitle: Text(t('اختبار رسومي ثابت مستقل دون تشغيل الألعاب',
                    'Fixed native Vulkan test; no game execution')),
                onTap: _busy ? null : () => _x11('testVulkanSurface'),
              )),
'''
    assert "Native Vulkan Surface test" in producer and "testVulkanSurface" in producer
    full=checkpoint.read("last-source-checkpoint/"+RUNTIME).decode()
    actual=Path(RUNTIME).read_bytes()
    assert sha(actual)=="0426743832dc6fea166980e454237fa47868dee01b26c23119e52c64b284e745"
    text=actual.decode()
    assert text.count(missing)==1 and text.replace(missing,"",1)==full, "RuntimeTools difference is not exactly original missing Vulkan card"
    assert actual==archive.read("android338-source/runtime_tools_screen.dart")
    results={RUNTIME:"exact archived source; independent replay differs only one audited historical Vulkan card"}
    for f in Path("lib").rglob("*.dart"):
        name=str(f)
        if name in (RUNTIME,GAME):continue
        old=checkpoint.read("last-source-checkpoint/"+name)
        new=f.read_bytes()
        if old==new:results[name]="exact"
        else:
            assert canonical(old,dart)==canonical(new,dart),("non-format source difference",name,sha(old),sha(new))
            results[name]="formatter-equivalent"
    return results
def run(root,branding,dart,flutter,output):
    root=Path(root).resolve();branding=Path(branding).resolve();output=Path(output).resolve()
    assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==BASE
    proof=output.parent;proof.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="pf396-archive-") as td:
        d=Path(td)
        signed=artifact(17780451622,101542,"8d2c3a344acb55ae103f1211c6d87c46679a521f3d42c8190cea40dadfb59d24")
        old=artifact(17776778878,156584,"4e81ab8247be0e88cb28873e9244e0b3635db8542cd918b9ca37c6906aecf050")
        new=artifact(17780350673,156638,"524a2c13c51562540974018dba06439aaf6635b30fdf293d4a9fbe40a64a8a1f",51614592915)
        for name,z in (("signed",signed),("old",old),("new",new)):unpack(z,d/name)
        for name,digest in json.loads(signed.read("inventory.json")).items():
            assert sha(signed.read(name))==digest,name
        for part in ("old","new"):
            subprocess.run(["sha256sum","-c","SHA256SUMS"],cwd=d/part,check=True)
        for i in MANIFEST: (d/i["dest"]).write_bytes(fetch(i))
        # Exact previous PF353 source-only workflow producer; it reads old/new native
        # source pins for equality but writes only Dart files. No native compiler.
        subprocess.run([sys.executable,"-B",str(d/"prepare_flutter_replay.py"),str(d)],cwd=root,check=True)
        os.chdir(root)
        with zipfile.ZipFile(io.BytesIO(exactly(branding,"1cfda9351c8b1b3a261ce656479cca5e591edc603f8b11b0c6db2cb6034b05bd"))) as bz:
            b=bz.read("cover.png");assert sha(b)=="72a1c0afec17ae2862dfc1c45ad48fa45d10ec0b89e244d2a9cc054a054c3d9d"
            cover=Path("assets/branding/cover.png");cover.parent.mkdir(parents=True,exist_ok=True);cover.write_bytes(b)
        Path("test/game_library353_viewport_test.dart").write_bytes((d/"game_library353_viewport_test.dart").read_bytes())
        # Match the original authenticated source hashes before applying the exact
        # recorded formatter/brace-only engine test transformation.
        p355=artifact(17803246952,8150,"8fa56d0d2bd5420b55610291e41ca03dd4686d672bdec5b3e9e4c1f6d169c8d1",51671300098)
        original=json.loads(p355.read("protected-dart-source.json"))
        assert original==json.loads((d/"protected-dart-source.json").read_text())
        for path,digest in original.items():exactly(path,digest)
        engine_before=Path("test/engine_options_test.dart").read_bytes()
        subprocess.run([flutter,"pub","get"],check=True)
        subprocess.run([dart,"format","test/widget_test.dart","test/app_settings_store_test.dart","test/runtime_tools_screen_test.dart","test/engine_options_test.dart"],check=True)
        subprocess.run([dart,"fix","--apply","--code=curly_braces_in_flow_control_structures"],check=True)
        subprocess.run([dart,"format","test/engine_options_test.dart"],check=True)
        for path,digest in original.items():
            if path=="test/engine_options_test.dart":
                # Original proof checked same exact token sequence excluding whitespace/braces.
                norm=lambda b:re.sub(rb'[\s{}]',b'',b)
                assert norm(engine_before)==norm(Path(path).read_bytes())
                exactly(path,"416a0d5541fd96629a9c4aeb8d73b69f0b6302e3e9b563adad24150a3e78f745")
            else:exactly(path,digest)
        # Full independent source replay only differed in one known historical Vulkan card.
        # All unchanged Dart source is exact or canonically formatter-equivalent.
        cp=artifact(17866214617,898230,"04eae203e23efef2cbbfedd898c0f7b3e751c48698e631af4c3dda359dbf6d2d",51831996465)
        comparisons=crosscheck(cp,dart,(d/"vulkan.sh").read_text(),signed)
        print("PF396_FULL_REPLAY_CROSSCHECK_OK",json.dumps(comparisons,sort_keys=True))
        # Exact final PF355 direct-source overlay from actual compiled source artifact.
        pf355=artifact(17811291750,909773,"1a5348168140ee8afca51904272555bdd3511b9e735314643ff40695744466ea",51688934205)
        g=pf355.read(GAME); assert sha(g)=="0c33811f256e76bd0e169e0cf7ccd316c82ddda493b306983fa676c08be27079";Path(GAME).write_bytes(g)
        Path("test/game_library355_direct_test.dart").write_bytes((d/"game_library355_direct_test.dart").read_bytes())
        for line in p355.read("direct-dart.sha256").decode().splitlines():
            digest,path=line.split();exactly(path,digest)
        final_tests={p.name for p in Path("test").glob("*_test.dart")}
        assert len(final_tests)==14,final_tests
        result={str(p):sha(p.read_bytes()) for folder in ("lib","test") for p in Path(folder).rglob("*.dart")}
        output.write_text(json.dumps({"artifact_source_17780451622":"8d2c3a344acb55ae103f1211c6d87c46679a521f3d42c8190cea40dadfb59d24","crosscheck":comparisons,"dart_sha256":result},indent=2,sort_keys=True))
        print("PF396_EXACT_RETAINED_FLUTTER_SOURCE_RECOVERY_OK",len(result))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root");p.add_argument("--branding-zip",required=True);p.add_argument("--dart",required=True);p.add_argument("--flutter",required=True);p.add_argument("--proof",required=True)
    a=p.parse_args();run(a.root,a.branding_zip,a.dart,a.flutter,a.proof)
