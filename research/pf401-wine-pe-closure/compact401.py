#!/usr/bin/env python3
"""Create compact authentic Wine runtime/prepared prefix from exact observed trace.
Only synthetic private files and Wine-sourced bytes, no external/device links."""
import pathlib,sys,json,shutil,os,posixpath,hashlib
d=pathlib.Path(sys.argv[1]);trace=json.loads((d/"priortrace/observed-file-paths.json").read_text())
srcs={"runtime":d/"full/wine-wow64","prefix":d/"home/prefix"}
dsts={"runtime":d/"compact/wine-wow64","prefix":d/"compact/prefix"}
records={}
def inside(p,root):
    try:p.relative_to(root);return True
    except ValueError:return False
def copy(kind,name):
    root=srcs[kind];out=dsts[kind]
    name=posixpath.normpath(name)
    if name in ("","."):return
    assert not name.startswith(("../","/")) and name!="..",(kind,name)
    p=root/name;resolved=p.resolve(strict=True)
    # Preserve C mapping only, collapse observed aliases into drive_c files.
    if kind=="prefix":
        if name=="dosdevices/c:":
            assert p.is_symlink() and os.readlink(p)=="../drive_c"
            return
        if name.startswith("dosdevices/c:/"):
            name="drive_c/"+name[len("dosdevices/c:/"):]
            p=root/name;resolved=p.resolve(strict=True)
        elif name.startswith("dosdevices/"):return # no host/device mappings
    if not resolved.is_file():return
    assert inside(resolved,root) or (kind=="prefix" and inside(resolved,srcs["runtime"])),(kind,name,"external source")
    q=out/name;q.parent.mkdir(parents=True,exist_ok=True)
    if q.exists():
        assert q.read_bytes()==resolved.read_bytes()
        return
    shutil.copyfile(resolved,q);st=resolved.stat()
    mode=0o700 if kind=="runtime" and name in ("bin/wine","bin/wineserver","lib/wine/x86_64-unix/wine","lib/wine/x86_64-unix/wine-preloader") else 0o600
    q.chmod(mode);os.utime(q,ns=(st.st_atime_ns,st.st_mtime_ns))
    b=q.read_bytes();rel=str(q.relative_to(d/"compact"))
    records[rel]={"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"mode":mode,"mtime_ns":st.st_mtime_ns,"source":kind+"/"+name}
for k,names in trace.items():
    for n in names:copy(k,n)
# The exact Windows executable fixture comes from this synthetic prepared prefix.
assert "prefix/drive_c/pf401.exe" in records
for required in ("prefix/system.reg","prefix/user.reg","prefix/userdef.reg","prefix/.update-timestamp","wine-wow64/bin/wine","wine-wow64/bin/wineserver","wine-wow64/lib/wine/x86_64-unix/ntdll.so","wine-wow64/share/wine/wine.inf"):
    assert required in records,required
p=dsts["prefix"]
(p/"dosdevices").mkdir(exist_ok=True)
(p/"dosdevices/c:").symlink_to("../drive_c")
# Preserve only ordinary directory structure necessary for genuine console boot.
for name in ("drive_c/windows/temp","drive_c/windows/system32/drivers","drive_c/users/pf401","drive_c/users/Public","drive_c/Program Files","drive_c/Program Files (x86)","drive_c/ProgramData"):
    (p/name).mkdir(parents=True,exist_ok=True)
for reg in ("system.reg","user.reg","userdef.reg"):
    b=(p/reg).read_bytes()
    # No actual host user or workspace credentials; only synthetic profile was used.
    assert b.startswith(b"WINE REGISTRY Version 2"),reg
    if str(d).encode() in b:print("PF401_PREFIX_SYNTHETIC_WORKSPACE_REFERENCE_PRESENT",reg)
(d/"evidence/compact-inputs.json").write_text(json.dumps(records,indent=2,sort_keys=True)+"\n")
print("PF401_COMPACT_TRACED_FILES",len(records),"BYTES",sum(r["bytes"] for r in records.values()))
