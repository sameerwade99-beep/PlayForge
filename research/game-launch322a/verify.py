from pathlib import Path
import sys
root=Path(sys.argv[1])
def read(name):
    return (root/name).read_text(errors="replace").replace("\r","").splitlines()
for label in ("root","nested"):
    l=read(label+".log")
    assert l.count("PF322_GUEST_LAUNCH_PROFILE=generic")==1
    assert not any("PF322_GUEST_LAUNCH_PROFILE=godot" in x for x in l)
l=read("godot.log")
for marker in ("PF309_GAME_FILES_VERIFIED","PF320_GUEST_EGL_INITIALIZE_OK","PF315_GUEST_EXEC_BEGIN","PF322_GUEST_LAUNCH_PROFILE=godot-gl-compatibility","PF315_GUEST_PROCESS_EXIT=0","PF315_GUEST_WINESERVER_DRAINED","PF315_GUEST_SESSION_COMPLETE"):
    assert l.count(marker)==1, marker
assert [l.index(m) for m in ("PF315_GUEST_EXEC_BEGIN","PF322_GUEST_LAUNCH_PROFILE=godot-gl-compatibility","PF315_GUEST_PROCESS_EXIT=0","PF315_GUEST_SESSION_COMPLETE")]==sorted(l.index(m) for m in ("PF315_GUEST_EXEC_BEGIN","PF322_GUEST_LAUNCH_PROFILE=godot-gl-compatibility","PF315_GUEST_PROCESS_EXIT=0","PF315_GUEST_SESSION_COMPLETE"))
assert "reboot: Power down" in "\n".join(l)
assert not any(x in line for line in l for x in ("LLVM ERROR","Segmentation fault","PF322_GODOT_FAILURE","Assertion failed","Kernel panic"))
app=[x.removeprefix("PF318_APP_LOG: ") for x in l if x.startswith("PF318_APP_LOG: ")]
assert any("Godot Engine v4.6.1.stable.official.14d19694e" in x for x in app), "official 4.6.1 engine banner missing"
assert app.count("PF322_GODOT_RENDERER=gl_compatibility/opengl3")==1
assert app.count("PF322_GODOT_4_6_1_GL_SHADER_PIXELS_OK=16/16")==1
assert (root/"godot-readback.txt").read_text().strip()=="PF322_GODOT_4_6_1_GL_SHADER_PIXELS_OK=16/16"
print("PF322A_HOST_GODOT_GL_COMPATIBILITY_SHADER_AND_READBACK_OK")
