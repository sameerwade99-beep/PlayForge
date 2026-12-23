"""Offline transformation of the verified PF344 guest, not an Android execution."""
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

from prepare import ROOT, draw_candidate
sys.path.insert(0, str(ROOT / "research/pf342-guest"))
from build import parse, pack

ZIP_SHA = "41a9ad78083687cd5cb7ccd83726f5584628a6b71e4089b52e323486ebc302d2"
GUEST_SHA = "57ad3e56204ad327228c1290c4387788b0b38c31d3bb1635abbd19c9c7c2e737"
REF_SHA = "1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634"
GUI = "pf-overlay/init-gui"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def rewrite(raw, gui):
    entries = parse(gzip.decompress(raw))
    require([data for name, _, data in entries if name == GUI] == [gui], "unexpected init-gui")
    require(sum(name == "TRAILER!!!" for name, _, _ in entries) == 2, "unexpected archive layout")
    candidate = draw_candidate(gui.decode("utf-8")).encode("utf-8")
    subprocess.run(["/bin/sh", "-n"], input=candidate, check=True)
    changed = [(name, fields, candidate if name == GUI else data)
               for name, fields, data in entries]
    result = gzip.compress(pack(changed), compresslevel=6, mtime=0)
    actual = parse(gzip.decompress(result))
    require(len(entries) == len(actual), "archive entry count changed")
    require([(n,h,b) for n,h,b in entries if n != GUI] ==
            [(n,h,b) for n,h,b in actual if n != GUI], "protected archive entry changed")
    require([(n,b) for n,_,b in actual if n == GUI] == [(GUI,candidate)], "candidate not embedded")
    return result, candidate

def generate(archive, output):
    require(__debug__, "assertions required for original archive parser")
    require(sha(archive.read_bytes()) == ZIP_SHA, "PF344 zip pin mismatch")
    with zipfile.ZipFile(archive) as src:
        raw, gui, ref = [src.read(name) for name in ("initramfs.bin","init-gui","reference.rgba")]
        old_manifest = json.loads(src.read("manifest.json"))
    require(sha(raw) == GUEST_SHA and len(raw) == 17226728, "PF344 guest pin mismatch")
    require(sha(ref) == REF_SHA and len(ref) == 16384, "reference pin mismatch")
    require(old_manifest["guest_sha256"] == GUEST_SHA and old_manifest["reference_sha256"] == REF_SHA,
            "original manifest mismatch")
    result, modified = rewrite(raw, gui)
    manifest = {
        **old_manifest,
        "source_archive_sha256": ZIP_SHA,
        "source_guest_sha256": GUEST_SHA,
        "guest_sha256": sha(result),
        "guest_bytes": len(result),
        "init_gui_sha256": sha(modified),
        "android_verified": False,
        "build_only": True,
        "diagnostic_only": True,
    }
    output.mkdir(parents=True, exist_ok=False)
    for name, data in (("initramfs.bin",result), ("init-gui",modified), ("reference.rgba",ref)):
        (output/name).write_bytes(data)
    (output/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps(manifest,indent=2))

if __name__ == "__main__":
    generate(Path(sys.argv[1]),Path(sys.argv[2]))
