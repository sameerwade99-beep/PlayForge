"""Requalify the new PF337A root without changing the historical PF336A proof."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

RAW = "c61c431ac58d4a821e16e5a50e148a1c3c814fad501ddf24ebe5b19bfa6e7e64"
GZ = "c5e08f22b496dc99a0f1f978726eb4f4f4450763cc15609ae123b0b0978ca310"
OLD_RAW = "467c81100a15d1ecbb103d47f9b2b9e945a76108f9b9a653d160ad039098ab6b"
OLD_GZ = "2e080b53d4af88a96215221e9a987735730ae9dbc558cb6df6432252bc36fa85"
BOOT = {
    "root-bootstrap.cpio.gz": "eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26",
    "bzImage": "83c9ad01c3198d234cdf451e416bb10f969c369b04855be1b5bcf9133b0c13cd",
    "firmware/bios-256k.bin": "ae6f6aa973aaccc143f57aa960fb035fd9de4daee4ad0cd713322f8c259e7650",
    "firmware/linuxboot.bin": "1ecfb26c19da9dc00cdec0d0d738db69aeea4f1231c0c0ffc483ff69b3cda6ce",
    "firmware/linuxboot_dma.bin": "9c49e255340c78fc12e54ed043462bca02fb7fca29b7cfab62ff88a5344b6950",
}

def once(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)

def verify_manifest(fixture):
    manifest = json.loads((fixture / "pf337a-manifest.json").read_text())
    expected = {
        "schema": 1,
        "kind": "PF337A reconstructed candidate, not PF170 exact root",
        "build_run": 50873659116,
        "build_commit": "c4758b7dea7d3ceb96b3a193ddf26c1b6664c57d",
        "recipe_repo": "sameerwade99-beep/PlayForge-Runtimes",
        "recipe_commit": "9f177ce353df9f5d1d420b2addf5f94961a2980b",
        "wine_input_artifact": 15897288366,
        "wine_input_zip_sha256": "bbfaebb02514e822e658874e2b7e01d30a01b20ce9d96f79cb6d166c4fc204d6",
        "signed_boot_source_artifact": 17446073307,
        "signed_boot_source_sha256": "ce1f8d908d0af38c3bee5e267ab07fe9f0ee31e6134963ea1d1f50c472a1750e",
        "raw_bytes": 8589934592,
        "raw_sha256": RAW,
        "legacy_raw_sha256": OLD_RAW,
        "prepared_prefix": True,
        "native_x86_host_pe32_pe64_passed": True,
        "immutable_repeat_passed": True,
        "network": False,
        "full_arm64_regression_passed": False,
        "android_execution_verified": False,
        "android_import_pin_changed": False,
    }
    for key, value in expected.items():
        assert manifest[key] == value, key
    entries = manifest["entries"]
    pins = dict(BOOT, **{"wine-root.ext4.gz": GZ})
    assert set(entries) == set(pins)
    for name, digest in pins.items():
        path = fixture / name
        row = entries[name]
        assert row["sha256"] == digest, name
        assert isinstance(row["bytes"], int) and row["bytes"] > 0
        assert path.is_file() and not path.is_symlink() and path.stat().st_size == row["bytes"], name
        with path.open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == digest, name
    assert (fixture / "ROOT_SHA256SUMS").read_text().split() == [RAW, "wine-root.ext4"]
    print("PF337B_NEW_ROOT_MANIFEST_AND_BOOT_PINS_OK", flush=True)
    return entries["wine-root.ext4.gz"]["bytes"]

def derive(size):
    with tempfile.TemporaryDirectory() as td:
        previous = Path(td) / "pf336a.sh"
        subprocess.run([sys.executable, "research/game-launch336a/prepare_proof.py", str(previous)], check=True)
        s = previous.read_text()
    s = once(s, 'work="$RUNNER_TEMP/pf336a"', 'work="$RUNNER_TEMP/pf337b"')
    s = once(s, 'test "$(stat -c %s "$fixture/wine-root.ext4.gz")" = 1453540373',
             'test "$(stat -c %s "$fixture/wine-root.ext4.gz")" = ' + str(size))
    s = once(s, OLD_RAW, RAW)
    s = once(s, OLD_GZ, GZ)
    s = once(s, 'test -s "$work/init-original"', '''test -s "$work/init-original"
cmp "$work/init-original" "$RUNNER_TEMP/pf334a-reviewed/trusted-scripts/init-original"
cp "$fixture/pf337a-manifest.json" "$work/evidence/"
cp "$fixture/ROOT_SHA256SUMS" "$work/evidence/new-root.sha256"
echo PF337B_NEW_RAW_ROOT_AND_ORIGINAL_INIT_MATCH | tee "$work/evidence/root-identity.txt"''')
    s = once(s, 'echo PF336A_MTTCG_WORKER4_GENERIC_NEGATIVE_AND_SERIAL_OK | tee -a "$work/evidence/result.txt"',
        'echo PF337B_NEW_ROOT_ARM64_MTTCG_WORKER4_GENERIC_NEGATIVE_AND_SERIAL_OK | tee -a "$work/evidence/result.txt"')
    assert OLD_RAW not in s and OLD_GZ not in s
    return s

if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        text = derive(1470000000)
        assert "PF337B_NEW_ROOT_ARM64_MTTCG_WORKER4_GENERIC_NEGATIVE_AND_SERIAL_OK" in text
        assert "research/game-launch336a/verify.py" in text
        assert RAW in text and GZ in text
        subprocess.run(["bash", "-n"], input=text, text=True, check=True)
        print("PF337B_PROOF_DERIVATION_SELFTEST_OK")
    else:
        assert len(sys.argv) == 3
        size = verify_manifest(Path(sys.argv[1]))
        Path(sys.argv[2]).write_text(derive(size))
