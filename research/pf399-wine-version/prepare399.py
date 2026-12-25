#!/usr/bin/env python3
"""Exact retained Wine11 version-only payload. Never unpack a complete root or
follow archive paths outside the explicitly reviewed loader/server members."""
import pathlib,tarfile,posixpath,hashlib,sys,json,subprocess,re,shutil
archive,debroot,out,evidence=map(pathlib.Path,sys.argv[1:])
out.mkdir(exist_ok=True);evidence.mkdir(exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(archive.read_bytes())=="1950fb73589be98a499cd27518e4c5b514a19cc12628e5be21f388e60c66425a"
records={}
with tarfile.open(archive,"r:gz") as t:
    members={}
    for m in t.getmembers():
        name=m.name.removeprefix("./").rstrip("/")
        if not name:continue
        assert name not in members,name
        members[name]=m
    candidates=[n for n in members if n.endswith(("/bin/wine","/bin/wineserver","/x86_64-unix/wine","/x86_64-unix/ntdll.so"))]
    (evidence/"wine-version-members.json").write_text(json.dumps([{"name":n,"type":members[n].type.decode(errors="replace"),"link":members[n].linkname,"size":members[n].size} for n in candidates],indent=2)+"\n")
    allowed_loader={"wine-wow64/bin/wine","wine-wow64/lib/wine/x86_64-unix/wine"}
    def regular(n,allowed):
        m=members[n]
        if m.issym() or m.islnk():
            target=posixpath.normpath(posixpath.join(posixpath.dirname(n),m.linkname)) if m.issym() else posixpath.normpath(m.linkname.removeprefix("./"))
            assert target in allowed,(n,target)
            m=members[target];n=target
        assert m.isfile() and 0<m.size<=64*1024*1024,(n,m.type,m.size)
        return n,t.extractfile(m).read()
    assert all(n in members and members[n].isfile() for n in allowed_loader),candidates
    paths=[
        ("wine-wow64/bin/wine",{"wine-wow64/bin/wine"},"wine-wow64/bin/wine"),
        ("wine-wow64/lib/wine/x86_64-unix/wine",{"wine-wow64/lib/wine/x86_64-unix/wine"},"wine-wow64/lib/wine/x86_64-unix/wine"),
        ("wine-wow64/lib/wine/x86_64-unix/ntdll.so",{"wine-wow64/lib/wine/x86_64-unix/ntdll.so"},"wine-wow64/lib/wine/x86_64-unix/ntdll.so"),
        ("wine-wow64/bin/wineserver",{"wine-wow64/bin/wineserver","wine-wow64/lib/wine/x86_64-unix/wineserver"},"wine-wow64/bin/wineserver"),
    ]
    for name,allowed,dst in paths:
        original,b=regular(name,allowed)
        assert b[:6]==b"\x7fELF\x02\x01" and b[18:20]==b"\x3e\x00",(original,"not x86-64 ELF")
        p=out/dst;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o700 if p.name in ("wine","wineserver") else 0o600)
        records[dst]={"source":"wine-bookworm.tar.gz:"+original,"bytes":len(b),"sha256":sha(b)}
# These retained official Debian providers are the only permitted guest libraries.
providers={
    "libunwind.so.8":"libunwind8",
    "libunwind-x86_64.so.8":"libunwind8",
    "liblzma.so.5":"liblzma5",
    "libgcc_s.so.1":"libgcc-s1",
}
wrapped={"libc.so.6","libm.so.6","libdl.so.2","libpthread.so.0","librt.so.1","libresolv.so.2","libutil.so.1","libbsd.so.0","ld-linux-x86-64.so.2"}
pending=[out/p for p in records];known=set();dependencies={}
while pending:
    p=pending.pop(0);rel=str(p.relative_to(out))
    info=subprocess.check_output(["readelf","-W","-h","-l","-d","-V",str(p)],text=True)
    assert "Advanced Micro Devices X86-64" in info
    assert "RWE" not in info and "(TEXTREL)" not in info
    assert not re.search(r"\((RPATH|RUNPATH)\)",info),rel
    versions={tuple(map(int,v.split("."))) for v in re.findall(r"GLIBC_([0-9]+(?:\.[0-9]+)+)",info)}
    assert not versions or max(versions)<=(2,36),(rel,versions)
    needed=sorted(set(re.findall(r"Shared library: \[([^\]]+)\]",info)))
    dependencies[rel]={"needed":needed,"max_glibc":".".join(map(str,max(versions))) if versions else None}
    (evidence/(p.name+".elf.txt")).write_text(info)
    for n in needed:
        if n in wrapped or n in known:continue
        assert n in providers,(rel,n,"unreviewed dependency")
        root=debroot/providers[n]
        matches=list(root.glob("usr/lib/x86_64-linux-gnu/"+n))+list(root.glob("lib/x86_64-linux-gnu/"+n))
        assert len(matches)==1,(n,matches)
        src=matches[0].resolve(strict=True);src.relative_to(root.resolve());assert src.is_file()
        b=src.read_bytes();assert b[:6]==b"\x7fELF\x02\x01" and b[18:20]==b"\x3e\x00"
        dst=out/"guest-libs"/n;dst.parent.mkdir(exist_ok=True);dst.write_bytes(b);dst.chmod(0o600)
        records[str(dst.relative_to(out))]={"source":providers[n]+":"+str(src.relative_to(root)),"bytes":len(b),"sha256":sha(b)}
        known.add(n);pending.append(dst)
(evidence/"dependencies.json").write_text(json.dumps(dependencies,indent=2,sort_keys=True)+"\n")
(evidence/"payload-pins.json").write_text(json.dumps(records,indent=2,sort_keys=True)+"\n")
for n in sorted({providers[n] for n in known}):
    src=debroot/n/"usr/share/doc"/n/"copyright"
    assert src.is_file(),src
    dst=out/"licenses"/(n+".copyright");dst.parent.mkdir(exist_ok=True);shutil.copyfile(src,dst)
print("PF399_MINIMAL_EXACT_WINE_VERSION_PAYLOAD_AND_X86_PROVIDER_CLOSURE",len(records),sorted(known))
print(json.dumps(dependencies,sort_keys=True))
