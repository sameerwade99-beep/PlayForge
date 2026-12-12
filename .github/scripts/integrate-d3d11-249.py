#!/usr/bin/env python3
"""Validate reviewed 249 host evidence before changing the generated 248 Android source.

No guest is executed here. The caller must separately verify successful upstream
run identity and supply its exact reviewed bootstrap digest and byte length.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil


OLD_SHA = "3079b879dcddbabaa6a807e24cd76d68bf0f96a49c1ad4cca898788633eb2f7d"
OLD_SIZE = 3529281


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(evidence, expected_sha, expected_size):
    require(re.fullmatch(r"[0-9a-f]{64}", expected_sha), "Expected reviewed SHA256")
    require(0 < expected_size < 12 * 1024 * 1024, "Unexpected bootstrap size")
    bootstrap = evidence / "gui187-bootstrap.cpio.gz"
    require(bootstrap.stat().st_size == expected_size, "Bootstrap size mismatch")
    require(hashlib.sha256(bootstrap.read_bytes()).hexdigest() == expected_sha, "Bootstrap SHA256 mismatch")
    require((evidence / "GUI187_BOOTSTRAP_SHA256").read_text().split() ==
            [expected_sha, bootstrap.name], "Host checksum manifest mismatch")
    with gzip.open(bootstrap, "rb") as stream:
        total = 0
        while block := stream.read(1024 * 1024):
            total += len(block)
            require(total <= 128 * 1024 * 1024, "Unexpected expanded bootstrap size")
    require((evidence / "248-game-result.txt").read_bytes() == b"PF248_EXTERNAL_GAME_OK",
            "248 regression missing")
    raw = (evidence / "249-d3d11-rgba.bin").read_bytes()
    require(len(raw) == 16384, "Incorrect render buffer size")
    pixels = [raw[i:i+4] for i in range(0, len(raw), 4)]
    green, blue = bytes((0,255,0,255)), bytes((0,0,255,255))
    count = pixels.count(green)
    require(pixels[32*64+32] == green and pixels[0] == blue, "Incorrect sample pixels")
    require(1000 <= count <= 1600 and count + pixels.count(blue) == 4096,
            "Unexpected rendered triangle")
    proof = json.loads((evidence / "249-d3d11-proof.json").read_text())
    require(proof["feature_level"] == "11_0" and proof["triangle_pixels"] == count
            and proof["sha256"] == hashlib.sha256(raw).hexdigest()
            and proof["android_gpu_acceleration_verified"] is False,
            "Host proof mismatch")
    marker = f"PF249_D3D11_TRIANGLE_OK green_pixels={count}"
    require((evidence / "249-d3d11-proof.txt").read_bytes() == (marker+"\n").encode(),
            "Windows proof mismatch")
    serial = (evidence / "gui173-guest.log").read_text(errors="replace").splitlines()
    events = ["PF248_EXTERNAL_GAME_DIRECTORY_OK", "PF249_EGL_DEPENDENCIES_OK",
              marker, "PF249_D3D11_GUEST_READBACK_OK", "PLAYFORGE_VM_WINE_FIXED_TESTS_OK"]
    require(all(serial.count(e) == 1 for e in events), "Missing or duplicated guest evidence")
    require([serial.index(e) for e in events] == sorted(serial.index(e) for e in events),
            "Incorrect guest evidence order")
    require(not any("PLAYFORGE_VM_WINE_FAILED" in line for line in serial), "Guest failed")
    return count


def replace_once(source, old, new):
    require(source.count(old) == 1, f"Expected exactly one source anchor: {old}")
    return source.replace(old, new)


def integrate(root, evidence, sha, size):
    count = verify(evidence, sha, size)
    p = root / "android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt"
    ui = root / "lib/features/runtime/presentation/runtime_tools_screen.dart"
    asset = root / "android/app/src/main/assets/diagnostic/wine11-187-external-bootstrap.bin"
    require(asset.stat().st_size == OLD_SIZE and hashlib.sha256(asset.read_bytes()).hexdigest() == OLD_SHA,
            "Expected original pinned 248 bootstrap")
    source = p.read_text()
    source = replace_once(source, str(OLD_SIZE)+"L", str(size)+"L")
    source = replace_once(source, OLD_SHA, sha)
    # The tested CPU identity is limited to the fixed 7-Zip/game-directory path.
    source = replace_once(source, '"-cpu", "max", "-smp", tcg227.cpus, "-m", guestRam242.toString()',
        '"-cpu", (if (external && !game) "max,vendor=GenuineIntel,family=6,model=60,stepping=3" else "max"), "-smp", tcg227.cpus, "-m", guestRam242.toString()')
    anchor = 'inputLines.indexOf("PF248_EXTERNAL_GAME_DIRECTORY_OK") < inputLines.indexOf("PLAYFORGE_VM_WINE_FIXED_TESTS_OK") &&'
    marker = f"PF249_D3D11_TRIANGLE_OK green_pixels={count}"
    source = replace_once(source, anchor,
        'inputLines.count { it == "PF249_EGL_DEPENDENCIES_OK" } == 1 &&\n'
        f'                          inputLines.count {{ it == "{marker}" }} == 1 &&\n'
        '                          inputLines.count { it == "PF249_D3D11_GUEST_READBACK_OK" } == 1 &&\n'
        '                          inputLines.indexOf("PF248_EXTERNAL_GAME_DIRECTORY_OK") < inputLines.indexOf("PF249_EGL_DEPENDENCIES_OK") &&\n'
        f'                          inputLines.indexOf("PF249_EGL_DEPENDENCIES_OK") < inputLines.indexOf("{marker}") &&\n'
        f'                          inputLines.indexOf("{marker}") < inputLines.indexOf("PF249_D3D11_GUEST_READBACK_OK") &&\n'
        '                          inputLines.indexOf("PF249_D3D11_GUEST_READBACK_OK") < inputLines.indexOf("PLAYFORGE_VM_WINE_FIXED_TESTS_OK") &&')
    source = replace_once(source, 'phases.add("PLAYFORGE_ANDROID_248_EXTERNAL_GAME_DIRECTORY_OK")',
        'phases.add("PLAYFORGE_ANDROID_248_EXTERNAL_GAME_DIRECTORY_OK")\n'
        '                              phases.add("PLAYFORGE_ANDROID_249_D3D11_SOFTWARE_OK")\n'
        '                              phases.add("Software guest rendering only; Android GPU acceleration not verified.")')
    source = source.replace("7-Zip + Win64 EXE/DLL offline / اختبار مجلد لعبة",
                            "D3D11 software + 248 regression / اختبار DirectX 11 البرمجي")
    d = replace_once(ui.read_text(), "Test 7-Zip + external game directory 248",
                     "Test D3D11 software rendering 249 + 248 regression")
    d = replace_once(d, "اختبار مجلد لعبة Windows 248 و7-Zip",
                     "اختبار DirectX 11 البرمجي 249")
    p.write_text(source)
    ui.write_text(d)
    shutil.copyfile(evidence / "gui187-bootstrap.cpio.gz", asset)
    print("PLAYFORGE_249_ANDROID_INTEGRATION_PREPARED")
    print("No arbitrary EXE execution or Android GPU acceleration enabled.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--bytes", type=int, required=True)
    parser.add_argument("--android-root", type=Path)
    args = parser.parse_args()
    if args.android_root:
        integrate(args.android_root, args.evidence, args.sha256, args.bytes)
    else:
        print("PLAYFORGE_249_HOST_EVIDENCE_VERIFIED", verify(args.evidence, args.sha256, args.bytes))
