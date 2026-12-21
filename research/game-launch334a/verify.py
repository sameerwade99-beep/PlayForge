"""Verify exact payload delta and rerun all prior serial and graphics gates."""
from pathlib import Path
import hashlib, shutil, subprocess, sys, tempfile
from adapt import adapt

root, review = (Path(x).resolve() for x in sys.argv[1:])
source = Path("research").resolve()
def run(script, evidence):
    subprocess.run([sys.executable, str(script), str(evidence)], check=True)

run(source/"game-launch326b/verify-bundle.py", review)
run(source/"game-launch326b/verify-bundle.py", root)
assert hashlib.sha256((review/"trusted.cpio.gz").read_bytes()).hexdigest() == "beea7b8a661e2ffc9d17ec06202a7a9b0aa814104f91d94e3504fe0640d1b860"
assert (root/"trusted-scripts/init-guest").read_bytes() == adapt((review/"trusted-scripts/init-guest").read_bytes())
for name in ("init", "init-original"):
    assert (root/"trusted-scripts"/name).read_bytes() == (review/"trusted-scripts"/name).read_bytes(), name
for relative in ("trusted-supplement", "package-copyright"):
    before = review/relative
    after = root/relative
    files = lambda d: {p.relative_to(d): hashlib.sha256(p.read_bytes()).hexdigest() for p in d.rglob("*") if p.is_file()}
    assert files(before) == files(after), relative
for name in ("packages.tsv", "plan.tsv", "supplement.sha256", "pf324-probe.sha256",
             "pf326-probe.sha256", "pf326b-xtst.sha256", "pf326b-xtst-package.tsv",
             "pf326b-xtst-metadata.txt", "pf326b-xtst-copyright.txt"):
    assert (root/name).read_bytes() == (review/name).read_bytes(), name
assert (root/"trusted.cpio.gz").read_bytes() != (review/"trusted.cpio.gz").read_bytes()
print("PF334A_ONLY_GODOT_RENDER_WORKER_POLICY_CHANGED", flush=True)
# Historical verifiers remain untouched; isolate a one-literal contract update.
with tempfile.TemporaryDirectory(prefix="pf334a-verifiers-") as td:
    dest = Path(td)/"research"
    shutil.copytree(source, dest, ignore=shutil.ignore_patterns("__pycache__"))
    policy = dest/"game-launch323a/verify.py"
    old = b"llvmpipe,threads=2,resolution=640x360,audio=Dummy"
    content = policy.read_bytes()
    assert content.count(old) == 1
    policy.write_bytes(content.replace(old, b"llvmpipe,threads=4,resolution=640x360,audio=Dummy"))
    subprocess.run([sys.executable, "research/game-launch330a/verify.py", str(root)], cwd=td, check=True)
print("PF334A_WORKER4_FULL_HISTORICAL_VERIFICATION_OK")
