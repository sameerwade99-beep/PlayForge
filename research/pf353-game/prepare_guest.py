"""Build separate accelerated library overlay from the exact PF337B and PF352 artifacts.
Existing software trusted overlay is unchanged; the new archive is explicitly separate."""
from pathlib import Path
import gzip, hashlib, json, re, subprocess, sys
sys.path.insert(0, "research/pf342-guest")
from build import parse, pack

def sha(data): return hashlib.sha256(data).hexdigest()
def once(text, old, new):
    assert text.count(old)==1, (old,text.count(old))
    return text.replace(old,new)

def main(game, wine, out):
    original=(game/"trusted.cpio.gz").read_bytes()
    assert sha(original)=="e293209bff00bb9a70c410f68e967e3521a4a91b1e9415859d70d5c4691c20e5"
    prior=parse(gzip.decompress(original))
    reviewed={n:b for n,h,b in prior if n!="TRAILER!!!"}
    assert len(reviewed)==len(prior)-1
    for n in ("init","init-original","init-guest"):
        assert reviewed[n]==(game/"trusted-scripts"/n).read_bytes()
    for n in ("pf320-supplement.tar.gz","pf320-egl-probe","pf324-x11-probe","pf326-live-probe","pf326-libXtst.so.6"):
        assert reviewed[n]==(game/"trusted-supplement"/n).read_bytes()
    assert sha(reviewed["pf326-live-probe"])=="616e812a80a63ef8be2bde111d94edc4f7dc4efd806cd08ef9bf8b3385fdc72d"
    pf352=(wine/"initramfs.bin").read_bytes()
    assert sha(pf352)=="9ea318e140274511706a9cf97145e57be2f4624a07a8adfae8c9055dd956abb0"
    graphics=parse(gzip.decompress(pf352))
    gui=(wine/"init-gui").read_text()
    assert [b for n,h,b in graphics if n=="pf-overlay/init-gui"]==[gui.encode()]
    start=gui.index("echo PF250C_VIRGL_START")
    end=gui.index("echo PF250C_GLX_VIRGL_OK",start)+len("echo PF250C_GLX_VIRGL_OK")
    native=gui[start:end]
    assert native.count("run_wine /github/home/wine-wow64/bin/wineserver -w")==1
    assert "GALLIUM_DRIVER=virgl glxinfo -B" in native
    init=reviewed["init"].decode()
    init=once(init,'/bin/busybox cp /init-guest /newroot/init', '''test ! -e /newroot/pf250c
/bin/busybox cp -a /pf353-graphics/pf250c /newroot/pf250c
/bin/busybox chmod 0755 /newroot/pf250c/load-module
/bin/busybox cmp /pf353-graphics/pf250c/load-module /newroot/pf250c/load-module
/bin/busybox cp /init-guest /newroot/init''')
    guest=reviewed["init-guest"].decode()
    guest=once(guest, "echo PF309_GUEST_PROFILE_OK\n(", "echo PF309_GUEST_PROFILE_OK\n"+native+"\necho PF353_GAME_ACCELERATED_READY\n(")
    # Keep all prior software preflight/32/64 bit tests intact. The alternate
    # session alone routes its verified selected client and bounded XTEST to Xorg :98.
    before,after=guest.split("  echo PF315_GUEST_EXEC_BEGIN\n",1)
    after=after.replace("DISPLAY=:99","DISPLAY=:98").replace("private Xvfb root","private Xorg root")
    after=once(after,"  if test \"$#\" -gt 0; then\n    # Preserve bounded head", "  if test 1 = 1; then\n    # Preserve bounded head")
    after=once(after,"  if test \"$#\" -gt 0; then\n    # Private, root-owned lock", "  if test 1 = 1; then\n    # Private, root-owned lock")
    after=once(after,"PF323_GUEST_GODOT_CLIENT_POLICY=llvmpipe,threads=4,resolution=640x360,audio=Dummy","PF353_GUEST_CLIENT_POLICY=virgl,display=:98")
    # Preserve Godot-specific CLI only for the already-reviewed detected engine;
    # a generic D3D app receives no Godot arguments.
    old='    set -- /usr/bin/env GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=4 WINEDEBUG=+timestamp,+loaddll /github/home/wine-wow64/bin/wine "$executable" "$@" --resolution 640x360 --audio-driver Dummy --verbose'
    new='''    if test "$#" -gt 0; then
      set -- /usr/bin/env DISPLAY=:98 GALLIUM_DRIVER=virgl LIBGL_ALWAYS_SOFTWARE=0 WINEDEBUG=+timestamp,+loaddll,+d3d,+wgl /github/home/wine-wow64/bin/wine "$executable" "$@" --resolution 640x360 --audio-driver Dummy --verbose
    else
      set -- /usr/bin/env DISPLAY=:98 GALLIUM_DRIVER=virgl LIBGL_ALWAYS_SOFTWARE=0 WINEDEBUG=+timestamp,+loaddll,+d3d,+wgl /github/home/wine-wow64/bin/wine "$executable"
    fi'''
    after=once(after,old,new)
    # Compare both X servers: establish whether the known window ever maps on the wrong display.
    after=once(after,'        pf336_emit printf \'PF323_GUEST_OBSERVATION=', '''        for display in :98 :99; do
          count=$(timeout -k 1 4 env DISPLAY="$display" LC_ALL=C xwininfo -root -tree 2>/dev/null |
            awk '/^[[:space:]]*[0-9]+ child(ren)?:/ {print $1; exit}') || count=
          case "$count" in ''|*[!0-9]*) count=unknown;; esac
          pf336_emit printf 'PF353_X11_COMPARE=%s display=%s children=%s\\n' "$n" "$display" "$count" || exit 74
        done
        pf336_emit printf 'PF323_GUEST_OBSERVATION=''')
    after=once(after,"          sleep 5\n        done\n      done","          sleep 1\n        done\n      done")

    # Retain a separate bounded exact Wine renderer trace in addition to existing
    # bounded application output. A controlled fixture can be independently pinned.
    after=once(after,"LC_ALL=C awk -v app=\"$capture/output\" -v trace=\"$capture/trace\" '","LC_ALL=C awk -v app=\"$capture/output\" -v trace=\"$capture/trace\" -v renderer=\"$capture/renderer\" '")
    after=once(after,'{ line=substr($0,1,1023) "\\n"','{ line=substr($0,1,1023) "\\n"\n        if(index(line,"wined3d_adapter_init_gl_caps GL_RENDERER:") && render_count++<4) printf "%s",line > renderer')
    after=once(after,'  rm -rf "$capture"','  if test -f "$capture/renderer"; then\n    (LC_ALL=C tr -cd \'\\11\\12\\40-\\176\' < "$capture/renderer") | sed \'s/^/PF353_WINE_TRACE: /\'\n  fi\n  rm -rf "$capture"')
    guest=before+"  echo PF315_GUEST_EXEC_BEGIN\n"+after
    assert "\n  echo PF315_GUEST_EXEC_BEGIN\n" in guest
    for val in (init,guest): subprocess.run(["sh","-n"],input=val,text=True,check=True)
    assert "PF309_TAMPER_REJECTED_BEFORE_EXTRACT" in init
    assert "PF309_DATA_DISK_READ_ONLY_OK" in init
    assert "PF326_GUEST_LIVE_STOPPED" in guest and "pf336.serial.lock" in guest
    assert "PF353_GAME_ACCELERATED_READY" in guest and "GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=4" not in guest
    replacement={"init":init.encode(),"init-guest":guest.encode()}
    inode=max(h[0] for n,h,b in prior)
    extras=[]
    for n,h,b in graphics:
        if n=="pf-overlay/pf250c" or n.startswith("pf-overlay/pf250c/"):
            inode+=1
            fields=h.copy(); fields[0]=inode
            extras.append((n.replace("pf-overlay/","pf353-graphics/",1),fields,b))
    assert len(extras)==26,len(extras)
    assert len({n for n,h,b in extras})==len(extras)
    # Add the new top-level directory; all copied payload bytes are identical.
    inode+=1
    parent=extras[0][1].copy();parent[0]=inode
    assert parent[1]&0o170000==0o040000
    new=[(n,h,replacement.get(n,b)) for n,h,b in prior[:-1]]+[("pf353-graphics",parent,b"")]+extras+[prior[-1]]
    data=gzip.compress(pack(new),compresslevel=6,mtime=0)
    check=parse(gzip.decompress(data))
    assert {n:b for n,h,b in check if n in reviewed and n not in replacement}=={n:b for n,b in reviewed.items() if n not in replacement}
    assert {n:b for n,h,b in check if n.startswith("pf353-graphics/")}=={n:b for n,h,b in extras}
    assert len(check)==len(prior)+1+len(extras)
    out.mkdir(parents=True,exist_ok=True)
    (out/"trusted.cpio.gz").write_bytes(data)
    e=out/"evidence";e.mkdir(exist_ok=True)
    (e/"accelerated-init").write_text(init)
    (e/"accelerated-init-guest").write_text(guest)
    (e/"overlay-pin.json").write_text(json.dumps({"prior":sha(original),"pf352":sha(pf352),"candidate":sha(data),"added":{n:sha(b) for n,h,b in extras},"script_changes":{n:sha(b) for n,b in replacement.items()}},indent=2))
    print("PF353_GUEST_OVERLAY_ISOLATED_EXACT_GRAPHICS_SOURCE_OK")

if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
