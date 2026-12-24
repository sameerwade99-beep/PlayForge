"""PF348: append raw GLES diagnostics to exact PF347 guest; retain every Wine gate.
Build only. The original signed APK and original raw disk are not modified."""
import gzip, hashlib, json, pathlib, re, struct, subprocess, sys, zipfile
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"pf342-guest"))
from build import parse, pack
PF347_ZIP="ccf0141986dd868883d4302a5a15088df3a9acb1ce8637ce624f3344932b8d70"
PF347_GUEST="2ce0554e7fdba94d663a191e635543f52aa591fb8a64b372ffa141357b956820"
PF347_GUI="f9ea4e1b06ce44d70131560f2988dd28e58a054123bb5c3f918ed24b93621587"
PF347_PE="029ffb11ac4ad39fcec312b60f748f8531defac5e8f711fe6e2a0fbb3e66dba3"
REF="1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634"
GUI="pf-overlay/init-gui"
EXE="pf-overlay/pf-7zip/pf342.exe"
NATIVE="pf-overlay/pf-7zip/pf348-gles"
LIB="pf-overlay/pf249-egl/libGLESv2.so.2"
def sha(b): return hashlib.sha256(b).hexdigest()
def check(x,desc):
    if not x: raise ValueError(desc)
def one(s,a,b):
    check(s.count(a)==1,"expected one anchor "+repr(a))
    return s.replace(a,b,1)
DIAG=b'''# PF348 additive OS-level evidence. Never substitute for the original Wine draw.
pf348_mode() {
    mode=$1
    shift
    echo "PF348_MODE_BEGIN $mode"
    pf348_rc=0
    timeout 45 setpriv --reuid=1000 --regid=1000 --clear-groups env -i HOME=/home/pfprobe PATH=/usr/bin:/bin LD_LIBRARY_PATH=/pf249-egl __EGL_VENDOR_LIBRARY_FILENAMES=/pf249-egl/50_mesa.json "$@" /pf-7zip/pf348-gles > "/tmp/pf348-$mode.log" 2>&1 || pf348_rc=$?
    cat "/tmp/pf348-$mode.log"
    echo "PF348_MODE_EXIT $mode=$pf348_rc"
    echo "PF348_MODE_END $mode"
}
test -x /pf-7zip/pf348-gles || echo PF348_PORTABLE_BINARY_MISSING
pf348_mode software EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe
pf348_mode virgl DISPLAY=:98 EGL_PLATFORM=x11 GALLIUM_DRIVER=virgl
# Keep PF347 original checks even if either new diagnostic fails.
'''
def generate(archive,portable,dest):
    check(__debug__,"assertions must remain enabled")
    check(sha(archive.read_bytes())==PF347_ZIP,"PF347 archive pin")
    with zipfile.ZipFile(archive) as z:
        raw,gui,ref=[z.read(n) for n in ("initramfs.bin","init-gui","reference.rgba")]
        m=json.loads(z.read("manifest.json"))
    check(len(raw)==17230284 and sha(raw)==PF347_GUEST,"PF347 archive payload pin")
    check(sha(gui)==PF347_GUI and sha(ref)==REF and len(ref)==16384,"PF347 GUI/reference pin")
    check(m["files"]["pf342.exe"]==PF347_PE and m["android_verified"] is False,"PF347 manifest")
    payloads={NATIVE:(portable/"pf348-gles").read_bytes(),LIB:(portable/"libGLESv2.so.2").read_bytes()}
    for n,b in payloads.items():
        check(b[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",b,18)[0]==62,"expected x86-64 ELF "+n)
    check("PF348_RAW_GLES_RESULT failures=0; no Wine, Android GPU or game certification" in (portable/"control.log").read_text(),"verified software control absent")
    entries=parse(gzip.decompress(raw))
    check(sum(n=="TRAILER!!!" for n,_,_ in entries)==2,"original archive topology")
    check([b for n,_,b in entries if n==GUI]==[gui] and [sha(b) for n,_,b in entries if n==EXE]==[PF347_PE],"embedded PF347 evidence")
    boot=[b for n,_,b in entries if n=="init"][1]
    old="pf342.exe triangle.hlsl fxc-vs.dxbc fxc-ps.dxbc; do".encode()
    new=old.replace(b"; do",b" pf348-gles; do")
    boot2=one(boot,old,new)
    old=b"libEGL.so.1 libEGL_mesa.so.0 libgbm.so.1 libwayland-client.so.0 libwayland-server.so.0 50_mesa.json; do"
    boot2=one(boot2,old,old.replace(b"; do",b" libGLESv2.so.2; do"))
    a=b"/bin/busybox cp /pf-overlay/init-gui /newroot/init"
    boot2=one(boot2,a,b"/bin/busybox chmod 0755 /newroot/pf-7zip/pf348-gles\n"+a)
    anchor=b"echo PF250C_GLX_VIRGL_OK\n"
    gui2=one(gui,anchor,anchor+DIAG)
    check(gui2.replace(DIAG,b"",1)==gui,"original Wine script not preserved")
    for marker in (b"PF344_STAGE_FAILED",b"PF344_PIXEL_HASH_OK",b"PF342_FL93_FXC_READBACK_OK",b"PF347_CONTROL_COUNT",b"PF342_RGBA_BEGIN",b"PF342_RGBA_END",b"PF342_GUEST_COMPLETE",b"PLAYFORGE_VM_WINE_FIXED_TESTS_OK"):
        # All existing markers retain exact original count; no new success marker can substitute.
        check(gui.count(marker)==gui2.count(marker),"marker altered "+repr(marker))
    for script in (boot2,gui2):
        subprocess.run(["/bin/sh","-n"],input=script,check=True)
    check(not any(n in payloads for n,_,_ in entries),"new archive names already present")
    new_entries=[]; ino=max(h[0] for _,h,_ in entries)
    for n,h,b in entries:
        new_entries.append((n,h,boot2 if n=="init" and b==boot else gui2 if n==GUI else b))
        if n==EXE or n=="pf-overlay/pf249-egl/libEGL.so.1":
            target=NATIVE if n==EXE else LIB
            ino+=1
            nh=h.copy();nh[0]=ino
            # copy one existing regular-file header, with a new inode, and pack fixes sizes
            check(nh[4]==1 and (nh[1]&0o170000)==0o100000,"unexpected source mode")
            nh[1]=(nh[1]&~0o777)|(0o755 if n==EXE else 0o644)
            new_entries.append((target,nh,payloads[target]))
    result=gzip.compress(pack(new_entries),compresslevel=6,mtime=0)
    actual=parse(gzip.decompress(result))
    check(len(actual)==len(entries)+2,"exact two new objects")
    untouched=lambda seq:[(n,h,b) for n,h,b in seq if n not in ("init",GUI,NATIVE,LIB)]
    check(untouched(actual)==untouched(entries),"unrelated guest payload changed")
    check([b for n,_,b in actual if n=="init"]==[[b for n,_,b in entries if n=="init"][0],boot2],"boot script delta")
    check([b for n,_,b in actual if n==GUI]==[gui2],"GUI script delta")
    for n,b in payloads.items():
        check([p for name,_,p in actual if name==n]==[b],"new payload bytes differed")
    dest.mkdir(parents=True,exist_ok=False)
    for n,b in (("initramfs.bin",result),("init-gui",gui2),("init-overlay",boot2),("reference.rgba",ref)):
        (dest/n).write_bytes(b)
    m.update(source_guest_zip_sha256=PF347_ZIP,source_guest_sha256=PF347_GUEST,guest_sha256=sha(result),guest_bytes=len(result),init_gui_sha256=sha(gui2),android_verified=False,diagnostic_only=True,build_only=True,raw_gles_only_addition=True)
    m["files"].update({"pf348-gles":sha(payloads[NATIVE]),"libGLESv2.so.2":sha(payloads[LIB])})
    (dest/"manifest.json").write_text(json.dumps(m,indent=2)+"\n")
    print("PF348_GUEST_ADDITIVE_VERIFIED (build only; original Wine script and PE preserved)")
    print(json.dumps(m,indent=2))
if __name__=="__main__":
    generate(*map(pathlib.Path,sys.argv[1:4]))
