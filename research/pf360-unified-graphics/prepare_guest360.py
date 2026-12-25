"""PF360 research-only additive graphics diagnostic guest, exact PF355 base."""
import gzip,hashlib,json,pathlib,subprocess,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf342-guest"))
from build import parse,pack
def sha(data):return hashlib.sha256(data).hexdigest()
def once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)
old,prefix,exe,out=map(pathlib.Path,sys.argv[1:])
raw=old.read_bytes();boot=prefix.read_bytes();pe=exe.read_bytes()
assert len(raw)==36994324 and sha(raw)=="d7ee2d6d4b60407c6e1b81d52ade6c4070ba4946941ccd024e0456c18509f586"
assert sha(boot)=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26" and raw.startswith(boot)
assert pe[:2]==b"MZ" and 1<=len(pe)<=1024*1024
pe_sha=sha(pe)
entries=parse(gzip.decompress(raw[len(boot):]))
assert sum(n=="init-guest" for n,h,b in entries)==sum(n=="init" for n,h,b in entries)==1
assert not any(n=="pf360-graphics.exe" for n,h,b in entries)
init=next(b for n,h,b in entries if n=="init").decode()
guest=next(b for n,h,b in entries if n=="init-guest").decode()
transfer=r'''
test -f /pf360-graphics.exe
test ! -e /newroot/home/pfprobe/pf309/pf360-graphics.exe
/bin/busybox cp /pf360-graphics.exe /newroot/home/pfprobe/pf309/pf360-graphics.exe
/bin/busybox chmod 0555 /newroot/home/pfprobe/pf309/pf360-graphics.exe
/bin/busybox cmp /pf360-graphics.exe /newroot/home/pfprobe/pf309/pf360-graphics.exe
echo PF360_TRUSTED_SYNTHETIC_GRAPHICS_EXE_STAGED
'''
new_init=once(init,'echo PF355_CONTROL_METADATA_ONLY\n',transfer+'echo PF355_CONTROL_METADATA_ONLY\n')
glx_anchor='setpriv --reuid=1000 --regid=1000 --clear-groups env -i HOME=/home/pfprobe PATH=/usr/bin:/bin DISPLAY=:99 GALLIUM_DRIVER=virgl glxinfo -B > /tmp/pf250c-glx.log 2>&1 || { cat /tmp/pf250c-glx.log; exit 1; }\n'
probe=r'''
  test -z "${MESA_GL_VERSION_OVERRIDE:-}"
  test -z "${MESA_GLSL_VERSION_OVERRIDE:-}"
  test "$(stat -c %s /tmp/pf250c-glx.log)" -le 8192
  echo PF360_GLXINFO_B_BEGIN
  cat /tmp/pf250c-glx.log
  echo PF360_GLXINFO_B_END
  test ! -e /tmp/pf360-glxinfo.txt && test ! -e /tmp/pf360-extensions.txt
  setpriv --reuid=1000 --regid=1000 --clear-groups env -i HOME=/home/pfprobe PATH=/usr/bin:/bin DISPLAY=:99 GALLIUM_DRIVER=virgl timeout 30 glxinfo > /tmp/pf360-glxinfo.txt
  test "$(stat -c %s /tmp/pf360-glxinfo.txt)" -le 1048576
  echo PF360_GLSL_GLES_BEGIN
  grep -E 'shading language|OpenGL ES' /tmp/pf360-glxinfo.txt
  echo PF360_GLSL_GLES_END
  LC_ALL=C grep -oE 'GL_(ARB|EXT|NV)_[A-Za-z0-9_]+' /tmp/pf360-glxinfo.txt | LC_ALL=C sort -u > /tmp/pf360-extensions.txt
  pf360_count=$(wc -l < /tmp/pf360-extensions.txt)
  test "$pf360_count" -gt 0 && test "$pf360_count" -le 1024
  test "$(stat -c %s /tmp/pf360-extensions.txt)" -le 65536
  pf360_sha=$(sha256sum /tmp/pf360-extensions.txt | awk '{print $1}')
  echo "PF360_GL_EXTENSIONS_META count=$pf360_count sha256=$pf360_sha"
  echo PF360_GL_EXTENSIONS_BEGIN
  cat /tmp/pf360-extensions.txt
  echo PF360_GL_EXTENSIONS_END
  rm /tmp/pf360-glxinfo.txt /tmp/pf360-extensions.txt
'''
new=once(guest,glx_anchor,glx_anchor+probe)
select=r'''
  executable=/home/pfprobe/pf309/pf360-graphics.exe
  test -f "$executable" && test ! -L "$executable"
  printf '%s  %s\n' '__PE_SHA__' "$executable" | sha256sum -c -
  echo PF360_ONLY_FIXED_SYNTHETIC_EXECUTABLE
  cd "$(dirname "$executable")"'''
select=select.replace("__PE_SHA__",pe_sha)
new=once(new,'  echo PF355_DIRECT_ENTRY_READY\n  cd "$(dirname "$executable")"','  echo PF355_DIRECT_ENTRY_READY\n'+select)
matrix=r'''
  pf360_file=$(find /home/pfprobe -type f -name pf360-matrix.txt)
  test -n "$pf360_file" && test "$(printf '%s\n' "$pf360_file" | wc -l)" = 1
  test -f "$pf360_file" && test ! -L "$pf360_file"
  test "$(stat -c %s "$pf360_file")" -lt 512
  test "$(wc -l < "$pf360_file")" = 1
  echo PF360_D3D_MATRIX_BEGIN
  cat "$pf360_file"
  echo PF360_D3D_MATRIX_END
'''
new=once(new,'  rm -rf "$capture"\n',matrix+'  rm -rf "$capture"\n')
for text in (new_init,new):subprocess.run(["sh","-n"],input=text,text=True,check=True)
replace={"init":new_init.encode(),"init-guest":new.encode()}
h=next(h for n,h,b in entries if n=="pf355-fuse").copy();h[0]=max(h[0] for n,h,b in entries)+1
h[1]=(h[1]&0o170000)|0o555
assert h[1]&0o170000==0o100000
changed=[(n,h0,replace.get(n,b)) for n,h0,b in entries[:-1]]+[("pf360-graphics.exe",h,pe),entries[-1]]
packed=gzip.compress(pack(changed),compresslevel=6,mtime=0)
actual=parse(gzip.decompress(packed))
skip={"init","init-guest","pf360-graphics.exe"}
assert [(n,h0,b) for n,h0,b in actual if n not in skip]==[(n,h0,b) for n,h0,b in entries if n not in skip]
assert {n:b for n,h0,b in actual if n in skip}==dict(replace,**{"pf360-graphics.exe":pe})
out.mkdir(parents=True,exist_ok=False)
new_raw=boot+packed;(out/"trusted-graphics.bin").write_bytes(new_raw)
(out/"init").write_text(new_init);(out/"init-guest").write_text(new)
manifest={"scope":"research-only synthetic guest, no game or device certification","old_sha256":sha(raw),"trusted_bytes":len(new_raw),"trusted_sha256":sha(new_raw),"kernel_bootstrap_sha256":sha(boot),"synthetic_exe_sha256":pe_sha,"synthetic_exe_bytes":len(pe),"unchanged_entries":len(entries)-2}
(out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
print("PF360_EXACT_BASE_SYNTHETIC_ONLY_GRAPHICS_GUEST",json.dumps(manifest,sort_keys=True))
