#!/usr/bin/env python3
"""PF352 replace only exact PF349 raw GLES probe in preserved PF349 Wine guest."""
import gzip,hashlib,json,pathlib,struct,sys,zipfile
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"pf342-guest"))
from build import parse,pack
ZIP="5a581cfd9ecbe5ecbfa7ccd3c405e00e22a0d48fe9f5eb30a4b460f4e89de41b"
GUEST="97bf9bc6b7277e9ee3ca938fa13d6299bce1d05fcb5eea2241e0b494b2f261f7"
GUI="cd3b8cdfeaa9584a902c64c61a6c69cb9485c79b239adcfd622b2af36c75d157"
OLD_PROBE="9f9efac30cc23a7f8f534949c286ca5d633f258b3207091a3aaa27bb357f836d"
SHIM="900efd9c7997b106d7738d3fef938f67da76940f38ade1abcde7df608ba1bd53"
PE="029ffb11ac4ad39fcec312b60f748f8531defac5e8f711fe6e2a0fbb3e66dba3"
REF="1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634"
PROBE_PATH="pf-overlay/pf-7zip/pf348-gles"
SHIM_PATH="pf-overlay/pf249-egl/libGLESv2.so.2"
def sha(b):return hashlib.sha256(b).hexdigest()
def run(archive,portable,dest):
    assert __debug__ and sha(archive.read_bytes())==ZIP
    with zipfile.ZipFile(archive) as z:
        raw,gui,overlay,ref=[z.read(n) for n in ("initramfs.bin","init-gui","init-overlay","reference.rgba")]
        m=json.loads(z.read("manifest.json"))
    assert len(raw)==17255513 and sha(raw)==GUEST and sha(gui)==GUI and sha(ref)==REF
    assert m["files"]["pf342.exe"]==PE and m["files"]["pf348-gles"]==OLD_PROBE and m["files"]["libGLESv2.so.2"]==SHIM
    assert m["android_verified"] is False and m["raw_gles_only_addition"] is True
    probe=(portable/"pf352-gles").read_bytes()
    assert probe[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",probe,18)[0]==62
    assert sha(probe)!=OLD_PROBE and b"PF349_RAW_GLES_RESULT" in probe
    log=(portable/"control.log").read_text()
    assert log.count("PF349_RAW_GLES_RESULT failures=0; no Wine, Android GPU or game certification")==1
    assert log.count("PF351_CASE DUAL_STATE_TRANSITION PASS")==1
    for c in ("IMPLICIT_INDEX0","LOCATION1_ONLY","EXPLICIT_INDEX0","API_INDEX0","DISABLED_TARGET1"):
        assert log.count(f"PF349_CASE {c} PASS")==1,c
    for c in ("FBO_CLEAR","UPLOAD","GPU_COPY","SINGLE","MRT","DUAL_SOURCE","DUAL_OUT_OF_RANGE_REJECTED"):
        assert log.count(f"PF348_CASE {c} PASS")==1,c
    old=parse(gzip.decompress(raw))
    assert [sha(b) for n,h,b in old if n==PROBE_PATH]==[OLD_PROBE]
    assert [sha(b) for n,h,b in old if n==SHIM_PATH]==[SHIM]
    assert [sha(b) for n,h,b in old if n=="pf-overlay/pf-7zip/pf342.exe"]==[PE]
    assert [sha(b) for n,h,b in old if n=="pf-overlay/init-gui"]==[GUI]
    new=[(n,h,probe if n==PROBE_PATH else b) for n,h,b in old]
    out=gzip.compress(pack(new),compresslevel=6,mtime=0)
    parsed=parse(gzip.decompress(out))
    assert len(parsed)==len(old)
    assert [v for v in parsed if v[0]!=PROBE_PATH]==[v for v in old if v[0]!=PROBE_PATH]
    assert [b for n,h,b in parsed if n==PROBE_PATH]==[probe]
    dest.mkdir(parents=True,exist_ok=False)
    for n,b in (("initramfs.bin",out),("init-gui",gui),("init-overlay",overlay),("reference.rgba",ref)):
        (dest/n).write_bytes(b)
    m.update(source_guest_zip_sha256=ZIP,source_guest_sha256=GUEST,guest_sha256=sha(out),guest_bytes=len(out),
             android_verified=False,build_only=True,diagnostic_only=True,pf349_mrt_matrix=True,pf352_dual_state_transition=True,
             original_pf349_raw_probe_sha256=OLD_PROBE,only_guest_payload_changed=PROBE_PATH)
    m["files"]["pf348-gles"]=sha(probe)
    (dest/"manifest.json").write_text(json.dumps(m,indent=2)+"\n")
    print("PF352_EXACT_GUEST_ONLY_RAW_PROBE_CHANGED",json.dumps(m,sort_keys=True))
if __name__=="__main__":
    run(*map(pathlib.Path,sys.argv[1:4]))
