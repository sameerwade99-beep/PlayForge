"""Derive single-display accelerated candidate from exact previously reviewed dual-display guest.
Preserve old Wine/software preflight; stop only its private Xvfb; start reviewed Xorg on :99.
Add controlled native X11 reference before launching any imported Windows app."""
import gzip,hashlib,json,pathlib,subprocess,sys
sys.path.insert(0,"research/pf342-guest")
from build import parse,pack
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
def sha(b):return hashlib.sha256(b).hexdigest()
work=pathlib.Path(sys.argv[1]); reference=pathlib.Path(sys.argv[2]).read_bytes()
assert reference[:6]==b"\x7fELF\x02\x01"
old=(work/"trusted.cpio.gz").read_bytes()
m=json.loads((work/"evidence/overlay-pin.json").read_text())
assert m["candidate"]==sha(old)
prior=parse(gzip.decompress(old)); mapping={n:b for n,h,b in prior if n!="TRAILER!!!"}
assert len(mapping)==len(prior)-1
init=mapping["init"].decode();guest=mapping["init-guest"].decode()
init=once(init,"/bin/busybox cp /init-guest /newroot/init",'''test -s /pf353-x11-reference
/bin/busybox cp /pf353-x11-reference /newroot/pf353-x11-reference
/bin/busybox chmod 0755 /newroot/pf353-x11-reference
/bin/busybox cmp /pf353-x11-reference /newroot/pf353-x11-reference
/bin/busybox cp /init-guest /newroot/init''')
anchor="setpriv --reuid=1000 --regid=1000 --clear-groups env GALLIUM_DRIVER=softpipe LIBGL_ALWAYS_SOFTWARE=1 Xvfb :99 -screen 0 1280x720x24 -nolisten tcp > /tmp/pf-xvfb.log 2>&1 &"
guest=once(guest,anchor,anchor+"\npf353_xvfb_pid=$!")
anchor="echo PF250C_VIRGL_START\nrun_wine /github/home/wine-wow64/bin/wineserver -w"
guest=once(guest,anchor,anchor+'''
# Previous software tests are done; only stop the private Xvfb launched above.
test -n "$pf353_xvfb_pid"
kill "$pf353_xvfb_pid"
wait "$pf353_xvfb_pid" 2>/dev/null || :
tries=0
while test -S /tmp/.X11-unix/X99; do
  tries=$((tries+1)); test "$tries" -lt 15; sleep 1
done
test ! -S /tmp/.X11-unix/X99
echo PF353_SOFTWARE_XVFB_STOPPED_AFTER_ORIGINAL_PREFLIGHT''')
start=guest.index("        for display in :98 :99; do\n")
end=guest.index("        pf336_emit printf 'PF323_GUEST_OBSERVATION=",start)
guest=guest[:start]+guest[end:]
guest=guest.replace("DISPLAY=:98","DISPLAY=:99").replace("display=:98","display=:99").replace("Xorg :98","Xorg :99").replace("/tmp/.X11-unix/X98","/tmp/.X11-unix/X99")
assert ":98" not in guest
guest=once(guest,"echo PF250C_GLX_VIRGL_OK\necho PF353_GAME_ACCELERATED_READY",'''echo PF250C_GLX_VIRGL_OK
timeout -k 3 20 setpriv --reuid=1000 --regid=1000 --clear-groups env -i HOME=/home/pfprobe PATH=/usr/bin:/bin DISPLAY=:99 /pf353-x11-reference
echo PF353_GAME_ACCELERATED_READY''')
guest=guest.replace("WINEDEBUG=+timestamp,+loaddll,+d3d,+wgl","WINEDEBUG=+timestamp,+loaddll,+d3d,+wgl,+x11drv,+win")
guest=once(guest,'-v renderer="$capture/renderer"','-v renderer="$capture/renderer" -v window="$capture/window"')
guest=once(guest,'if(index(line,"wined3d_adapter_init_gl_caps GL_RENDERER:") && render_count++<4) printf "%s",line > renderer','''if(index(line,"wined3d_adapter_init_gl_caps GL_RENDERER:") && render_count++<4) printf "%s",line > renderer
        if((index(line,"create_whole_window") || index(line,"map_window") || index(line,"X11DRV_CreateWindow") || index(line,"create_client_window") || index(line,"SetWindowPos") || index(line,"wglSetPixelFormatWINE")) && window_count++<100) printf "%s",line > window''')
guest=once(guest,'  rm -rf "$capture"','''  if test -f "$capture/window"; then
    (LC_ALL=C tr -cd '\\11\\12\\40-\\176' < "$capture/window") | sed 's/^/PF353_WINE_WINDOW_TRACE: /'
  fi
  rm -rf "$capture"''')
assert "PF315_GUEST_EXEC_BEGIN\n" in guest
assert "PF309_TAMPER_REJECTED_BEFORE_EXTRACT" in init
for s in (init,guest):subprocess.run(["sh","-n"],input=s,text=True,check=True)
changes={"init":init.encode(),"init-guest":guest.encode()}
inode=max(h[0] for n,h,b in prior)+1
header=[h for n,h,b in prior if n=="pf326-live-probe"][0].copy();header[0]=inode
assert header[1]&0o170000==0o100000 and header[1]&0o111
new=[(n,h,changes.get(n,b)) for n,h,b in prior[:-1]]+[("pf353-x11-reference",header,reference),prior[-1]]
payload=gzip.compress(pack(new),compresslevel=6,mtime=0)
after=parse(gzip.decompress(payload));assert len(after)==len(prior)+1
assert {n:b for n,h,b in after if n in mapping and n not in changes}=={n:b for n,b in mapping.items() if n not in changes}
assert [b for n,h,b in after if n=="pf353-x11-reference"]==[reference]
(work/"trusted-dual.cpio.gz").write_bytes(old);(work/"trusted.cpio.gz").write_bytes(payload)
(work/"evidence/single-display-init").write_text(init);(work/"evidence/single-display-init-guest").write_text(guest)
(work/"evidence/single-display-pin.json").write_text(json.dumps({"base":sha(old),"candidate":sha(payload),"reference":sha(reference),"changed_scripts":{n:sha(v) for n,v in changes.items()}},indent=2))
print("PF353_SINGLE_DISPLAY_EXACT_OVERLAY_WITH_NATIVE_X11_CONTROL_OK")
