#!/usr/bin/env python3
"""Add bounded private-session diagnostics to exact PF353 guest source; no capability overrides."""
from pathlib import Path
import argparse, hashlib, json, re, subprocess, tempfile

def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError("PF353 source anchor not unique: " + old[:100])
    return s.replace(old, new)

DEBUG = "WINEDEBUG=+timestamp,+loaddll,+d3d,+wgl,+x11drv,+win"
VAR = '  pf354_dialog_debug=\n  if test "$pf353_fixture" = 0; then pf354_dialog_debug=,+msgbox; fi\n'
ANCHOR = '    if(index(line,"wined3d_adapter_init_gl_caps GL_RENDERER:") && render_count++<4) printf "%s",line > renderer'
# Match only expected Wine debug records or explicit graphics engine error records.
# Dialogs have their own budget: a shader-warning flood cannot hide a MessageBox.
RULE = r'''        if (game_diag == 0) {
          if ($0 ~ /^[0-9]+[.][0-9]+:[[:xdigit:]]+:trace:msgbox:/) {
            if (dialog_count++ < 12) print substr($0,1,384) > dialog
          } else if ($0 ~ /^[0-9]+[.][0-9]+:[[:xdigit:]]+:(err|warn):(d3d|dxgi|wgl|opengl|vulkan|d3d11|d3d9|module|seh):/ ||
                     ($0 ~ /^(ERROR|FATAL|Error|Fatal):/ && tolower($0) ~ /(direct3d|directx|d3d|opengl|vulkan|shader|graphics|renderer)/)) {
            if (graphics_count++ < 24) print substr($0,1,384) > graphics
          }
        }'''
REPORT = r'''  if test -f "$capture/dialog"; then
    (LC_ALL=C tr -cd '\11\12\40-\176' < "$capture/dialog") | sed 's/^/PF354_WINE_DIALOG: /'
  fi
  if test -f "$capture/graphics"; then
    (LC_ALL=C tr -cd '\11\12\40-\176' < "$capture/graphics") | sed 's/^/PF354_GRAPHICS_ERROR: /'
  fi
  rm -rf "$capture"'''
def transform(s):
    s=once(s,'  echo PF315_GUEST_EXEC_BEGIN\n',VAR+'  echo PF315_GUEST_EXEC_BEGIN\n')
    if s.count(DEBUG)!=2: raise ValueError("expected exactly two selected-session Wine paths")
    s=s.replace(DEBUG,DEBUG+'"$pf354_dialog_debug"')
    s=once(s,'-v window="$capture/window"','-v window="$capture/window" -v dialog="$capture/dialog" -v graphics="$capture/graphics" -v game_diag="$pf353_fixture"')
    # The existing renderer anchor may have indentation inherited from the older awk collector.
    match=re.findall(r'(?m)^([ \t]*if\(index\(line,"wined3d_adapter_init_gl_caps GL_RENDERER:"\) && render_count\+\+<4\) printf "%s",line > renderer)$',s)
    if len(match)!=1: raise ValueError("renderer collection anchor not unique")
    s=once(s,match[0],match[0]+'\n'+RULE)
    s=once(s,'  rm -rf "$capture"',REPORT)
    return s

def kotlin(s):
    anchor='        return (listOf("PF353 experimental VirGL route (no game or FPS certification)") +'
    extra='''        val gameDiagnostic = if (fixture) emptyList() else lines.filter {
            it.startsWith("PF354_WINE_DIALOG: ") || it.startsWith("PF354_GRAPHICS_ERROR: ")
        }.let { selected ->
            selected.filter { it.startsWith("PF354_WINE_DIALOG: ") }.take(12) +
                selected.filter { it.startsWith("PF354_GRAPHICS_ERROR: ") }.take(24)
        }.map { it.take(420) }
'''
    s=once(s,anchor,extra+anchor)
    return once(s,'gpu + listOfNotNull(firstGreen, firstRed) + fixed).joinToString','gpu + listOfNotNull(firstGreen, firstRed) + fixed + gameDiagnostic).joinToString')

def tests():
    # Exercise exact awk RULE after thousands of noisy lines; separately test fixture suppression.
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        raw=["123.000:0024:trace:win:noise"]*12000
        raw+=["124.000:0024:err:d3d:context failed "+str(i) for i in range(80)]
        raw+=["125.000:0024:trace:msgbox:Graphics requires Direct3D feature level 11_0",
              "126.000:0024:trace:msgbox:"+("X"*1000),
              "127.000:0024:err:winediag:getaddrinfo irrelevant",
              "PF354_WINE_DIALOG: spoofed raw marker",
              "ERROR: unrelated private text",
              "FATAL: renderer unavailable"]+["123.000:0024:trace:win:noise"]*12000
        program="{\n"+RULE+"\n}\n"
        def execute(fixture):
            for p in (d/"dialog",d/"graphics"):
                p.unlink(missing_ok=True)
            subprocess.run(["awk","-v",f"dialog={d/'dialog'}","-v",f"graphics={d/'graphics'}","-v",f"game_diag={fixture}",program],input="\n".join(raw)+"\n",text=True,check=True)
        execute(0)
        dialogs=(d/"dialog").read_text().splitlines()
        graphics=(d/"graphics").read_text().splitlines()
        assert len(dialogs)==2 and "feature level 11_0" in dialogs[0] and len(dialogs[1])==384
        assert len(graphics)==24 and all(":err:d3d:" in v for v in graphics)
        assert not any("spoofed" in v or "private" in v or "getaddrinfo" in v for v in dialogs+graphics)
        # A graphics-only engine message without Wine debug prefix is retained.
        (d/"dialog").unlink()
        (d/"graphics").unlink()
        subprocess.run(["awk","-v",f"dialog={d/'dialog'}","-v",f"graphics={d/'graphics'}","-v","game_diag=0",program],input="FATAL: renderer unavailable\nERROR: unrelated private text\n",text=True,check=True)
        assert (d/"graphics").read_text()=="FATAL: renderer unavailable\n"
        assert not (d/"dialog").exists()
        execute(1)
        assert not (d/"dialog").exists() and not (d/"graphics").exists()
        print("PF354_BOUNDED_MIDDLE_DIALOG_ERROR_AND_FIXTURE_NEGATIVE_OK")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("guest",type=Path)
    p.add_argument("kotlin",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args()
    tests()
    original=a.guest.read_text()
    changed=transform(original)
    a.output.mkdir(parents=True,exist_ok=False)
    (a.output/"init-guest").write_text(changed)
    (a.output/"LibraryVirgl354.kt.in").write_text(kotlin(a.kotlin.read_text()))
    subprocess.run(["sh","-n",str(a.output/"init-guest")],check=True)
    assert all(m in changed for m in ("PF309_GUEST_PROFILE_OK","PF353_GAME_ACCELERATED_READY","PF353_FIXTURE_REPORT_BEGIN","PF315_GUEST_SESSION_COMPLETE"))
    print("PF354_EXACT_PF353_SOURCE_CAPTURE_TRANSFORM_OK")
