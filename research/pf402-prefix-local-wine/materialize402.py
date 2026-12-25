#!/usr/bin/env python3
"""Authenticate/materialize retained compact Wine and two prefix-local objects;
add only reviewed genuine official Debian x86 ELF dependency providers."""
import pathlib,sys,json,hashlib,shutil,os,subprocess,re
d=pathlib.Path(sys.argv[1]);src=d/"retained";m=json.loads((src/"manifest.json").read_text());root=d/"original"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def safe(n):
    p=pathlib.PurePosixPath(n);assert not p.is_absolute() and p.parts and all(x not in ("",".","..") for x in p.parts)
    return p
assert len(m["files"])==261 and m["total_bytes"]==354533342 and len(list((src/"blobs").iterdir()))==190
assert m["links"]=={"prefix/dosdevices/c:":"../drive_c"}
root.mkdir(mode=0o700)
for n in sorted(m["dirs"],key=lambda n:(len(safe(n).parts),n)):
    (root/safe(n)).mkdir(mode=0o700,parents=True,exist_ok=True)
for n,r in m["files"].items():
    p=root/safe(n);p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    blob=src/"blobs"/r["sha256"]
    assert blob.is_file() and blob.stat().st_size==r["bytes"] and sha(blob)==r["sha256"]
    assert r["mode"] in (0o600,0o700),n
    shutil.copyfile(blob,p);p.chmod(r["mode"]);os.utime(p,ns=(r["mtime_ns"],r["mtime_ns"]))
    assert sha(p)==r["sha256"]
(root/"prefix/dosdevices/c:").symlink_to("../drive_c")
assert (root/"prefix/dosdevices/c:").resolve()==(root/"prefix/drive_c").resolve()
# Only genuine observed or direct NEEDED transitive Debian provider packages.
providers={
"libbrotlicommon.so.1":"libbrotli1","libbrotlidec.so.1":"libbrotli1","libbz2.so.1.0":"libbz2-1.0",
"libcap.so.2":"libcap2","libdbus-1.so.3":"libdbus-1-3","libexpat.so.1":"libexpat1",
"libfontconfig.so.1":"libfontconfig1","libfreetype.so.6":"libfreetype6","libgcc_s.so.1":"libgcc-s1",
"libgcrypt.so.20":"libgcrypt20","libgpg-error.so.0":"libgpg-error0","liblz4.so.1":"liblz4-1",
"libpng16.so.16":"libpng16-16","libsystemd.so.0":"libsystemd0","libudev.so.1":"libudev1",
"libz.so.1":"zlib1g","libzstd.so.1":"libzstd1",
"libX11.so.6":"libx11-6","libXext.so.6":"libxext6","libxcb.so.1":"libxcb1",
"libXau.so.6":"libxau6","libXdmcp.so.6":"libxdmcp6","libbsd.so.0":"libbsd0","libmd.so.0":"libmd0",
}
licenses=d/"candidate-licenses";shutil.copytree(src/"licenses",licenses)
records={}
for pkg in sorted(set(providers.values())):
    matches=list((d/"libs/debs").glob(pkg+"_*_amd64.deb"))+list((d/"supplement/debs").glob(pkg+"_*_amd64.deb"))
    assert len(matches)==1,(pkg,matches)
    deb=matches[0];assert subprocess.check_output(["dpkg-deb","-f",str(deb),"Package"],text=True).strip()==pkg
    assert subprocess.check_output(["dpkg-deb","-f",str(deb),"Architecture"],text=True).strip()=="amd64"
    pkgroot=d/"debroot"/pkg;pkgroot.mkdir(parents=True)
    subprocess.check_call(["dpkg-deb","-x",str(deb),str(pkgroot)])
    license=pkgroot/"usr/share/doc"/pkg/"copyright"
    if pkg=="libgcc-s1":
        # Debian package's doc directory is a relative symlink to gcc-12-base.
        doc=license.parent;assert doc.is_symlink() and os.readlink(doc)=="gcc-12-base"
        assert subprocess.check_output(["dpkg-deb","-f",str(deb),"Version"],text=True).strip()=="12.2.0-14+deb12u1"
        official="https://metadata.ftp-master.debian.org/changelogs/main/g/gcc-12/gcc-12_12.2.0-14+deb12u1_copyright"
        data=subprocess.check_output(["curl","-fsSL","--proto","=https","--proto-redir","=https","--max-time","40",official])
        assert hashlib.sha256(data).hexdigest()=="da8191658b3452ce9caf31638ba61dab31a38c619fa39df119812e050f592fd3"
        (licenses/(pkg+".copyright")).write_bytes(data)
        shutil.copyfile("/usr/share/common-licenses/GPL-3",licenses/"GPL-3")
    else:
        assert license.is_file(),pkg;shutil.copyfile(license,licenses/(pkg+".copyright"))
    for soname,pname in providers.items():
        if pname!=pkg:continue
        found=[p for p in (pkgroot/"usr/lib/x86_64-linux-gnu"/soname,pkgroot/"lib/x86_64-linux-gnu"/soname) if p.is_file()]
        assert len(found)==1,(pkg,soname,found)
        resolved=found[0].resolve(strict=True);resolved.relative_to(pkgroot.resolve())
        q=root/"guest-libs"/soname;assert not q.exists()
        shutil.copyfile(resolved,q);q.chmod(0o600)
        header=subprocess.check_output(["readelf","-W","-h","-d","-V",str(q)],text=True)
        assert "Advanced Micro Devices X86-64" in header and "(TEXTREL)" not in header
        versions={tuple(map(int,v.split("."))) for v in re.findall(r"GLIBC_([0-9]+(?:\.[0-9]+)+)",header)}
        assert not versions or max(versions)<=(2,36)
        records[soname]={"package":pkg,"deb_sha256":sha(deb),"version":subprocess.check_output(["dpkg-deb","-f",str(deb),"Version"],text=True).strip(),"sha256":sha(q),"bytes":q.stat().st_size,"needed":sorted(set(re.findall(r"Shared library: \[([^\]]+)\]",header)))}
(d/"evidence/debian-providers.json").write_text(json.dumps(records,indent=2,sort_keys=True)+"\n")
# Create a pristine modified copy; exactly two Wine object changes.
new=d/"updated";shutil.copytree(root,new,symlinks=True,copy_function=shutil.copy2)
pairs={"wine-wow64/bin/wineserver":("wineserver","88d422699839d38c0a92332b193a3d907f399b38e234af4d08bbd4eeff0a4074","1f5a8a2275d239d66a847e776670ee6ce40a423a8a176563f82171333b648b71"),"wine-wow64/lib/wine/x86_64-unix/ntdll.so":("ntdll.so","7504b0d47b1f885dcf11dd06a5856bf58fa45c96b9e06e3e78ab5f12f5336d68","9c7f7a3882749862ddad93482af6408dc18618008775c0260606d6f1bd7bac56")}
for rel,(n,prior,target) in pairs.items():
    p=root/rel;q=new/rel;obj=d/"pair"/n
    assert sha(p)==prior and sha(q)==prior and sha(obj)==target
    st=q.stat();shutil.copyfile(obj,q);q.chmod(st.st_mode&0o777);os.utime(q,ns=(st.st_atime_ns,st.st_mtime_ns))
def files(p):return {str(q.relative_to(p)):sha(q) for q in p.rglob("*") if q.is_file() and not q.is_symlink()}
a=files(root);b=files(new);assert a.keys()==b.keys() and {n for n in a if a[n]!=b[n]}==set(pairs)
print("PF402_EXACT_TWO_WINE_OBJECT_REPLACEMENTS_OTHER_FILES_UNCHANGED",len(a)-2)
# Verify every direct ELF NEEDED can be staged or is an explicit Linux libc family wrapper.
allowed={"libc.so.6","libm.so.6","libdl.so.2","libpthread.so.0","librt.so.1","ld-linux-x86-64.so.2","libresolv.so.2","libutil.so.1"}
elf={}
for n in b:
    p=new/n
    with p.open("rb") as f:
        if f.read(4)!=b"\x7fELF":continue
    s=subprocess.check_output(["readelf","-W","-d",str(p)],text=True)
    elf[n]=sorted(set(re.findall(r"Shared library: \[([^\]]+)\]",s)))
available={pathlib.Path(n).name for n in elf}
unknown=sorted({lib for needed in elf.values() for lib in needed if lib not in allowed|available})
assert not unknown,unknown
(d/"evidence/elf-needed-closure.json").write_text(json.dumps(elf,indent=2,sort_keys=True)+"\n")
print("PF402_RETAINED_COMPACT_AND_OFFICIAL_DEBIAN_DIRECT_ELF_CLOSURE",len(elf),len(records))
# Dedup candidate before execution; preserve pristine source and explicit symlink only.
o=d/"candidate";blobs=o/"blobs";blobs.mkdir(parents=True)
manifest={"files":{},"dirs":[],"links":{},"total_bytes":0}
for p in sorted(new.rglob("*")):
    n=str(p.relative_to(new))
    if p.is_symlink():
        assert n=="prefix/dosdevices/c:" and os.readlink(p)=="../drive_c";manifest["links"][n]=os.readlink(p);continue
    if p.is_dir():manifest["dirs"].append(n);continue
    h=sha(p);st=p.stat();manifest["files"][n]={"sha256":h,"bytes":st.st_size,"mode":st.st_mode&0o777,"mtime_ns":st.st_mtime_ns}
    manifest["total_bytes"]+=st.st_size
    if not (blobs/h).exists():shutil.copyfile(p,blobs/h)
assert manifest["total_bytes"]<=512*1024*1024
(o/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
shutil.copytree(licenses,o/"licenses")
(d/"evidence/final-manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
print("PF402_COMPACT_PRISTINE_BYTES",manifest["total_bytes"],"FILES",len(manifest["files"]),"UNIQUE",len(list(blobs.iterdir())))
