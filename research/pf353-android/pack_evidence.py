"""Pack only the exact reviewed PF353 evidence files. Never copy caches or recurse.
The caller must already have verified real APK signature/protected delta; this is evidence packaging only."""
import hashlib,json,pathlib,shutil,sys
from protected_delta import PINS
P=pathlib.Path
STAGE="stage/research/pf353-android/"
FILES={
 "protected-delta.json":"protected-delta.json",
 "native/manifest.json":"manifest.json",
 "guest/manifest.json":"guest-manifest.json",
 "native/corresponding-source.tar.xz":"corresponding-source.tar.xz",
 "native/merge-source.json":"merge-source.json",
 "native/build-recipe.yml":"build-recipe.yml",
 "native/engine-elf.txt":"engine-elf.txt",
 "protection.zip":"protection.zip",
 "source.zip":"source.zip",
 "flutterproof.zip":"flutterproof.zip",
 **{STAGE+n:n for n in ("patch_production.py","LibraryVirgl353.kt.in","LibraryVirgl353Test.kt","protected_delta.py","test_protected_delta.py","pack_evidence.py")},
 "guest/init-guest":"init-guest",
 "guest/SHA256SUMS":"SHA256SUMS",
}
ARCHIVE_PINS={
 "protection.zip":(25458,"c7fc04771010d3a53543cac526f4ef7165862685e826c035709290b3cff1e2de"),
 "source.zip":(156638,"524a2c13c51562540974018dba06439aaf6635b30fdf293d4a9fbe40a64a8a1f"),
 "flutterproof.zip":(4543,"2bf0aefa8c1647bad57f5c40631859baa3d4b6e3675c86899caeb6c0fc3950e3"),
}
VIEWPORT_BLOB="8aa84749c3d993c2bcbd87955edbd8c6570b634d"
SCOPE="PF353 uses a separate opt-in accelerated imported-library path and a fixed known Windows window test. Host actual Present/click and Android ABI are verified; Android live window, games, sound, saves, FPS remain device-test pending.\n"
def ident(p):
    assert p.is_file() and not p.is_symlink(),p
    with p.open("rb") as f:return p.stat().st_size,hashlib.file_digest(f,"sha256").hexdigest()
def safe(root,rel):
    q=root/rel
    assert q.resolve().is_relative_to(root.resolve()) and q.resolve()==q.absolute(),q
    assert q.is_file() and not q.is_symlink(),q
    return q
def pack(root,out,viewport):
    root=root.resolve();out=out.resolve()
    assert out.is_dir() and not any(out.iterdir())
    assert len(set(FILES.values()))==len(FILES) and all("/" not in x for x in FILES.values())
    allsrc={dest:safe(root,rel) for rel,dest in FILES.items()}
    # Validate every input before copying. Cache directories are deliberately neither read nor copied.
    before={dest:ident(src) for dest,src in allsrc.items()}
    for name,pin in ARCHIVE_PINS.items():assert before[name]==pin,name
    delta=json.loads(allsrc["protected-delta.json"].read_text())
    assert delta["baseline"]=="PF352 signed APK" and delta["candidate"]=="PF353 signed APK"
    assert delta["unchanged_protected_count"]==292
    assert {n:(v["bytes"],v["sha256"]) for n,v in delta["exact_additions"].items()}==PINS
    assert viewport.is_file() and not viewport.is_symlink() and viewport.resolve()==viewport.absolute()
    raw=viewport.read_bytes()
    assert hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==VIEWPORT_BLOB
    allsrc["game_library353_viewport_test.dart"]=viewport
    before["game_library353_viewport_test.dart"]=ident(viewport)
    assert not any((out/n).exists() for n in allsrc)
    for name,src in allsrc.items():
        dst=out/name
        shutil.copyfile(src,dst)
        assert ident(dst)==before[name] and ident(src)==before[name],name
    (out/"SCOPE.txt").write_text(SCOPE)
    before["SCOPE.txt"]=ident(out/"SCOPE.txt")
    assert {p.name for p in out.iterdir()}==set(before)
    sums="".join(f"{h}  {name}\n" for name,(_,h) in sorted(before.items()))
    (out/"EVIDENCE_SHA256SUMS").write_text(sums)
    assert all(ident(out/n)==pin for n,pin in before.items())
    print("PF353_EXACT_REGULAR_EVIDENCE_FILE_MANIFEST_OK",len(before))
if __name__=="__main__":
    pack(*map(P,sys.argv[1:4]))
