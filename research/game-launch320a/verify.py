from pathlib import Path
import re,sys
text=Path(sys.argv[1]).read_text(errors="replace").replace("\r","")
lines=text.splitlines()
prefix="PF318_APP_LOG: "
app=[s[len(prefix):] for s in lines if s.startswith(prefix)]
for marker in ("PF320_GUEST_SUPPLEMENT_STAGED","PF320_GUEST_LIBRARY_CACHE_REBUILT","PF320_GUEST_EGL_INITIALIZE_OK","PF319_GUEST_SONAME=libEGL.so.1 present"):
    assert lines.count(marker)==1,marker
assert any(re.fullmatch(r"PF320_GUEST_EGL_VERSION=\d+\.\d+ vendor=.+",s) for s in lines)
for marker in ("PF319_GL33_PIXEL_OK","PF320_VK_SURFACE_EXTENSIONS=1,1","PF320_VK_CREATE_INSTANCE=0","PF320_VK_CREATE_WIN32_SURFACE=0","PF320_VK_CREATE_DEVICE=0","PF320_VK_SOFTWARE_ENUM_SURFACE_DEVICE_OK","PF320_VK_PROBE_EXIT=0"):
    assert app.count(marker)==1,marker
for key in ("PF320_VK_ENUM_COUNT","PF320_VK_ENUM_DEVICES"):
    matches=[s for s in app if re.fullmatch(key+r"=0,[1-9][0-9]*",s)]
    assert len(matches)==1,key
assert any(s.startswith("PF320_VK_DEVICE=4:") for s in app), "software CPU Vulkan device missing"
assert not any("LLVM ERROR:" in s or "Assertion failed:" in s for s in app), "runtime abort"
print("PF320A_HOST_EGL_VULKAN_SOFTWARE_OK")
