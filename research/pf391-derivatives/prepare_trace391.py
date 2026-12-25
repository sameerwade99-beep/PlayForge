"""PF391 trace-only delta to exact reviewed PF360 synthetic guest.
No Wine/renderer/capability changes; keep selected executable forbidden."""
import gzip,hashlib,pathlib,subprocess,sys,zlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"pf342-guest"))
from build import parse,pack
old,out=map(pathlib.Path,sys.argv[1:])
raw=old.read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(raw)=="f03722724c99e537aa3910850de8cc09289f3e9ce07a343c90010320540f34cb"
dec=zlib.decompressobj(31);dec.decompress(raw);assert dec.eof and dec.unused_data
prefix=raw[:len(raw)-len(dec.unused_data)]
assert sha(prefix)=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
entries=parse(gzip.decompress(dec.unused_data))
assert sum(n=="init-guest" for n,h,b in entries)==1
guest=next(b for n,h,b in entries if n=="init-guest").decode()
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
new=once(guest,'-v graphics="$capture/graphics" -v game_diag=','-v graphics="$capture/graphics" -v pf391_caps="$capture/pf391-caps" -v game_diag=')
anchor='        if(index(line,"wined3d_adapter_init_gl_caps GL_RENDERER:") && render_count++<4) printf "%s",line > renderer\n'
insert='''        if (index(line,"shader_glsl_get_caps Shader model") ||
            index(line,"wined3d_select_feature_level") ||
            index(line,"wined3d_state_create Selected feature level") ||
            index(line,"Failed to create command stream") ||
            index(line,"Failed to create wined3d command stream thread") ||
            index(line,"Disabling ARB_") || index(line,"create an OpenGL")) {
          if (pf391_count++ < 128) print substr($0,1,512) > pf391_caps
        }
'''
new=once(new,anchor,anchor+insert)
olddebug='WINEDEBUG=+timestamp,+loaddll,+d3d,+wgl,+x11drv,+win"$pf354_dialog_debug"'
assert new.count(olddebug)==2
new=new.replace(olddebug,'WINEDEBUG=+timestamp,+d3d,+d3d11,+dxgi,+wgl,+winediag')
new=once(new,'  pf360_file=$(find /home/pfprobe -type f -name pf360-matrix.txt)\n','''  echo PF391_WINE_CAP_TRACE_BEGIN
  if test -f "$capture/pf391-caps"; then
    (LC_ALL=C tr -cd '\\11\\12\\40-\\176' < "$capture/pf391-caps") | sed 's/^/PF391_WINE_CAP: /'
  fi
  echo PF391_WINE_CAP_TRACE_END
  pf360_file=$(find /home/pfprobe -type f -name pf360-matrix.txt)
''')
subprocess.run(["sh","-n"],input=new,text=True,check=True)
changed=[(n,h,new.encode() if n=="init-guest" else b) for n,h,b in entries]
packed=gzip.compress(pack(changed),compresslevel=6,mtime=0)
actual=parse(gzip.decompress(packed))
assert [(n,h,b) for n,h,b in actual if n!="init-guest"]==[(n,h,b) for n,h,b in entries if n!="init-guest"]
assert next(b for n,h,b in actual if n=="init-guest")==new.encode()
data=prefix+packed
out.mkdir(parents=True,exist_ok=False)
(out/"trusted-graphics-trace391.bin").write_bytes(data)
(out/"init-guest").write_text(new)
print("PF391_TRACE_ONLY_GUEST",len(data),sha(data),"original",sha(raw))
