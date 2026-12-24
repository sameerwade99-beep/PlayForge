"""PF347 isolated guest delta from verified PF346, retaining all prior gates."""
import gzip, hashlib, json, pathlib, re, subprocess, sys, zipfile
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"pf342-guest"))
from build import parse, pack
GUEST_ZIP="ae7b9b33ef94484b074e862c0f1e64f790b1a272f0f2ddad6d4ac7480c1bed31"
GUEST_SHA="1bee9b874845ac045d7935becba4973e856c1dc65b77d768fa6c734fafa5cf96"
GUI_SHA="1af0eadcdd4e5e83c588c4031f353b3c8dc4d01bf5748f8ec0829551701532ff"
REF_SHA="1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634"
TEST_ZIP="4baad04cfcaf81de92d25c02a06e2f174cd2fc61d70e0ebfd23af34bc8843ff2"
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
    require(sha(oldzip.read_bytes())==GUEST_ZIP,"PF346 ZIP pin mismatch")
    require(sha(testzip.read_bytes())==TEST_ZIP,"PF347 runtime evidence ZIP pin mismatch")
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
        require(log.splitlines().count("PF347_CPU_LOCAL mismatch=0 zero=0")==1,"local CPU control missing")
        for name in ("CPU_TEXTURE","CPU_BUFFER"):
            writes=re.findall(r"^PF347_MAP_WRITE "+name+r" HRESULT=0x00000000 pitch=(\d+)$",log,re.M)
            reads=re.findall(r"^PF347_MAP_READ "+name+r" HRESULT=0x00000000 mismatch=(\d+) zero=(\d+)$",log,re.M)
            require(len(writes)==1 and reads==[("0","0")],"PF347 control failed: "+name)
            require(name!="CPU_TEXTURE" or int(writes[0])>=256,"incorrect texture pitch")
        for kind in ("vs","ps"):
            require(case["fxc_inputs"][kind]["sha256"]==manifest["files"]["fxc-"+kind+".dxbc"],"FXC input differs")
    require(sha(raw)==GUEST_SHA and len(raw)==17228338,"PF346 guest pin mismatch")
    require(sha(gui)==GUI_SHA and sha(ref)==REF_SHA and len(ref)==16384,"PF346 GUI or RGBA pin mismatch")
    entries=parse(gzip.decompress(raw))
    require(sum(n=="TRAILER!!!" for n,_,_ in entries)==2,"archive shape changed")
    require([b for n,_,b in entries if n==GUI]==[gui],"embedded GUI differs")
    oldexe,=[b for n,_,b in entries if n==EXE]
    require(sha(oldexe)==manifest["files"]["pf342.exe"],"old embedded PE differs")
    candidate=once(gui,b"rm -f rgba.bin clear.bin draw.log clean.log",b"rm -f rgba.bin clear.bin draw.log clean.log trace.log")
    candidate=once(candidate,b"> draw.log 2>&1 || rc=$?",b"> draw.log 2> trace.log || rc=$?")
    candidate=once(candidate,b"  tr -d '\\r' < draw.log > clean.log || fail344 LOG",b"  tr -d '\\r' < draw.log > clean.log || fail344 LOG\n  printf '\\n' >> clean.log || fail344 LOG\n  tr -d '\\r' < trace.log >> clean.log || fail344 LOG")
    candidate=once(candidate,b'  grep -E "^PF346_" clean.log || true',b'  grep -E "^PF346_" clean.log || true\n  grep -E "^PF347_" clean.log || true')
    extra=b'''  test "$(grep -Fxc 'PF347_CPU_LOCAL mismatch=0 zero=0' clean.log || true)" = 1 || fail344 PF347_CPU_LOCAL
  for stage in CPU_TEXTURE CPU_BUFFER; do
    wc=$(grep -Ec "^PF347_MAP_WRITE $stage HRESULT=0x00000000 pitch=[0-9]+$" clean.log || true)
    rc347=$(grep -Fxc "PF347_MAP_READ $stage HRESULT=0x00000000 mismatch=0 zero=0" clean.log || true)
    echo "PF347_CONTROL_COUNT=$rc347 stage=$stage"
    test "$wc" = 1 && test "$rc347" = 1 || fail344 PF347_CONTROL
  done
  test "$(grep -Ec '^PF347_MAP_WRITE CPU_TEXTURE HRESULT=0x00000000 pitch=([3-9][0-9]{2}|2[6-9][0-9]|25[6-9]|[0-9]{4,})$' clean.log || true)" = 1 || fail344 PF347_PITCH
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
