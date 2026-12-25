"""Stage one new QEMU executable. No old library or engine overwritten.
Only remove the build runtime path and replace the exact existing VirGL DT_NEEDED
with the already signed isolated library name; independently audit ELF, symbols and bytes."""
from pathlib import Path
import hashlib,json,re,struct,subprocess,sys
pre,original,renderer,epoxy,out=map(Path,sys.argv[1:])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cmd(*args):return subprocess.check_output(args,text=True)
def symbols(p,flag):
    return {line.split()[-1].split("@")[0] for line in cmd("nm","-D",flag,str(p)).splitlines() if line.strip()}
def readelf(p):return cmd("readelf","-W","-h","-l","-d","-V",str(p))
def needed(s):return re.findall(r"Shared library: \[([^\]]+)\]",s)
def elf(data):
    assert data[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",data,18)[0]==183
    assert struct.unpack_from("<H",data,16)[0]==3, "PIE/ET_DYN"
    phoff=struct.unpack_from("<Q",data,32)[0];entsize,count=struct.unpack_from("<HH",data,54)
    assert entsize==56 and phoff+count*entsize<=len(data)
    ph=[struct.unpack_from("<IIQQQQQQ",data,phoff+i*entsize) for i in range(count)]
    for x in ph:
        if x[0]==1:
            assert x[7]>=16384 and (x[2]-x[3])%16384==0 and not(x[1]&2 and x[1]&1)
        elif x[0]==0x6474e551:
            assert not(x[1]&1),"executable stack"
    dyn,=[x for x in ph if x[0]==2]
    off,size=dyn[2],dyn[5];entries=[]
    for pos in range(off,off+size,16):
        t,v=struct.unpack_from("<qQ",data,pos)
        if not t:break
        entries.append((t,v))
    va,=[v for t,v in entries if t==5];sz,=[v for t,v in entries if t==10]
    so,=[x[2]+va-x[3] for x in ph if x[0]==1 and x[3]<=va and va+sz<=x[3]+x[5]]
    return ph,off,size,entries,so,sz
def string(data,off,sz,index):
    assert index<sz
    end=data.index(b"\0",off+index,off+sz)
    return data[off+index:end]
p=pre.read_bytes();o=original.read_bytes()
assert len(p)==len(o)
ph,off,size,entries,so,sz=elf(o)
php,offp,sizep,entriesp,sop,szp=elf(p)
assert (ph,off,size,so,sz)==(php,offp,sizep,sop,szp)
assert all(off<=i<off+size or so<=i<so+sz for i,(a,b) in enumerate(zip(p,o)) if a!=b),"runpath removal touched unrelated bytes"
preinfo,info=readelf(pre),readelf(original)
assert len(re.findall(r"\b(?:RUNPATH|RPATH)\b",preinfo))==1
assert not re.search(r"\b(?:RUNPATH|RPATH|TEXTREL)\b",info)
assert needed(preinfo)==needed(info)
assert "/system/bin/linker64" in info
assert not re.search(r"GLIBC_[0-9]|libc\.so\.6|ld-linux|libGLX|libX11|libgbm|libdrm",info)
assert set(needed(info))<={"libc.so","libm.so","libdl.so","libz.so","libepoxy.so","libvirglrenderer.so"}
assert {"libepoxy.so","libvirglrenderer.so"}<=set(needed(info))
assert sha(renderer)=="d5b633bf423e7307d546d6491b65e5bc7cb4b9f4ad63d2c304d624ec78dcdcb9"
assert sha(epoxy)=="ff56198535c874bfc62dc6df83642983578a551bc2216d39814bfd832cdddcf0"
old=b"libvirglrenderer.so";new=b"libvirglrende256.so"
assert len(old)==len(new)
indices=[v for t,v in entries if t==1 and string(o,so,sz,v)==old]
i,=indices;assert i>0 and o[so+i-1]==0
assert all(not(i<v<i+len(old)) for t,v in entries if t in (1,14,15,29))
position=so+i
staged=out/"libplayforge_qemu_desktop394.so"
staged.write_bytes(o[:position]+new+o[position+len(old):])
staged.chmod(0o755)
s=staged.read_bytes()
assert len(s)==len(o) and s[:position]==o[:position] and s[position+len(old):]==o[position+len(old):]
assert elf(s)==elf(o)
stageinfo=readelf(staged)
assert stageinfo.replace(new.decode(),old.decode())==info
assert needed(stageinfo)==[x.replace(old.decode(),new.decode()) for x in needed(info)]
refs=symbols(staged,"--undefined-only")
renderer_exports=symbols(renderer,"--defined-only");epoxy_exports=symbols(epoxy,"--defined-only")
assert all(x in renderer_exports for x in refs if x.startswith("virgl_"))
assert all(x in epoxy_exports for x in refs if x.startswith("epoxy_"))
assert any(x.startswith("virgl_renderer_") for x in refs)
for marker in (b"PLAYFORGE_DATA_DISK_PATH",b"PLAYFORGE_DATA_DISK_BYTES",b"PLAYFORGE_SCRATCH_DISK_PATH",b"PLAYFORGE_FIXED_SYNC_IO_ACTIVE",b"PLAYFORGE_184_FIXED_MAX_TRANSFER",b"PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED",b"PF251_ANDROID_QEMU_EGL_PIXEL_OK",b"PF256B_NATIVE_CAPABILITY_POLICY=upstream_no_forced_bits",b"PF251C_VIRGL_CALLBACK_INIT_RESULT",b"PF392_ANDROID_DESKTOP_GL_VERIFIED",b"PF392_ANDROID_DESKTOP_DERIVATIVE_PIXEL_OK",b"PF392_ANDROID_VIRGL_DESKTOP_CALLBACK_SELECTED",b"PF394_DESKTOP_OWNER_BOUND",b"PF394_DESKTOP_CREATE_BEGIN",b"PF394_DESKTOP_CREATE_RESULT",b"PF394_DESKTOP_CURRENT_RESULT",b"PF394_DESKTOP_INIT_NO_VALID_CONTEXT_REJECTED",b"PF394_DESKTOP_VIRGL_INIT_RETURN",b"PLAYFORGE_177_REJECT_STACK",b"PLAYFORGE_312_DATA_SYNC_IO_ACTIVE"):
    assert marker in s,marker
assert b"PLAYFORGE_184_HOST_RAW" not in s
(out/"engine-elf.txt").write_text(stageinfo)
(out/"manifest.json").write_text(json.dumps({"scope":"separate reviewed Android ARM64 API34 desktop context callback repair; host callback/Wine tested independently; device pending, no APK","engine":staged.name,"bytes":len(s),"sha256":sha(staged),"before_runpath_sha256":sha(pre),"unisolated_sha256":sha(original),"renderer_sha256":sha(renderer),"epoxy_sha256":sha(epoxy),"dependencies":needed(stageinfo),"isolation_changed_offset":position,"source_proven_run":51813261694,"source_proven_artifact":17859591542,"protected_previous_files_changed":0},indent=2))
print((out/"manifest.json").read_text())
print("PF394_REPAIRED_DESKTOP_ENGINE_ISOLATED_DEPENDENCY_AND_ANDROID_ABI_OK")
