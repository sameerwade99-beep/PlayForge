from pathlib import Path
import re, sys
log = Path(sys.argv[1]).read_text(errors="replace").replace("\r", "").splitlines()
assert log.count("PF319_GUEST_GRAPHICS_PREFLIGHT_BEGIN") == 1
assert log.count("PF319_GUEST_SOFTPIPE_REQUESTED") == 1
for soname in ("libEGL.so.1", "libGL.so.1", "libGLX.so.0"):
    lines = [s for s in log if s.startswith("PF319_GUEST_SONAME=" + soname + " ")]
    assert len(lines) == 1 and lines[0].rsplit(" ", 1)[1] in ("present", "missing-from-cache"), soname
    print(lines[0])
prefix = "PF318_APP_LOG: "
app = [s[len(prefix):] for s in log if s.startswith(prefix)]
assert not any("LLVM ERROR:" in s for s in app), "LLVM abort remains"
assert app.count("PF319_GL33_PIXEL_OK") == 1, "No independently verified GL3.3 pixel"
assert app.count("PF319_GRAPHICS_PROBE_EXIT=0") == 1
renderer = [s for s in app if s.startswith("PF319_CORE_RENDERER=")]
assert len(renderer) == 1 and "softpipe" in renderer[0]
versions = [s for s in app if s.startswith("PF319_CORE_GL_VERSION=")]
assert len(versions) == 1
m = re.match(r"PF319_CORE_GL_VERSION=(\d+)\.(\d+)", versions[0])
assert m and tuple(map(int, m.groups())) >= (3, 3)
print(renderer[0])
print(versions[0])
print("PF319A_HOST_SOFTPIPE_GL33_PIXEL_OK")
