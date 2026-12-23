"""Prepare a pinned PF345 Android integration script; never build or sign an APK."""
from pathlib import Path
import argparse
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "research/pf345-diagnostics"))
from prepare import integration_candidate, replace_once

# Verified in Actions run 51331422523, artifact 17661992886.
ZIP = "07e37dd7d84a0b3504faeebbb32f1baf4f5617f4afa63217b07537e718280814"
GUEST = "e349ccef290c6f6e595db067cc0da6fb655f33696ad9393f8a5d827fbca7e9d3"
GUI = "456f90c103cff49420d1175162983d469392dbbd947478a5de9f3a29e8967dc8"
REFERENCE = "1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634"
OLD_GUEST = "57ad3e56204ad327228c1290c4387788b0b38c31d3bb1635abbd19c9c7c2e737"
OLD_ZIP = "41a9ad78083687cd5cb7ccd83726f5584628a6b71e4089b52e323486ebc302d2"
SIZE = 17226758

def generate(source):
    source = integration_candidate(source)
    for old, new in [
        (OLD_GUEST, GUEST), (OLD_ZIP, ZIP), ("len(boot)==17226728", f"len(boot)=={SIZE}"),
        ("import hashlib, re, sys, zipfile", "import hashlib, json, re, sys, zipfile"),
        ("PF344_CANCELLED", "PF345_CANCELLED"),
        ('setTitle("PF344 · Wine VirGL FL9.3")', 'setTitle("PF345 · Wine VirGL FL9.3")'),
        ("اختبار الرسم PF344 · Wine VirGL 9.3", "اختبار الرسم PF345 · Wine VirGL 9.3"),
        ("'PF344 · Wine VirGL 9.3 draw test'", "'PF345 · Wine VirGL 9.3 draw test'"),
        ("PF344_FIXED_MANUAL_PROBE_INTEGRATED", "PF345_FIXED_MANUAL_PROBE_INTEGRATED"),
    ]:
        source = replace_once(source, old, new)
    # Keep the method, asset location and all original proof and failure markers.
    # The host status prefix occurs twice (activity and runner).
    old = "ANDROID_344_WINE_FL93"
    if source.count(old) != 2:
        raise ValueError("unexpected Android status prefix")
    source = source.replace(old, "ANDROID_345_WINE_FL93")
    anchor = "        boot=z.read('initramfs.bin')"
    check = f"""        manifest=json.loads(z.read('manifest.json'))
        assert manifest['guest_sha256']==PIN
        assert manifest['guest_bytes']=={SIZE}
        assert manifest['reference_sha256']==REF
        assert manifest['source_archive_sha256']=='{OLD_ZIP}'
        assert manifest['source_guest_sha256']=='{OLD_GUEST}'
        assert manifest['init_gui_sha256']=='{GUI}'
        assert manifest['android_verified'] is False
        assert manifest['build_only'] is True and manifest['diagnostic_only'] is True
        assert hashlib.sha256(z.read('init-gui')).hexdigest()=='{GUI}'
"""
    source = replace_once(source,anchor,check+anchor)
    if REFERENCE not in source:
        raise ValueError("original reference missing")
    compile(source, "integrate.py", "exec")
    return source

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("destination",type=Path)
    args=parser.parse_args()
    source=generate((ROOT/"research/pf344-android/integrate.py").read_text())
    with args.destination.open("x") as output:
        output.write(source)
    print("PF345 pinned Android integration prepared; no APK build started")

if __name__=="__main__":
    main()
