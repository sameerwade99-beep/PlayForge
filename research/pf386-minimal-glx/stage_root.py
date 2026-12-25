"""Stage a synthetic read-only X11/GLX root from exact authenticated PF360 root.
Only named runtime files, their ELF dependency closure and X11 data trees.
No Wine, stores, user game data or home from the source.
"""
import collections,hashlib,os,pathlib,re,shutil,subprocess,sys,stat,zlib
src,dst,boot,refzip,fixture,evidence=map(pathlib.Path,sys.argv[1:])
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf342-guest"))
from build import parse
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def resolve(p):
    assert p.startswith("/")
    todo=collections.deque(p.split("/")); out=[]
    links=0
    while todo:
        x=todo.popleft()
        if x in ("","."):continue
        if x=="..":
            if out:out.pop()
            continue
        q=src.joinpath(*out,x)
        if q.is_symlink():
            links+=1;assert links<100,p
            t=os.readlink(q)
            if t.startswith("/"):out=[]
            todo.extendleft(reversed(t.split("/")))
        else:out.append(x)
    return src.joinpath(*out)
# source exact path -> output path, preserve actual content, not stale symlink aliases.
seen={};inodes={};pending=collections.deque()
def copy(p,required=True,elf=True):
    if p in seen:return
    q=resolve(p)
    if not q.is_file():
        if required:raise FileNotFoundError(p)
        return
    o=dst/p.lstrip("/")
    o.parent.mkdir(parents=True,exist_ok=True)
    k=(q.stat().st_dev,q.stat().st_ino)
    if k in inodes:os.link(inodes[k],o)
    else:
        shutil.copyfile(q,o); os.chmod(o,q.stat().st_mode&0o755);inodes[k]=o
    seen[p]=sha(o)
    assert seen[p]==sha(q),p
    if elf:
        with q.open("rb") as f:
            if f.read(4)==b"\x7fELF":pending.append(p)
def tree(p,required=True):
    q=resolve(p)
    if not q.is_dir():
        if required:raise FileNotFoundError(p)
        return
    for base,dirs,files in os.walk(q,followlinks=False):
        for f in files:
            rel=pathlib.Path(base,f).relative_to(q)
            copy(p+"/"+str(rel),False)
        for directory in list(dirs):
            f=pathlib.Path(base,directory)
            if f.is_symlink(): # no recursive uncontrolled directory links
                dirs.remove(directory)
for p in ("/bin/sh","/usr/bin/env","/usr/bin/setpriv","/usr/bin/timeout","/usr/bin/glxinfo",
          "/usr/bin/grep","/usr/bin/sort","/usr/bin/sha256sum","/usr/bin/wc","/usr/bin/stat",
          "/usr/bin/cat","/usr/bin/sleep","/usr/bin/id","/usr/bin/chown","/usr/bin/chmod","/usr/bin/Xorg","/usr/bin/xkbcomp",
          "/usr/lib/xorg/Xorg","/usr/lib/x86_64-linux-gnu/dri/virtio_gpu_dri.so",
          "/etc/passwd","/etc/group","/etc/nsswitch.conf","/etc/ld.so.cache"):
    copy(p)
for p in ("/usr/lib/xorg/modules","/usr/share/X11/xkb","/usr/share/X11/xorg.conf.d",
          "/usr/share/fonts/X11","/usr/share/glvnd/egl_vendor.d","/etc/fonts"):
    tree(p,required=p in ("/usr/lib/xorg/modules","/usr/share/X11/xkb"))
for glob in ("libGL*.so*","libEGL*.so*","libglapi*.so*","libgbm.so*","libnss_*.so*","libgallium*.so*"):
    for p in resolve("/usr/lib/x86_64-linux-gnu").glob(glob):
        copy("/usr/lib/x86_64-linux-gnu/"+p.name,False)
# Extract exact reviewed initrd files; no PE execution/staging.
archives=[]
raw=boot.read_bytes()
while raw:
    d=zlib.decompressobj(31);b=d.decompress(raw)+d.flush()
    assert d.eof
    archives.extend(parse(b))
    raw=d.unused_data
entries={n.lstrip("./"):b for n,h,b in archives if h[1]&0o170000==0o100000}
(evidence/"original-init-guest.txt").write_bytes(entries["init-guest"])
orig=entries["init-guest"].decode()
for s in ("Xorg :99 -config /pf250c/xorg.conf -logfile /tmp/pf250c-xorg.log -noreset -nolisten tcp -ac vt1",
          "DISPLAY=:99 GALLIUM_DRIVER=virgl glxinfo -B","DISPLAY=:99 /pf353-x11-reference"):
    assert s in orig,s
def exact_boot_file(path):
    # Root path is preferred if exists; else exact pinned archive entry of same name.
    if resolve(path).is_file():
        copy(path);return
    matches=[(n,b) for n,b in entries.items() if n==path.lstrip("/") or n.rsplit("/",1)[-1]==path.rsplit("/",1)[-1]]
    assert len(matches)==1,(path,[n for n,b in matches])
    o=dst/path.lstrip("/");o.parent.mkdir(parents=True,exist_ok=True);o.write_bytes(matches[0][1]);o.chmod(0o755 if path.endswith("reference") else 0o644)
    seen[path]=sha(o)
    if path.endswith("reference"):
        # Exact source binary was not present in root. Host ldd on this tiny
        # trusted fixture is used only to find names; never copy host libraries.
        result=subprocess.check_output(["ldd",str(o)],text=True)
        for n in re.findall(r"^\s*(\S+)\s+=>",result,re.M):
            copy("/usr/lib/x86_64-linux-gnu/"+n,False)
exact_boot_file("/pf250c/xorg.conf")
exact_boot_file("/pf353-x11-reference")
copy("/pf250c/load-module")
tree("/pf250c/modules")
# For all exact root-origin ELF objects use original userspace dynamic loader.
while pending:
    p=pending.popleft()
    r=subprocess.run(["chroot",str(src),"/usr/bin/ldd",p],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=15)
    if r.returncode and ("not a dynamic executable" in r.stdout or "statically linked" in r.stdout):continue
    assert r.returncode==0 and "not found" not in r.stdout,(p,r.stdout)
    for line in r.stdout.splitlines():
        m=re.search(r"(?:=>\s+|^\s*)(/[^ \t]+)\s+\(",line)
        if m:copy(m[1])
# New native fixture is independently reviewed and pure C GLX. Exact root
# libraries already included via glxinfo/Xorg. No host libraries are copied.
o=dst/"pf386-glx-draw";shutil.copyfile(fixture,o);o.chmod(0o555)
for p in ("dev","proc","sys","tmp","run","var/log","var/lib/xkb","home/pfprobe","root","etc","usr/bin","usr/lib","bin","lib","lib64"):
    (dst/p).mkdir(parents=True,exist_ok=True)
# Package manifest from authenticated source root, not a new package download.
status=(src/"var/lib/dpkg/status").read_text()
pkgs=[]
for block in status.split("\n\n"):
    fields={x.split(": ",1)[0]:x.split(": ",1)[1] for x in block.splitlines() if ": " in x and not x.startswith(" ")}
    if "Package" in fields and fields.get("Status")=="install ok installed":
        pkgs.append((fields["Package"],fields.get("Architecture",""),fields.get("Version","")))
(evidence/"original-packages.tsv").write_text("".join("\t".join(x)+"\n" for x in sorted(pkgs)))
# Retain installed package copyright notices for selected runtime dependencies.
for name,arch,version in pkgs:
    p=f"/usr/share/doc/{name}/copyright"
    copy(p,False,False)
(evidence/"selected-original.sha256").write_text("".join(f"{h}  {p}\n" for p,h in sorted(seen.items())))
assert not any("wine" in p.lower().split("/")[-1] for p in seen if not p.startswith("/usr/share/doc/"))
assert not any(p.startswith("/home/") or p.endswith("/shadow") for p in seen)
print("PF386_EXACT_SELECTED_ORIGINAL_FILES",len(seen))
