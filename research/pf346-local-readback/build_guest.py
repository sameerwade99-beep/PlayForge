"""PF346 isolated offline guest delta: replace only tested probe and diagnostic script."""
import gzip, hashlib, json, pathlib, re, subprocess, sys, zipfile
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"pf342-guest"))
from build import parse, pack
GUEST_ZIP="07e37dd7d84a0b3504faeebbb32f1baf4f5617f4afa63217b07537e718280814"
GUEST_SHA="e349ccef290c6f6e595db067cc0da6fb655f33696ad9393f8a5d827fbca7e9d3"
GUI_SHA="456f90c103cff49420d1175162983d469392dbbd947478a5de9f3a29e8967dc8"
REF_SHA="1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634"
TEST_ZIP="3924754bfeb9c06c2cfd961d8c93e240e507eaf77aa75e96e60a2dc85e73af6e"
GUI="pf-overlay/init-gui"
EXE="pf-overlay/pf-7zip/pf342.exe"
CONTROLS=("CPU_STAGING","CLEAR_FENCED","GPU_UPLOAD_FENCED")
def sha(b):return hashlib.sha256(b).hexdigest()
def require(condition, msg):
    if not condition:raise ValueError(msg)
def once(s,old,new):
    require(s.count(old)==1,"unexpected script anchor: "+repr(old))
    return s.replace(old,new,1)
def generate(oldzip, testzip, dest):
    require(__debug__,"assertions required")
    require(sha(oldzip.read_bytes())==GUEST_ZIP,"PF345 ZIP pin mismatch")
    require(sha(testzip.read_bytes())==TEST_ZIP,"PF346 runtime evidence ZIP pin mismatch")
    with zipfile.ZipFile(oldzip) as o, zipfile.ZipFile(testzip) as t:
        raw, gui, ref = [o.read(k) for k in ("initramfs.bin","init-gui","reference.rgba")]
        manifest=json.loads(o.read("manifest.json"))
        report=json.loads(t.read("report.json"))
        probe=t.read("probe.exe")
        require(sha(probe)==t.read("probe.sha256").decode().strip(),"tested PE digest mismatch")
        require(probe[:2]==b"MZ","unexpected PE")
        require(report["stage"]=="COMPLETE" and report["profile"]=="software-gl30-restricted" and report["android_gpu_verified"] is False,"software evidence incomplete")
        case,=[c for c in report["cases"] if c["requested"]=="9300"]
        require(case["result"]=="DRAW_MATCH" and case["clear"]["result"]=="CLEAR_MATCH" and case["draw_compilers"]==["FXC"],"strict draw or compiler evidence failed")
        require(t.read("9300.rgba")==ref,"tested RGBA differs from pinned reference")
        log=t.read("9300.log").decode(errors="replace").replace("\r\n","\n").replace("\r","\n")
        for name in CONTROLS:
            matches=re.findall(r"^PF346_MAP "+name+r" HRESULT=0x00000000 row_pitch=(\d+) mismatch=(\d+) zero=(\d+)$",log,re.M)
            require(len(matches)==1 and int(matches[0][0])>=256 and matches[0][1:]==("0","0"),"readback control failed: "+name)
        for kind in ("vs","ps"):
            require(case["fxc_inputs"][kind]["sha256"]==manifest["files"]["fxc-"+kind+".dxbc"],"FXC input differs")
    require(sha(raw)==GUEST_SHA and len(raw)==17226758,"PF345 guest pin mismatch")
    require(sha(gui)==GUI_SHA and sha(ref)==REF_SHA and len(ref)==16384,"PF345 GUI or RGBA pin mismatch")
    entries=parse(gzip.decompress(raw))
    require(sum(n=="TRAILER!!!" for n,_,_ in entries)==2,"archive shape changed")
    require([b for n,_,b in entries if n==GUI]==[gui],"embedded GUI differs")
    oldexe,=[b for n,_,b in entries if n==EXE]
    require(sha(oldexe)==manifest["files"]["pf342.exe"],"old embedded PE differs")
    candidate=once(gui,b'  echo "PF342_WINE_EXIT=$rc"',b'  grep -E "^PF346_" clean.log || true\\n\\n  echo "PF342_WINE_EXIT=$rc"'.replace(b"\\n",b"\n"))
    extra=b'''  for stage in CPU_STAGING CLEAR_FENCED GPU_UPLOAD_FENCED; do
    count=$(grep -Ec "^PF346_MAP $stage HRESULT=0x00000000 row_pitch=[0-9]+ mismatch=0 zero=0$" clean.log || true)
    echo "PF346_CONTROL_COUNT=$count stage=$stage"
    test "$count" = 1 || fail344 PF346_CONTROL
  done
'''
    candidate=once(candidate,b"  echo PF344_PIXEL_HASH_OK\n",extra+b"  echo PF344_PIXEL_HASH_OK\n")
    subprocess.run(["/bin/sh","-n"],input=candidate,check=True)
    result=gzip.compress(pack([(n,h,candidate if n==GUI else probe if n==EXE else b) for n,h,b in entries]),compresslevel=6,mtime=0)
    actual=parse(gzip.decompress(result))
    require(len(entries)==len(actual),"archive count changed")
    untouched=lambda e:[(n,h,b) for n,h,b in e if n not in (GUI,EXE)]
    require(untouched(entries)==untouched(actual),"unrelated archive entry changed")
    require([b for n,_,b in actual if n==GUI]==[candidate] and [b for n,_,b in actual if n==EXE]==[probe],"embedded delta mismatch")
    manifest.update(source_archive_sha256=GUEST_ZIP,source_guest_sha256=GUEST_SHA,source_software_evidence_sha256=TEST_ZIP,guest_sha256=sha(result),guest_bytes=len(result),init_gui_sha256=sha(candidate),android_verified=False,build_only=True,diagnostic_only=True)
    manifest["files"]["pf342.exe"]=sha(probe)
    dest.mkdir(exist_ok=False,parents=True)
    for n,b in (("initramfs.bin",result),("init-gui",candidate),("reference.rgba",ref)):
        (dest/n).write_bytes(b)
    (dest/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps(manifest,indent=2))
if __name__=="__main__":
    generate(*map(pathlib.Path,sys.argv[1:4]))
