"""Stage only the verified PF256B trace renderer, preserving QEMU and all other files."""
from pathlib import Path
import hashlib,json,sys,zipfile,re
ZIP="2b1c7c510f7602321705d191c56f23327962904f5e7572adb6f2583ae3a8d617"
PIN="d5b633bf423e7307d546d6491b65e5bc7cb4b9f4ad63d2c304d624ec78dcdcb9"
SIZE=576752
NAME="libvirglrende256.so"
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def stage(archive,work,root,evidence):
    assert sha(archive)==ZIP and archive.stat().st_size==691653
    with zipfile.ZipFile(archive) as z:
        for n in ("manifest.json",NAME,"libvirglrenderer.so","linktrace.patch","shader.patch","shader-key.patch"):
            assert z.namelist().count(n)==1
        m=json.loads(z.read("manifest.json"))
        raw=z.read(NAME)
        assert len(raw)==SIZE and hashlib.sha256(raw).hexdigest()==PIN
        assert m['ordinary_gles_plain_location_fix'] is True and m['host_verified_run']==51573202161 and m['host_verified_artifact']==17762778158
        assert m["source_run"]==49126700390 and m["source_artifact"]==16682121058
        assert m["staged_name"]==NAME and m["staged_sha256"]==PIN and m["staged_bytes"]==SIZE
        assert m["device_verified"] is False and m["apk_built"] is False
        for k in ("abi_exports_match","needed_subset","original_epoxy_exports_verified","android_16k_pt_load_verified"):
            assert m[k] is True,k
        assert m["old_engine_sha256"]=="06e8d812e3a346ae407695a2291d0ea7ef84bfcb4839c84f2ca33f1759edd547"
        assert m["old_renderer_sha256"]=="8a5d30ccb4068ea894287c5e1b0496ad907bdc2974ed9c66c9e651bb6da3ed0c"
        assert m["old_epoxy_sha256"]=="a22b25765401febaca5b8020bfa36cf0921d2d259439fb148bfd1978bcadc28e"
        assert m["trace_env"]=="PLAYFORGE_PF348_TRACE=1"
        assert b"PF252A_DUAL_SRC_BLEND_DISABLED" not in raw
        assert b"PLAYFORGE_PF348_TRACE" in raw and b"PF351_VARIANT path=" in raw and b"PF351_EXTENSION " in raw and b"PF349_BIND program=" not in raw
        unisolated=z.read("libvirglrenderer.so")
        assert hashlib.sha256(unisolated).hexdigest()==m["candidate_unisolated_sha256"]=="35047189d279990c1282c8bd91f8fa35e4f5ea2651c0e28a2bf22f239082a4fa"
        assert len(unisolated)==len(raw)==SIZE
        assert unisolated.count(b"libvirglrenderer.so\\0") == 1
        assert unisolated.replace(b"libvirglrenderer.so\\0",b"libvirglrende256.so\\0",1)==raw
        for n,h in (("qemu-android-virgl-251a",m["old_engine_sha256"]),("libvirglrenderer.so",m["old_renderer_sha256"]),("libepoxy.so",m["old_epoxy_sha256"])):
            assert sha(work/"engine"/n)==h
        evidence.mkdir(parents=True,exist_ok=True)
        for n in ("manifest.json","linktrace.patch","shader.patch","shader-key.patch","candidate-elf.txt","ndk.txt","apk-pins.tsv","signature.txt"):
            (evidence/n).write_bytes(z.read(n))
    native=root/"jniLibs/arm64-v8a"
    old=(work/"renderer-pin.txt").read_text().strip()
    engine=(work/"engine-pin.txt").read_text().strip()
    assert re.fullmatch(r"[a-f0-9]{64}",old) and old!=PIN
    assert sha(native/NAME)==old and sha(native/"libplayforge_qemu_virgl256.so")==engine
    assert sha(native/"libepoxy.so")==m["old_epoxy_sha256"]
    before={p.name:sha(p) for p in native.iterdir() if p.is_file()}
    # Original renderer was independently staged by historical integration.
    # Preserve its hash in evidence; only replace the precise isolated file.
    (evidence/"original-renderer-pin.txt").write_text(old+"\n")
    (evidence/"original-engine-pin.txt").write_text(engine+"\n")
    (native/NAME).write_bytes(raw)
    (work/"renderer-pin.txt").write_text(PIN+"\n")
    after={p.name:sha(p) for p in native.iterdir() if p.is_file()}
    assert before.keys()==after.keys() and {k for k in before if before[k]!=after[k]}=={NAME}
    k=root/"kotlin/com/playforge/playforge"
    old_pair=f'"{NAME}" to "{old}"'
    new_pair=f'"{NAME}" to "{PIN}"'
    changed=[]
    for p in sorted(k.glob("*.kt")):
        s=p.read_text()
        if old in s:
            assert s.count(old)==s.count(old_pair)==1,p
            p.write_text(s.replace(old_pair,new_pair))
            changed.append(p.name)
    assert "WineVirgl256.kt" in changed and "WineVirgl343.kt" in changed
    assert all(old not in p.read_text() for p in k.glob("*.kt"))
    assert all("PLAYFORGE_PF348_TRACE" not in p.read_text() for p in k.glob("*.kt") if p.name!="WineVirgl343.kt")
    assert (k/"WineVirgl343.kt").read_text().count('put("PLAYFORGE_PF348_TRACE","1")')==1
    assert all(sha(native/n)==h for n,h in before.items() if n!=NAME)
    (evidence/"native-delta.json").write_text(json.dumps({"old":old,"new":PIN,"bytes":SIZE,"unchanged_engine":engine,"changed_kotlin_pins":changed},indent=2)+"\n")
    print("PF352_EXACT_RENDERER_ONLY_STAGED",changed)
if __name__=="__main__":
    stage(*map(Path,sys.argv[1:5]))
