#!/usr/bin/env python3
"""Experimental headless console subset only; preserve original candidate.
No synthetic DLLs or compatibility stubs, use genuine Wine configuration."""
import pathlib,sys,json,hashlib,shutil,os,copy,re
d=pathlib.Path(sys.argv[1]);src=d/"retained";old=json.loads((src/"manifest.json").read_text());m=copy.deepcopy(old)
omit_unix=("winex11.so","dnsapi.so","winebus.so","winebth.so")
omit_libs=("libX11.so.6","libXext.so.6","libxcb.so.1","libXau.so.6","libXdmcp.so.6","libbsd.so.0","libmd.so.0",
           "libfontconfig.so.1","libexpat.so.1","libudev.so.1","libdbus-1.so.3","libsystemd.so.0","libcap.so.2",
           "libgcrypt.so.20","libgpg-error.so.0","liblz4.so.1","libzstd.so.1")
omitted={"wine-wow64/lib/wine/x86_64-unix/"+n for n in omit_unix}|{"guest-libs/"+n for n in omit_libs}
assert len(old["files"])==285 and omitted<=set(old["files"])
for p in omitted:del m["files"][p]
# Wine service settings: standard Start=4 (disabled) only for the two optional
# HID/Bluetooth drivers in this synthetic headless diagnostic prefix.
key="prefix/system.reg";reg=old["files"][key];b=(src/"blobs"/reg["sha256"]).read_bytes()
assert hashlib.sha256(b).hexdigest()==reg["sha256"]
lines=b.splitlines(keepends=True);target=None;seen=set()
heads={b"[System\\\\ControlSet001\\\\Services\\\\winebus]":"winebus",b"[System\\\\ControlSet001\\\\Services\\\\winebth]":"winebth"}
for i,line in enumerate(lines):
    if line.startswith(b"["):
        target=next((v for h,v in heads.items() if line.startswith(h)),None)
    if target and line.rstrip(b"\r\n")==b'"Start"=dword:00000003':
        assert target not in seen;seen.add(target);lines[i]=line.replace(b"00000003",b"00000004")
assert seen=={"winebus","winebth"},seen
b2=b"".join(lines);assert len(b)==len(b2) and sum(x!=y for x,y in zip(b,b2))==2
h=hashlib.sha256(b2).hexdigest();m["files"][key]["sha256"]=h
m["total_bytes"]=sum(r["bytes"] for r in m["files"].values())
o=d/"candidate";blobs=o/"blobs";blobs.mkdir(parents=True)
for r in m["files"].values():
    dest=blobs/r["sha256"]
    if dest.exists():continue
    if r["sha256"]==h:dest.write_bytes(b2)
    else:
        f=src/"blobs"/r["sha256"];assert f.is_file() and f.stat().st_size==r["bytes"] and hashlib.sha256(f.read_bytes()).hexdigest()==r["sha256"];shutil.copyfile(f,dest)
(o/"manifest.json").write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
shutil.copytree(src/"licenses",o/"licenses")
config={"scope":"fixed offline console diagnostic only, no GUI/network/devices/game","disabled_services":{"winebus":4,"winebth":4},"WINEDLLOVERRIDES":"mscoree,mshtml=;dnsapi=;winex11.drv=","omitted":sorted(omitted),"registry_original_sha256":reg["sha256"],"registry_headless_sha256":h}
(o/"headless-profile.json").write_text(json.dumps(config,indent=2,sort_keys=True)+"\n")
(d/"evidence/headless-profile.json").write_text(json.dumps(config,indent=2,sort_keys=True)+"\n")
assert set(old["files"])-set(m["files"])==omitted
assert {n for n in m["files"] if m["files"][n]!=old["files"][n]}=={key}
print("PF403_ONLY_OPTIONAL_OMISSIONS_AND_TWO_SYNTHETIC_SERVICE_START_VALUES",len(omitted))
print("PF403_HEADLESS_FILES_BYTES_UNIQUE",len(m["files"]),m["total_bytes"],len(list(blobs.iterdir())))
# Recompute exact static name inventory by filtering the prior audited import rows.
rows=json.loads((d/"prior/bionic-symbol-availability.json").read_text());missing=[]
for n,row in list(rows.items()):
    row["imports"]=[i for i in row["imports"] if i["file"] not in omitted]
    if not row["imports"]:del rows[n];continue
    row["guest_provider"]=[p for p in row["guest_provider"] if p not in omitted]
    if not(row["guest_provider"] or row["candidate_custom"] or row["candidate_public_name"] or row["ndk31_public_name"] or row["candidate_alias_matches"]):missing.append(n)
(d/"evidence/bionic-symbol-availability.json").write_text(json.dumps(rows,indent=2,sort_keys=True)+"\n")
(d/"evidence/needs-review.json").write_text(json.dumps(sorted(missing),indent=2)+"\n")
print("PF403_FILTERED_STATIC_IMPORT_NAMES",len(rows),"NO_OBVIOUS_PROVIDER",sorted(missing))
# Exact private host chroot runtime materialization.
root=d/"chroot/runtime";root.mkdir(parents=True)
def safe(n):
    p=pathlib.PurePosixPath(n);assert not p.is_absolute() and p.parts and all(x not in ("",".","..") for x in p.parts);return p
for n in sorted(m["dirs"],key=lambda n:(len(safe(n).parts),n)):(root/safe(n)).mkdir(mode=0o700,parents=True,exist_ok=True)
for n,r in m["files"].items():
    q=root/safe(n);q.parent.mkdir(mode=0o700,parents=True,exist_ok=True);blob=blobs/r["sha256"];shutil.copyfile(blob,q);q.chmod(r["mode"]);os.utime(q,ns=(r["mtime_ns"],r["mtime_ns"]))
    assert hashlib.sha256(q.read_bytes()).hexdigest()==r["sha256"]
assert m["links"]=={"prefix/dosdevices/c:":"../drive_c"}
(root/"prefix/dosdevices/c:").symlink_to("../drive_c")
assert (root/"prefix/dosdevices/c:").resolve()==(root/"prefix/drive_c").resolve()
