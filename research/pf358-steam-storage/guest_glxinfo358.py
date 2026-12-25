"""Research-only GLX evidence in exactly the existing trusted PF355 guest. No renderer override."""
import gzip,hashlib,pathlib,subprocess,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf342-guest"))
from build import parse,pack
def sha(x):return hashlib.sha256(x).hexdigest()
src,prefix,out=map(pathlib.Path,sys.argv[1:])
raw=src.read_bytes();boot=prefix.read_bytes()
assert len(raw)==36994324 and sha(raw)=="d7ee2d6d4b60407c6e1b81d52ade6c4070ba4946941ccd024e0456c18509f586"
assert sha(boot)=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26" and raw.startswith(boot)
entries=parse(gzip.decompress(raw[len(boot):]))
assert sum(n=="init-guest" for n,h,b in entries)==1
old=next(b for n,h,b in entries if n=="init-guest").decode()
anchor='setpriv --reuid=1000 --regid=1000 --clear-groups env -i HOME=/home/pfprobe PATH=/usr/bin:/bin DISPLAY=:99 GALLIUM_DRIVER=virgl glxinfo -B > /tmp/pf250c-glx.log 2>&1 || { cat /tmp/pf250c-glx.log; exit 1; }\n'
assert old.count(anchor)==1
probe=r'''
  test -z "${MESA_GL_VERSION_OVERRIDE:-}"
  test -z "${MESA_GLSL_VERSION_OVERRIDE:-}"
  echo PF358_GLXINFO_B_BEGIN
  cat /tmp/pf250c-glx.log
  echo PF358_GLXINFO_B_END
  test ! -e /tmp/pf358-glxinfo.txt
  setpriv --reuid=1000 --regid=1000 --clear-groups env -i HOME=/home/pfprobe PATH=/usr/bin:/bin DISPLAY=:99 GALLIUM_DRIVER=virgl timeout 30 glxinfo > /tmp/pf358-glxinfo.txt
  test "$(stat -c %s /tmp/pf358-glxinfo.txt)" -le 1048576
  echo PF358_GLSL_GLES_BEGIN
  grep -E 'shading language|OpenGL ES' /tmp/pf358-glxinfo.txt
  echo PF358_GLSL_GLES_END
  echo PF358_GL_EXTENSIONS_BEGIN
  LC_ALL=C grep -oE 'GL_(ARB|EXT|NV)_[A-Za-z0-9_]+' /tmp/pf358-glxinfo.txt | LC_ALL=C sort -u
  echo PF358_GL_EXTENSIONS_END
  rm /tmp/pf358-glxinfo.txt
'''
new=old.replace(anchor,anchor+probe)
subprocess.run(["sh","-n"],input=new,text=True,check=True)
new_entries=[(n,h,new.encode() if n=="init-guest" else b) for n,h,b in entries]
suffix=gzip.compress(pack(new_entries),compresslevel=6,mtime=0)
actual=parse(gzip.decompress(suffix))
assert [(n,h,b) for n,h,b in actual if n!="init-guest"]==[(n,h,b) for n,h,b in entries if n!="init-guest"]
out.write_bytes(boot+suffix)
print("PF358_GLXINFO_RESEARCH_SINGLE_SCRIPT_DELTA_ONLY",sha(raw),sha(out.read_bytes()))
