"""Prove exact 334A delta, then execute every historical behavioral verifier."""
from pathlib import Path
import hashlib, shutil, subprocess, sys, tempfile
from adapt import guest, live

root, review=(Path(x).resolve() for x in sys.argv[1:])
source=Path("research").resolve()
def run(script,evidence):
    subprocess.run([sys.executable,str(script),str(evidence)],check=True)
def digest(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
run(source/"game-launch326b/verify-bundle.py",review)
run(source/"game-launch326b/verify-bundle.py",root)
assert (root/"trusted-scripts/init-guest").read_text()==guest((review/"trusted-scripts/init-guest").read_text())
assert (root/"live336.c").read_text()==live((source/"game-launch330a/live.c").read_text())
for n in ("init","init-original"):
    assert digest(root/"trusted-scripts"/n)==digest(review/"trusted-scripts"/n)
for n in ("pf320-supplement.tar.gz","pf320-egl-probe","pf324-x11-probe","pf326-libXtst.so.6"):
    assert digest(root/"trusted-supplement"/n)==digest(review/"trusted-supplement"/n),n
assert digest(root/"trusted-supplement/pf326-live-probe")!=digest(review/"trusted-supplement/pf326-live-probe")
assert digest(root/"trusted.cpio.gz")!=digest(review/"trusted.cpio.gz")
for n in ("packages.tsv","plan.tsv","supplement.sha256","pf324-probe.sha256","pf326b-xtst.sha256","pf326b-xtst-package.tsv","pf326b-xtst-metadata.txt","pf326b-xtst-copyright.txt"):
    assert digest(root/n)==digest(review/n),n
assert {p.relative_to(review/"package-copyright"):digest(p) for p in (review/"package-copyright").rglob("*") if p.is_file()}=={p.relative_to(root/"package-copyright"):digest(p) for p in (root/"package-copyright").rglob("*") if p.is_file()}
print("PF336A_EXACT_334A_DELTA_SERIAL_WRITERS_ONLY",flush=True)
with tempfile.TemporaryDirectory(prefix="pf336a-verifiers-") as td:
    dest=Path(td)/"research"
    shutil.copytree(source,dest,ignore=shutil.ignore_patterns("__pycache__"))
    policy=dest/"game-launch323a/verify.py"
    content=policy.read_bytes()
    old=b"llvmpipe,threads=2,resolution=640x360,audio=Dummy"
    assert content.count(old)==1
    policy.write_bytes(content.replace(old,b"llvmpipe,threads=4,resolution=640x360,audio=Dummy"))
    subprocess.run([sys.executable,"research/game-launch330a/verify.py",str(root)],cwd=td,check=True)
print("PF336A_FULL_HISTORICAL_VERIFICATION_OK",flush=True)
