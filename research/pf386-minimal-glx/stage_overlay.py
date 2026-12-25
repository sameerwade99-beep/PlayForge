"""Apply exact historical PF360 graphics supplement/DEBs to an isolated
copy-on-write host mount. No original image mutations, no maintainer scripts,
no Wine execution. Retain exact archive member SHA and package metadata."""
import pathlib,sys,zlib,hashlib,subprocess,tarfile,io
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf342-guest"))
from build import parse
raw_path,merged,work,evidence=map(pathlib.Path,sys.argv[1:])
raw=raw_path.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="f03722724c99e537aa3910850de8cc09289f3e9ce07a343c90010320540f34cb"
entries={}
while raw:
    dec=zlib.decompressobj(31);b=dec.decompress(raw)+dec.flush();assert dec.eof
    for n,h,data in parse(b):
        n=n.lstrip("./")
        if h[1]&0o170000==0o100000:entries[n]=(h,data)
    raw=dec.unused_data
orig=entries["init"][1].decode();guest=entries["init-guest"][1].decode()
assert "/bin/busybox tar -xzf /pf320-supplement.tar.gz -C /newroot" in orig
assert "/bin/busybox cp -a /pf353-graphics/pf250c /newroot/pf250c" in orig
assert "dpkg --unpack /pf250c/debs/*.deb" in guest
assert "done < /pf250c/modules/load" in guest
work.mkdir(exist_ok=True)
def save(n,path):
    h,data=entries[n];path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data);path.chmod(h[1]&0o755)
    assert path.read_bytes()==data
    return f"{hashlib.sha256(data).hexdigest()}\t{len(data)}\t{n}"
rows=[]
supp=work/"pf320-supplement.tar.gz"
rows.append(save("pf320-supplement.tar.gz",supp))
assert supp.stat().st_size==22068731
# Exact tar member overlay semantics - no path traversal out of the intended root.
with tarfile.open(supp) as t:
    for m in t:
        p=pathlib.PurePosixPath(m.name)
        assert not p.is_absolute() and ".." not in p.parts
subprocess.run(["tar","-xzf",str(supp),"-C",str(merged)],check=True)
prefix="pf353-graphics/pf250c/"
deb_names=sorted(n for n in entries if n.startswith(prefix+"debs/") and n.endswith(".deb"))
assert 0<len(deb_names)<=100
packages=[]
for n in deb_names:
    p=work/pathlib.PurePosixPath(n).name
    rows.append(save(n,p))
    info=subprocess.check_output(["dpkg-deb","-f",str(p)],text=True)
    fields={line.split(": ",1)[0]:line.split(": ",1)[1] for line in info.splitlines() if ": " in line and not line.startswith(" ")}
    packages.append((fields["Package"],fields["Architecture"],fields["Version"]))
    subprocess.run(["dpkg-deb","-x",str(p),str(merged)],check=True)
for n in sorted(entries):
    if n.startswith(prefix) and not n.startswith(prefix+"debs/"):
        rel=n[len(prefix):]
        assert rel and ".." not in pathlib.PurePosixPath(rel).parts
        rows.append(save(n,merged/"pf250c"/rel))
rows.append(save("pf353-x11-reference",merged/"pf353-x11-reference"))
assert (merged/"usr/bin/glxinfo").is_file()
assert (merged/"usr/lib/x86_64-linux-gnu/dri/virtio_gpu_dri.so").is_file()
assert any(n=="libegl-mesa0" and v=="22.3.6-1+deb12u2" for n,a,v in packages),packages
assert any(n=="mesa-utils-bin" and v=="8.5.0-1" for n,a,v in packages),packages
# DRI is supplied by authenticated base/supplement, not these 18 DEBs.
# Record actual source file hash without inventing its package ownership.
dri=merged/"usr/lib/x86_64-linux-gnu/dri/virtio_gpu_dri.so"
with dri.open("rb") as f: (evidence/"exact-dri.sha256").write_text(hashlib.file_digest(f,"sha256").hexdigest()+"  virtio_gpu_dri.so\n")
subprocess.run(["ldconfig","-r",str(merged)],check=True)
(evidence/"exact-overlay-members.tsv").write_text("\n".join(rows)+"\n")
(evidence/"exact-overlay-packages.tsv").write_text("".join("\t".join(p)+"\n" for p in sorted(packages)))
(evidence/"original-init.txt").write_text(orig)
(evidence/"original-init-guest.txt").write_text(guest)
print("PF386_EXACT_HISTORICAL_OVERLAY_OK",len(deb_names),len(rows))
print("\n".join("\t".join(p) for p in sorted(packages)))
