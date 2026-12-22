"""Fixed offline host fixture. No Android, VirGL, game or GPU certification."""
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import signal
import shutil
import subprocess
import tempfile

LEVELS = ("b000", "a100", "a000", "9300", "9200", "9100")
SUFFIX = dict(zip(LEVELS, ("5_0", "4_1", "4_0", "4_0_level_9_3", "4_0_level_9_1", "4_0_level_9_1")))
PROFILES = {
    "software-default": {},
    "software-gl30-restricted": {"MESA_GL_VERSION_OVERRIDE": "3.0", "MESA_GLSL_VERSION_OVERRIDE": "130"},
}
GREEN, BLUE = bytes((0, 255, 0, 255)), bytes((0, 0, 255, 255))
EXPECTED = b"".join(
    GREEN if 6.4 <= y + .5 < 57.6 and abs(x + .5 - 32) < (y + .5 - 6.4)/2 else BLUE
    for y in range(64) for x in range(64)
)
assert EXPECTED.count(GREEN) == 1352
assert hashlib.sha256(EXPECTED).hexdigest() == "1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634"
DEVICE = re.compile(r"^PF341_DEVICE requested=([0-9a-f]{4}) returned=([0-9a-f]{4}) HRESULT=0x([0-9a-f]{8})$", re.M)

def classify(level, exit_code, output, pixels):
    matches = DEVICE.findall(output)
    report = {"requested": level, "exit": exit_code, "pixel_bytes": len(pixels),
              "rgba_sha256": hashlib.sha256(pixels).hexdigest()}
    if len(matches) != 1 or matches[0][0] != level:
        return dict(report, result="INCOMPLETE_DEVICE_EVIDENCE")
    _, returned, hr = matches[0]
    report.update(returned=returned, hresult=hr)
    if int(hr, 16) & 0x80000000:
        result = "DEVICE_REJECTED" if exit_code == 1 and not pixels else "INCONSISTENT_DEVICE_EVIDENCE"
    elif returned != level or hr != "00000000":
        result = "INCONSISTENT_DEVICE_EVIDENCE"
    elif exit_code != 0:
        result = "DRAW_FAILED"
    elif output.splitlines().count("PF341_READBACK bytes=16384") != 1:
        result = "INCOMPLETE_DRAW_EVIDENCE"
    elif pixels != EXPECTED:
        result = "PIXEL_MISMATCH"
    elif len(re.findall(r"^PF341_ADAPTER ", output, re.M)) != 1 or output.splitlines().count(f"PF341_SHADER_MODELS vs_{SUFFIX[level]} ps_{SUFFIX[level]}") != 1:
        result = "INCOMPLETE_DRAW_EVIDENCE"
    else:
        result = "DRAW_MATCH"
    return dict(report, result=result)

def capped():
    resource.setrlimit(resource.RLIMIT_FSIZE, (8*1024*1024, 8*1024*1024))

def run(args, env, cwd, logfile, timeout=90, limit=True):
    with logfile.open("wb") as log:
        p = subprocess.Popen(args, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT,
                             start_new_session=True, preexec_fn=capped if limit else None)
        try:
            return p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()
            return 124

def main():
    out = Path("/results")
    out.mkdir(exist_ok=True)
    base = dict(os.environ, LIBGL_ALWAYS_SOFTWARE="1", GALLIUM_DRIVER="llvmpipe", WINEDEBUG="-all,+d3d")
    # An inherited override would contaminate the unrestricted baseline.
    for key in ("MESA_GL_VERSION_OVERRIDE", "MESA_GLSL_VERSION_OVERRIDE", "WINEDLLOVERRIDES"):
        base.pop(key, None)
    with tempfile.TemporaryDirectory(prefix="pf341-") as directory:
        work = Path(directory)
        exe = work / "probe.exe"
        compile_log = out / "compile.log"
        code = run(["x86_64-w64-mingw32-gcc", "-O2", "-Wall", "-Wextra", "-Werror",
                    "/tests/probe.c", "-o", str(exe), "-ld3d11", "-ld3dcompiler", "-ldxgi", "-ldxguid", "-luuid"],
                   base, work, compile_log)
        if code != 0:
            raise RuntimeError(f"Win64 fixture compile failed: {code}")
        reports = []
        for profile, overrides in PROFILES.items():
            folder = out / profile
            folder.mkdir()
            prefix = work / profile
            env = dict(base, WINEPREFIX=str(prefix), WINEARCH="win64")
            boot = run(["wineboot", "-u"], dict(env, WINEDEBUG="-all"), work, folder / "wineboot.log", 120, limit=False)
            if boot != 0:
                raise RuntimeError(f"Wine prefix initialization failed: {profile}: {boot}")
            env.update(overrides)
            gl_exit = run(["glxinfo", "-B"], env, work, folder / "glxinfo.log")
            caps = (folder / "glxinfo.log").read_text(errors="replace")
            if gl_exit != 0 or "llvmpipe" not in caps.lower():
                raise RuntimeError("Expected explicit Mesa software baseline; no GPU claim permitted")
            if overrides and not re.search(r"^OpenGL version string:\s+3\.0(?:\s|$)", caps, re.M):
                raise RuntimeError("Synthetic GL 3.0 override did not take effect")
            for level in LEVELS:
                case = work / (profile + "-" + level)
                case.mkdir()
                log = folder / (level + ".log")
                try:
                    code = run(["wine", str(exe), level], env, case, log)
                    pixels_path = case / "rgba.bin"
                    raw = pixels_path.read_bytes() if pixels_path.exists() else b""
                    output = log.read_text(errors="replace")
                    result = classify(level, code, output, raw)
                    if raw:
                        (folder / (level + ".rgba")).write_bytes(raw)
                    reports.append(dict(profile=profile, **result))
                finally:
                    run(["wineserver", "-k"], env, work, folder / (level + "-cleanup.log"), 15)
                (out / "report.json").write_text(json.dumps({
                    "scope": "offline Linux x86_64 Mesa software only; restricted profile is synthetic, not Android",
                    "android_gpu_verified": False, "cases": reports}, indent=2) + "\n")
                print(profile, level, result["result"], flush=True)
            shutil.rmtree(prefix)
        default = {r["requested"]: r["result"] for r in reports if r["profile"] == "software-default"}
        # Require real pixels on both the high and lower shader paths. Never promote a
        # successful device creation or a software control to an Android hardware pass.
        if default.get("b000") != "DRAW_MATCH" or default.get("9300") != "DRAW_MATCH":
            raise RuntimeError("Software fixture control not established")
        print("PF341_SOFTWARE_CONTROLS_OK; ANDROID_NOT_TESTED")

if __name__ == "__main__":
    main()
