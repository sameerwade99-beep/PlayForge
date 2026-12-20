from pathlib import Path
import sys
lines = Path(sys.argv[1]).read_text(errors="replace").replace("\r", "").splitlines()
app = [line.removeprefix("PF318_APP_LOG: ") for line in lines if line.startswith("PF318_APP_LOG: ")]
expected = [
    "PF321_CPU vendor=GenuineIntel family=6 model=26 sse2=1 lm=1",
    "PF321_VK_SHADER_MODULE_OK",
    "PF321_VK_COMPUTE_PIPELINE_OK",
    "PF321_VK_COMPUTE_READBACK_OK=64/64",
]
assert all(app.count(x)==1 for x in expected), "Missing or duplicated real shader/CPU evidence"
assert [app.index(x) for x in expected] == sorted(app.index(x) for x in expected)
assert not any(x in line for line in app for x in ("LLVM ERROR", "Segmentation fault", "Assertion failed", "PF321_VK_FAILURE", "PF321_VK_READBACK_MISMATCH", "PF321_MISSING")), "Runtime abort/mismatch"
print("PF321A_HOST_NEHALEM_VULKAN_SHADER_VERIFIED")
