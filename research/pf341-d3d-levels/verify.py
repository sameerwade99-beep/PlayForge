"""Fixed offline host fixture. No Android, VirGL, game or GPU certification."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import signal
import shutil
import subprocess
import struct
import tempfile
import time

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
    if "Failed to create wined3d command stream thread" in output:
        if len(matches) == 1:
            report.update(returned=matches[0][1], hresult=matches[0][2])
        return dict(report, result="INFRASTRUCTURE_THREAD_FAILURE")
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

def clear_evidence(output, pixels):
    """A solid clear is not a shader draw and cannot satisfy the draw gate."""
    if not pixels and "PF341_CLEAR_READBACK" not in output:
        state = "NOT_REACHED"
    elif output.splitlines().count("PF341_CLEAR_READBACK bytes=16384") != 1:
        state = "INCOMPLETE"
    elif pixels != BLUE * 4096:
        state = "MISMATCH"
    else:
        state = "CLEAR_MATCH"
    return {"result": state, "bytes": len(pixels),
            "sha256": hashlib.sha256(pixels).hexdigest()}


def dxbc_inventory(data):
    """Read container chunk names, not a shader translator or capability override."""
    info = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "valid_structure": False, "chunks": []}
    if len(data) < 32 or data[:4] != b"DXBC":
        return info
    size, count = struct.unpack_from("<II", data, 24)
    if size != len(data) or count > (size - 32) // 4:
        return info
    chunks, ranges = [], []
    for i in range(count):
        offset = struct.unpack_from("<I", data, 32 + 4*i)[0]
        if offset < 32 + 4*count or offset > size - 8:
            return info
        length = struct.unpack_from("<I", data, offset + 4)[0]
        end = offset + 8 + length
        if end > size or any(offset < b and a < end for a, b in ranges):
            return info
        ranges.append((offset, end))
        chunks.append(data[offset:offset+4].decode("ascii", errors="replace"))
    return dict(info, valid_structure=True, chunks=chunks)


def stage_shaders(level, case, source):
    inventories = {}
    if level.startswith("9"):
        for shader in ("vs", "ps"):
            data = (source / f"{shader}_{SUFFIX[level]}.dxbc").read_bytes()
            inventory = dxbc_inventory(data)
            if len(data) >= 65536 or not inventory["valid_structure"] or "Aon9" not in inventory["chunks"]:
                raise RuntimeError(f"Invalid or missing FL9 shader data for {level} {shader}")
            (case / f"fxc-{shader}.dxbc").write_bytes(data)
            inventories[shader] = inventory
    return inventories


def verify_profile(profile, reports):
    if [r["requested"] for r in reports] != list(LEVELS):
        raise RuntimeError("Feature-level matrix incomplete")
    for r in reports:
        level = r["requested"]
        if profile == "software-gl30-restricted" and not level.startswith("9"):
            if r["result"] == "DEVICE_REJECTED" and r.get("hresult") == "80004005":
                continue
        if r["result"] != "DRAW_MATCH":
            raise RuntimeError(f"{profile} {level}: {r['result']}")


def pid_snapshot():
    values = {}
    for name in ("pids.current", "pids.max", "pids.events"):
        path = Path("/sys/fs/cgroup") / name
        try:
            values[name] = path.read_text().strip()
        except OSError:
            values[name] = None
    return values


def capped():
    resource.setrlimit(resource.RLIMIT_FSIZE, (8*1024*1024, 8*1024*1024))

def run(args, env, cwd, logfile, timeout=90, limit=True):
    print(f"PF341_COMMAND_START {logfile.name} deadline={timeout}s", flush=True)
    with logfile.open("wb") as log:
        p = subprocess.Popen(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                             stdout=log, stderr=subprocess.STDOUT,
                             start_new_session=True, preexec_fn=capped if limit else None)
        try:
            code = p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait(timeout=5)
            code = 124
    print(f"PF341_COMMAND_END {logfile.name} exit={code}", flush=True)
    return code

def wait_for_x(server, env, work, folder, deadline_seconds=15):
    deadline = time.monotonic() + deadline_seconds
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise RuntimeError(f"Xvfb exited before readiness: {server.returncode}")
        if run(["xdpyinfo", "-display", env["DISPLAY"]], env, work,
               folder / "xdpyinfo.log", timeout=3) == 0:
            return
        time.sleep(0.25)
    raise RuntimeError("Xvfb did not become ready within deadline")


def save_report(out, profile, stage, reports, error=None):
    report = {
        "scope": "offline Linux x86_64 Mesa software only; restricted profile is synthetic, not Android",
        "android_gpu_verified": False, "profile": profile, "stage": stage, "cases": reports,
    }
    if error is not None:
        report["error"] = error
    temp = out / "report.tmp"
    temp.write_text(json.dumps(report, indent=2) + "\n")
    temp.replace(out / "report.json")
    print("PF341_STAGE", profile, stage, flush=True)


def main(profile):
    out = Path("/results")
    out.mkdir(exist_ok=True)
    reports = []
    stage = "START"
    save_report(out, profile, stage, reports)
    if os.environ.get("PF341_ISOLATED") != "1":
        raise RuntimeError("Run only in the isolated test container")
    routes = Path("/proc/net/route").read_text().splitlines()[1:]
    if any(len(line.split()) > 1 and line.split()[1] == "00000000" for line in routes):
        raise RuntimeError("Default network route present in test container")
    with tempfile.TemporaryDirectory(prefix="pf341-") as directory:
        work = Path(directory)
        home, tmp, prefix = (work / n for n in ("home", "tmp", "prefix"))
        for d in (home, tmp, prefix):
            d.mkdir(mode=0o700)
        env = {
            "PATH": "/usr/bin:/bin", "HOME": str(home), "TMPDIR": str(tmp),
            "WINEPREFIX": str(prefix), "WINEARCH": "win64", "WINEDEBUG": "-all",
            "WINEDLLOVERRIDES": "mscoree,mshtml=", "DISPLAY": ":341", "LC_ALL": "C",
            "LIBGL_ALWAYS_SOFTWARE": "1", "GALLIUM_DRIVER": "llvmpipe",
            "LP_NUM_THREADS": "2", "MESA_SHADER_CACHE_DISABLE": "true",
        }
        server = None
        try:
            stage = "COMPILE"
            save_report(out, profile, stage, reports)
            exe = work / "probe.exe"
            code = run(["x86_64-w64-mingw32-gcc", "-O2", "-Wall", "-Wextra", "-Werror",
                        "/tests/probe.c", "-o", str(exe), "-ld3d11", "-ld3dcompiler", "-ldxgi", "-ldxguid", "-luuid"],
                       env, work, out / "compile.log", timeout=60)
            if code != 0:
                raise RuntimeError(f"Win64 fixture compile failed: {code}")
            # Preserve the exact tested PE for later review; never use it automatically on Android.
            shutil.copyfile(exe, out / "probe.exe")
            (out / "probe.sha256").write_text(hashlib.sha256(exe.read_bytes()).hexdigest() + "\n")
            stage = "XVFB_START"
            save_report(out, profile, stage, reports)
            socket_directory = Path("/tmp/.X11-unix")
            socket_directory.mkdir(mode=0o1777, exist_ok=True)
            socket_directory.chmod(0o1777)
            with (out / "xvfb.log").open("wb") as log:
                # Same direct startup approach as verified PF339, without xvfb-run/xauth.
                server = subprocess.Popen(["Xvfb", env["DISPLAY"], "-screen", "0", "640x480x24",
                                           "-nolisten", "tcp", "-ac"],
                                          stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                          cwd=work, env=env, start_new_session=True)
                wait_for_x(server, env, work, out)
            stage = "WINEBOOT"
            save_report(out, profile, stage, reports)
            boot = run(["wineboot", "-u"], env, work, out / "wineboot.log", 100, limit=False)
            if boot != 0:
                raise RuntimeError(f"Wine prefix initialization failed: {boot}")
            if run(["wineserver", "-w"], env, work, out / "wineboot-wait.log", 30) != 0:
                raise RuntimeError("Wine prefix stabilization timed out")
            stage = "GL_INVENTORY"
            save_report(out, profile, stage, reports)
            overrides = PROFILES[profile]
            env.update(overrides)
            gl_exit = run(["glxinfo", "-B"], env, work, out / "glxinfo.log", 15)
            caps = (out / "glxinfo.log").read_text(errors="replace")
            if gl_exit != 0 or "llvmpipe" not in caps.lower():
                raise RuntimeError("Expected explicit Mesa software baseline; no GPU claim permitted")
            if overrides and not re.search(r"^OpenGL version string:\s+3\.0(?:\s|$)", caps, re.M):
                raise RuntimeError("Synthetic GL 3.0 override did not take effect")
            env["WINEDEBUG"] = "-all,+d3d,+d3d11,+d3dcompiler"
            for level in LEVELS:
                stage = "DRAW_" + level
                save_report(out, profile, stage, reports)
                case = work / level
                case.mkdir()
                shutil.copyfile("/tests/triangle.hlsl", case / "triangle.hlsl")
                fxc = stage_shaders(level, case, Path("/shaders"))
                log = out / (level + ".log")
                before = pid_snapshot()
                try:
                    code = run(["wine", str(exe), level], env, case, log, 65)
                    pixels_path = case / "rgba.bin"
                    raw = pixels_path.read_bytes() if pixels_path.exists() else b""
                    output = log.read_text(errors="replace")
                    result = classify(level, code, output, raw)
                    result["fxc_inputs"] = fxc
                    compilers = re.findall(r"^PF341_DRAW_COMPILER (FXC|WINE)$", output, re.M)
                    result["draw_compilers"] = compilers
                    native = re.findall(r"^PF341_WINE_SHADER_CREATE vs=0x([0-9a-f]{8}) ps=0x([0-9a-f]{8})$", output, re.M)
                    result["wine_shader_creation"] = native
                    if result["result"] == "DRAW_MATCH" and (
                            compilers != (["FXC"] if fxc else ["WINE"]) or len(native) != int(bool(fxc))):
                        result["result"] = "INCOMPLETE_COMPILER_EVIDENCE"
                    if code == 124:
                        result["result"] = "TIMEOUT"
                    if raw:
                        (out / (level + ".rgba")).write_bytes(raw)
                    clear_path = case / "clear.bin"
                    clear_raw = clear_path.read_bytes() if clear_path.exists() else b""
                    if clear_raw:
                        (out / (level + ".clear.rgba")).write_bytes(clear_raw)
                    result["clear"] = clear_evidence(output, clear_raw)
                    if result["result"] == "DRAW_MATCH" and result["clear"]["result"] != "CLEAR_MATCH":
                        result["result"] = "INCOMPLETE_CLEAR_EVIDENCE"
                    result["shader_bytecode"] = {}
                    for shader in ("vs", "ps"):
                        name = shader + ".dxbc"
                        path = case / name
                        if path.exists():
                            data = path.read_bytes()
                            (out / (level + "." + name)).write_bytes(data)
                            result["shader_bytecode"][shader] = dxbc_inventory(data)
                    result["pids_before"] = before
                    result["pids_after_draw"] = pid_snapshot()
                    reports.append(dict(profile=profile, **result))
                    save_report(out, profile, stage + "_DONE", reports)
                    print(profile, level, result["result"], flush=True)
                finally:
                    cleanup = run(["wineserver", "-k"], dict(env, WINEDEBUG="-all"), work,
                                  out / (level + "-cleanup.log"), 10)
                    if cleanup != 0:
                        raise RuntimeError(f"Wine cleanup failed for {level}: {cleanup}")
                    if run(["wineserver", "-w"], dict(env, WINEDEBUG="-all"), work,
                           out / (level + "-cleanup-wait.log"), 15) != 0:
                        raise RuntimeError(f"Wine cleanup stabilization failed for {level}")
                    if reports and reports[-1]["requested"] == level:
                        reports[-1]["pids_after_cleanup"] = pid_snapshot()
                        save_report(out, profile, stage + "_CLEANED", reports)
            verify_profile(profile, reports)
            if profile == "software-default":
                print("PF341_SOFTWARE_CONTROLS_OK; ANDROID_NOT_TESTED", flush=True)
            else:
                print("PF341_RESTRICTED_PROFILE_RECORDED; ANDROID_NOT_TESTED", flush=True)
            stage = "COMPLETE"
            save_report(out, profile, stage, reports)
        except Exception as exc:
            save_report(out, profile, stage + "_FAILED", reports, f"{type(exc).__name__}: {exc}")
            raise
        finally:
            try:
                run(["wineserver", "-k"], dict(env, WINEDEBUG="-all"), work, out / "final-cleanup.log", 10)
            finally:
                if server is not None and server.poll() is None:
                    server.terminate()
                    try:
                        server.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        server.kill()
                        server.wait(timeout=5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", required=True, choices=PROFILES)
    main(parser.parse_args().profile)
