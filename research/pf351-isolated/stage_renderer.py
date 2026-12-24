#!/usr/bin/env python3
"""Verify and isolate trace-only renderer with original unmodified QEMU/epoxy."""
import sys, subprocess, pathlib, re, struct, hashlib, json
original, candidate, out = map(pathlib.Path, sys.argv[1:])
base = original / "libvirglrenderer.so"
epoxy = original / "libepoxy.so"
engine = original / "qemu-android-virgl-251a"
def run(*args): return subprocess.check_output(args, text=True)
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def symbols(p, flag):
    return {line.split()[-1].split("@")[0] for line in run("nm","-D",flag,str(p)).splitlines() if line.strip()}
def needed(p):
    return set(re.findall(r"\(NEEDED\).*?\[(.*?)\]", run("readelf","-Wd",str(p))))
assert symbols(base,"--defined-only") == symbols(candidate,"--defined-only"), "ABI exports changed"
assert needed(candidate) <= needed(base), "new library dependency"
assert all(s in symbols(epoxy,"--defined-only") for s in symbols(candidate,"--undefined-only") if s.startswith("epoxy_")), "existing epoxy lacks entry point"
raw = candidate.read_bytes()
assert raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",raw,18)[0]==183
phoff=struct.unpack_from("<Q",raw,32)[0]
entsize,count=struct.unpack_from("<HH",raw,54)
assert entsize==56 and phoff+count*entsize<=len(raw)
ph=[struct.unpack_from("<IIQQQQQQ",raw,phoff+i*entsize) for i in range(count)]
for x in ph:
    if x[0]==1:
        assert x[7]>=16384 and (x[2]-x[3])%16384==0
        assert not (x[1]&2 and x[1]&1), "RWX segment"
dyn,=[x for x in ph if x[0]==2]
_,_,off,_,_,size,_,_=dyn
entries=[]
for pos in range(off,off+size,16):
    t,v=struct.unpack_from("<qQ",raw,pos)
    if t==0: break
    entries.append((t,v))
strva,=[v for t,v in entries if t==5]
strsz,=[v for t,v in entries if t==10]
baseoff,=[x[2]+strva-x[3] for x in ph if x[0]==1 and x[3]<=strva and strva+strsz<=x[3]+x[5]]
old=b"libvirglrenderer.so"
new=b"libvirglrende256.so"
assert len(old)==len(new)
matches=[baseoff+v for t,v in entries if t==14 and v+len(old)<strsz and raw[baseoff+v:baseoff+v+len(old)+1]==old+b"\0"]
i,=matches
assert raw[i-1]==0
staged=out/"libvirglrende256.so"
staged.write_bytes(raw[:i]+new+raw[i+len(old):])
assert len(staged.read_bytes())==len(raw)
assert staged.read_bytes()[:phoff+count*entsize]==raw[:phoff+count*entsize]
assert run("readelf","-W","-d","-l",str(candidate)).replace(old.decode(),new.decode())==run("readelf","-W","-d","-l",str(staged))
assert symbols(staged,"--defined-only")==symbols(base,"--defined-only")
assert b"PF252A_DUAL_SRC_BLEND_DISABLED" not in raw
assert b"PF256B_NATIVE_CAPABILITY_POLICY=upstream_no_forced_bits" in engine.read_bytes()
for needle in [b"PF348_LINK seq=",b"PLAYFORGE_PF348_TRACE",b"PF351_VARIANT path=",b"PF351_EXTENSION ",b"PF351_LINK_ERROR program="]:
    assert needle in raw
assert not re.search(r"TEXTREL",run("readelf","-Wd",str(staged)))
(out/"candidate-elf.txt").write_text(run("readelf","-WhldWs",str(staged)))
manifest={"scope":"PF351 Android ARM64 API34 candidate with plain ordinary GLES locations and separately keyed dual-source variant; hosted actually verified, not run on Android, not signed","host_verified_run":51573202161,"host_verified_artifact":17762778158,"ordinary_gles_plain_location_fix":True,"source_run":49126700390,"source_artifact":16682121058,"old_engine_sha256":digest(engine),"old_epoxy_sha256":digest(epoxy),"old_renderer_sha256":digest(base),"candidate_unisolated_sha256":digest(candidate),"staged_name":staged.name,"staged_sha256":digest(staged),"staged_bytes":staged.stat().st_size,"trace_env":"PLAYFORGE_PF348_TRACE=1","abi_exports_match":True,"needed_subset":True,"original_epoxy_exports_verified":True,"android_16k_pt_load_verified":True,"device_verified":False,"apk_built":False}
(out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
(out/"libvirglrenderer.so").write_bytes(raw)
assert digest(out/"libvirglrenderer.so")==manifest["candidate_unisolated_sha256"]
print(json.dumps(manifest,indent=2))
