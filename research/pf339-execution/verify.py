#!/usr/bin/env python3
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import time


EXPECTED_WINE_VERSION = "wine-11.0"
EXPECTED_EXIT = 23
MAX_LOG_BYTES = 64 * 1024
RUNTIME_PACKAGES = {"winehq-stable", "wine-stable", "wine-stable-amd64"}
RUNTIME_ROOTS = ("/usr/bin", "/usr/lib/wine", "/usr/share/wine", "/etc/alternatives", "/opt/wine-stable")
APPROVED_RUNTIME_TARGETS = ("/usr", "/opt/wine-stable")


class VerificationError(RuntimeError):
    pass


def require(condition, message):
    if not condition:
        raise VerificationError(message)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def check_wine_version(output):
    version = output.strip()
    require(version == EXPECTED_WINE_VERSION, f"Expected {EXPECTED_WINE_VERSION}, got {version!r}")
    return version


def safe_relative_path(value):
    path = PurePosixPath(value)
    require(not path.is_absolute() and value and "\\" not in value, "Invalid runtime inventory path")
    require(path.as_posix() == value, "Runtime inventory path is not canonical")
    require(all(part not in ("", ".", "..") for part in path.parts), "Runtime path traversal")
    return path


def inventory_entry(root, path, allowed_targets=None):
    root = Path(root).resolve(strict=True)
    relative = path.relative_to(root).as_posix()
    safe_relative_path(relative)
    metadata = path.lstat()
    if stat.S_ISLNK(metadata.st_mode):
        target = os.readlink(path)
        resolved = (path.parent / target).resolve(strict=True) if not os.path.isabs(target) else Path(target).resolve(strict=True)
        require(resolved.is_relative_to(root), f"Runtime symlink escapes layout: {path}")
        if allowed_targets is not None:
            require(any(resolved.is_relative_to(Path(prefix)) for prefix in allowed_targets),
                    f"Runtime symlink target is outside approved trees: {path}")
        return {"path": relative, "kind": "symlink", "target": target}
    require(stat.S_ISREG(metadata.st_mode), f"Unexpected runtime file type: {path}")
    content = path.read_bytes()
    return {
        "path": relative,
        "kind": "file",
        "mode": stat.S_IMODE(metadata.st_mode),
        "bytes": len(content),
        "sha256": sha256(content),
    }


def verify_inventory(root, entries, allowed_targets=None):
    root = Path(root).resolve(strict=True)
    seen = set()
    for entry in entries:
        relative = safe_relative_path(entry["path"])
        require(str(relative) not in seen, "Duplicate runtime inventory path")
        seen.add(str(relative))
        path = root.joinpath(*relative.parts)
        require(path.exists() or path.is_symlink(), f"Runtime file missing: {relative}")
        actual = inventory_entry(root, path, allowed_targets)
        require(actual == entry, f"Runtime inventory mismatch: {relative}")
    return True


def create_runtime_manifest(destination):
    wine = shutil.which("wine")
    wineserver = shutil.which("wineserver")
    require(wine is not None and wineserver is not None, "Wine executables are not installed")
    version_result = subprocess.run(
        [wine, "--version"], check=True, text=True, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, timeout=15, env={"PATH": "/usr/bin:/bin", "HOME": "/tmp"},
    )
    version = check_wine_version(version_result.stdout)

    package_result = subprocess.run(
        ["dpkg-query", "-W", "-f=${binary:Package}\t${Version}\n"],
        check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15,
    )
    packages = {}
    for line in package_result.stdout.splitlines():
        name, separator, package_version = line.partition("\t")
        normalized_name = name.split(":", 1)[0]
        if separator and (normalized_name in RUNTIME_PACKAGES or normalized_name.startswith("wine-stable-")):
            packages[name] = package_version
    require(RUNTIME_PACKAGES.issubset({name.split(":", 1)[0] for name in packages}),
            "Incomplete signed WineHQ package set")
    require(all(value.startswith("11.0") for value in packages.values()), "Wine package version mismatch")

    root = Path("/").resolve(strict=True)
    paths = set()
    for package in sorted(packages):
        listed = subprocess.run(
            ["dpkg-query", "-L", package], check=True, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15,
        )
        for value in listed.stdout.splitlines():
            path = Path(value)
            if not (path.exists() or path.is_symlink()):
                continue
            if any(value == prefix or value.startswith(prefix.rstrip("/") + "/") for prefix in RUNTIME_ROOTS):
                if path.is_file() or path.is_symlink():
                    paths.add(path)

    real_wine = Path(wine).resolve(strict=True)
    real_server = Path(wineserver).resolve(strict=True)
    for executable in (real_wine, real_server):
        require(executable.is_file() and os.access(executable, os.X_OK), f"Not executable: {executable}")
        require(any(executable.is_relative_to(Path(prefix)) for prefix in APPROVED_RUNTIME_TARGETS),
                f"Wine executable outside approved runtime trees: {executable}")
        paths.add(executable)
    require(real_wine.name == "wine" and real_server.name == "wineserver",
            "Wine loader or wineserver path is unexpected")

    entries = [inventory_entry(root, path, APPROVED_RUNTIME_TARGETS)
               for path in sorted(paths, key=str)]
    require(entries, "Wine runtime inventory is empty")
    verify_inventory(root, entries, APPROVED_RUNTIME_TARGETS)
    manifest = {
        "schema": 1,
        "version": version,
        "packages": dict(sorted(packages.items())),
        "wine_executable": str(real_wine),
        "wineserver_executable": str(real_server),
        "files": entries,
    }
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return manifest


def parse_pe64(data):
    require(len(data) >= 0x9A and data[:2] == b"MZ", "Missing DOS executable header")
    pe_offset = int.from_bytes(data[0x3C:0x40], "little")
    require(0x40 <= pe_offset <= len(data) - 26, "Invalid PE header offset")
    require(data[pe_offset:pe_offset + 4] == b"PE\0\0", "Missing PE signature")
    machine = int.from_bytes(data[pe_offset + 4:pe_offset + 6], "little")
    optional_size = int.from_bytes(data[pe_offset + 20:pe_offset + 22], "little")
    optional_offset = pe_offset + 24
    require(optional_size >= 2 and optional_offset + optional_size <= len(data), "Invalid PE optional header")
    magic = int.from_bytes(data[optional_offset:optional_offset + 2], "little")
    require(machine == 0x8664 and magic == 0x20B, "Expected an AMD64 PE32+ executable")
    return machine, magic


def verify_fixture_digest(data, expected_sha256):
    require(re.fullmatch(r"[0-9a-f]{64}", expected_sha256) is not None, "Invalid fixture digest")
    require(sha256(data) == expected_sha256, "Controlled executable digest mismatch")
    return parse_pe64(data)


def parse_xwd_pixel(data, x, y):
    require(len(data) >= 100, "Truncated XWD header")
    little = int.from_bytes(data[4:8], "little") == 7
    big = int.from_bytes(data[4:8], "big") == 7
    require(little ^ big, "Unsupported XWD byte order or version")
    endian = "little" if little else "big"
    words = [int.from_bytes(data[i:i + 4], endian) for i in range(0, 100, 4)]
    header_size, version, pixmap_format, depth, width, height = words[:6]
    byte_order, bits_per_pixel, bytes_per_line = words[7], words[11], words[12]
    red_mask, green_mask, blue_mask, color_count = words[14], words[15], words[16], words[19]
    require(version == 7 and pixmap_format == 2, "XWD is not a ZPixmap image")
    require(0 < width <= 4096 and 0 < height <= 4096 and depth in (16, 24, 30, 32), "Invalid XWD dimensions")
    require(bits_per_pixel in (16, 24, 32) and bytes_per_line >= width * ((bits_per_pixel + 7) // 8), "Invalid XWD pixel format")
    require(byte_order in (0, 1) and header_size >= 100 and color_count <= 65536, "Invalid XWD header fields")
    require(0 <= x < width and 0 <= y < height, "Pixel coordinate out of range")
    offset = header_size + color_count * 12 + y * bytes_per_line + x * ((bits_per_pixel + 7) // 8)
    size = (bits_per_pixel + 7) // 8
    require(offset + size <= len(data), "Truncated XWD pixel data")
    pixel = int.from_bytes(data[offset:offset + size], "little" if byte_order == 0 else "big")

    def channel(mask):
        require(mask != 0, "XWD channel mask is absent")
        shift = (mask & -mask).bit_length() - 1
        maximum = mask >> shift
        return ((pixel & mask) >> shift) * 255 // maximum

    return channel(red_mask), channel(green_mask), channel(blue_mask)


def verify_session(version, pe_machine, pe_magic, return_code, stdout, stderr, before, after, xtest_available):
    check_wine_version(version)
    require(pe_machine == 0x8664 and pe_magic == 0x20B, "Wrong test executable architecture")
    require(return_code == EXPECTED_EXIT, f"Unexpected Windows process exit: {return_code}")
    require(len(stdout.encode("utf-8")) <= MAX_LOG_BYTES, "stdout limit exceeded")
    require(len(stderr.encode("utf-8")) <= MAX_LOG_BYTES, "stderr limit exceeded")
    expected_stdout = [
        "PF339_SESSION_READY",
        "PF339_XTEST_CLICK_ACK=1",
        "PF339_XTEST_KEY_ACK=space",
        "PF339_FIXTURE_EXIT=23",
    ]
    lines = stdout.replace("\r", "").splitlines()
    require(all(lines.count(marker) == 1 for marker in expected_stdout), "Missing or duplicate guest acknowledgement")
    require([lines.index(marker) for marker in expected_stdout] == sorted(lines.index(marker) for marker in expected_stdout),
            "Guest acknowledgements out of order")
    require(stderr.replace("\r", "").splitlines().count("PF339_FIXTURE_STDERR") == 1, "stderr marker missing")
    require(xtest_available, "XTEST extension unavailable")
    require(before == (255, 0, 0) and after == (0, 255, 0), f"X11 pixel transition mismatch: {before} -> {after}")
    return {
        "status": "PF339_ISOLATED_WINE11_X11_XTEST_OK",
        "wine_version": version.strip(),
        "pe_machine": f"0x{pe_machine:04x}",
        "pe_optional_magic": f"0x{pe_magic:04x}",
        "process_exit": return_code,
        "stdout_bytes": len(stdout.encode("utf-8")),
        "stderr_bytes": len(stderr.encode("utf-8")),
        "xtest_acknowledged": True,
        "pixel_before": list(before),
        "pixel_after": list(after),
    }


def _run(arguments, env=None, timeout=15):
    result = subprocess.run(arguments, check=False, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, env=env, timeout=timeout)
    if result.returncode != 0:
        detail = (result.stdout + result.stderr)[-MAX_LOG_BYTES:]
        raise VerificationError(f"Command failed ({result.returncode}): {arguments[0]}\n{detail}")
    return result


def _wait_for_x(display, server, timeout=15):
    deadline = time.monotonic() + timeout
    env = dict(os.environ, DISPLAY=display)
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise VerificationError("Xvfb exited before readiness")
        probe = subprocess.run(["xdpyinfo", "-display", display], text=True,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
        if probe.returncode == 0:
            extensions = _run(["xdpyinfo", "-display", display, "-queryExtensions"], env=env).stdout
            require(re.search(r"(?m)^\s*XTEST\b", extensions) is not None, "XTEST extension is not available")
            xdotool = shutil.which("xdotool")
            require(xdotool is not None, "xdotool is unavailable")
            linkage = _run(["ldd", xdotool], env=env).stdout
            require("libXtst.so" in linkage, "xdotool is not linked to libXtst")
            return env
        time.sleep(0.1)
    raise VerificationError("Xvfb did not become ready")


def _wait_for_window(process, env, timeout=60):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise VerificationError("Wine exited before the fixture window appeared")
        found = subprocess.run(
            ["xdotool", "search", "--onlyvisible", "--name", "PF339-Controlled-Win64"],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env,
        )
        if found.returncode == 0:
            windows = found.stdout.splitlines()
            require(len(windows) == 1, "Expected exactly one controlled fixture window")
            return windows[0]
        time.sleep(0.1)
    raise VerificationError("Controlled Win64 window did not appear")


def _capture_frame(display, destination):
    _run(["xwd", "-display", display, "-root", "-silent", "-out", str(destination)], timeout=15)
    return Path(destination).read_bytes()


def _wait_for_ack(process, stdout_path, marker, timeout=10):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise VerificationError(f"Wine exited before acknowledgement {marker}")
        if marker in Path(stdout_path).read_text(encoding="utf-8", errors="replace"):
            return
        time.sleep(0.05)
    raise VerificationError(f"Missing acknowledgement: {marker}")


def require_isolated_environment():
    require(os.environ.get("PF339_ISOLATED") == "1", "Run only in the PF339 isolated container")
    routes = Path("/proc/net/route").read_text(encoding="ascii").splitlines()[1:]
    require(not any(len(line.split()) > 1 and line.split()[1] == "00000000" for line in routes),
            "Default network route present in execution container")


def run_experiment(output):
    require_isolated_environment()
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    work = Path("/tmp/pf339-session")
    require(not work.exists(), "PF339 workspace already exists")
    work.mkdir(mode=0o700)
    (work / "home").mkdir()
    (work / "tmp").mkdir()
    (work / "prefix").mkdir()

    report_path = output / "execution-report.json"
    server = None
    process = None
    process_environment = None
    wine_env = {
        "PATH": "/usr/bin:/bin",
        "HOME": str(work / "home"),
        "TMPDIR": str(work / "tmp"),
        "WINEPREFIX": str(work / "prefix"),
        "WINEARCH": "win64",
        "WINEDEBUG": "-all",
        "WINEDLLOVERRIDES": "mscoree,mshtml=",
        "DISPLAY": ":339",
        "LC_ALL": "C",
    }
    try:
        layout = create_runtime_manifest(output / "wine11-runtime-layout.json")
        verify_inventory(Path("/"), layout["files"], APPROVED_RUNTIME_TARGETS)
        compiler = shutil.which("x86_64-w64-mingw32-gcc")
        require(compiler is not None, "Win64 cross-compiler is unavailable")
        source = Path(__file__).with_name("controlled_win64.c")
        executable = work / "controlled-win64.exe"
        _run([compiler, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
              str(source), "-lgdi32", "-luser32", "-o", str(executable)], timeout=60)
        pe_machine, pe_magic = parse_pe64(executable.read_bytes())
        fixture_digest = sha256(executable.read_bytes())
        require(verify_fixture_digest(executable.read_bytes(), fixture_digest) == (pe_machine, pe_magic),
                "Controlled executable validation changed")
        artifact_executable = output / "controlled-win64.exe"
        if artifact_executable.exists() or artifact_executable.is_symlink():
            metadata = artifact_executable.lstat()
            require(stat.S_ISREG(metadata.st_mode) and metadata.st_uid == os.getuid(),
                    "Existing controlled executable artifact is not owned by this session")
            artifact_executable.chmod(0o600)
        shutil.copyfile(executable, artifact_executable)
        artifact_executable.chmod(0o444)
        executable.chmod(0o444)

        socket_directory = Path("/tmp/.X11-unix")
        socket_directory.mkdir(mode=0o1777, exist_ok=True)
        socket_directory.chmod(0o1777)
        server_log = (output / "xvfb.log").open("wb")
        server = subprocess.Popen(
            ["Xvfb", ":339", "-screen", "0", "1280x720x24", "-nolisten", "tcp", "-ac"],
            stdin=subprocess.DEVNULL, stdout=server_log, stderr=subprocess.STDOUT,
        )
        x_env = _wait_for_x(":339", server)
        _run(["wineboot", "-u"], env=wine_env, timeout=180)
        _run(["wineserver", "-w"], env=wine_env, timeout=60)
        xtest = True
        stdout_path = output / "stdout.log"
        stderr_path = output / "stderr.log"
        with stdout_path.open("wb") as stdout_file, stderr_path.open("wb") as stderr_file:
            process = subprocess.Popen(
                [shutil.which("wine"), str(executable)],
                cwd=str(work), env=wine_env, stdin=subprocess.DEVNULL,
                stdout=stdout_file, stderr=stderr_file,
            )
            process_environment = wine_env
            _wait_for_ack(process, stdout_path, "PF339_SESSION_READY")
            window = _wait_for_window(process, x_env)
            geometry = _run(["xdotool", "getwindowgeometry", "--shell", window], env=x_env).stdout
            values = dict(re.findall(r"(?m)^(X|Y|WIDTH|HEIGHT)=(\d+)$", geometry))
            require(values.get("WIDTH") == "320" and values.get("HEIGHT") == "240",
                    f"Unexpected fixture window geometry: {geometry}")
            origin_x, origin_y = int(values["X"]), int(values["Y"])
            before_data = _capture_frame(":339", output / "frame-before.xwd")
            before = parse_xwd_pixel(before_data, origin_x + 50, origin_y + 50)
            require(before == (255, 0, 0), f"Initial X11 pixel was not red: {before}")

            _run(["xdotool", "windowfocus", "--sync", window], env=x_env)
            _run(["xdotool", "mousemove", "--sync", str(origin_x + 50), str(origin_y + 50),
                  "click", "--clearmodifiers", "1"], env=x_env)
            _wait_for_ack(process, stdout_path, "PF339_XTEST_CLICK_ACK=1")
            after = None
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                frame = _capture_frame(":339", output / "frame-after.xwd")
                after = parse_xwd_pixel(frame, origin_x + 50, origin_y + 50)
                if after == (0, 255, 0):
                    break
                time.sleep(0.1)
            require(after == (0, 255, 0), f"X11 pixel did not change after XTest click: {after}")

            _run(["xdotool", "key", "--clearmodifiers", "space"], env=x_env)
            return_code = process.wait(timeout=20)
            process = None

        _run(["wineserver", "-k"], env=wine_env, timeout=10)
        stdout = stdout_path.read_text(encoding="utf-8", errors="replace")
        stderr = stderr_path.read_text(encoding="utf-8", errors="replace")
        require(len(stdout_path.read_bytes()) <= MAX_LOG_BYTES, "stdout output budget exceeded")
        require(len(stderr_path.read_bytes()) <= MAX_LOG_BYTES, "stderr output budget exceeded")
        result = verify_session(
            layout["version"], pe_machine, pe_magic, return_code, stdout, stderr,
            before, after, xtest,
        )
        verify_inventory(Path("/"), layout["files"], APPROVED_RUNTIME_TARGETS)
        result.update({
            "fixture_sha256": fixture_digest,
            "fixture_bytes": executable.stat().st_size,
            "runtime_files": len(layout["files"]),
            "runtime_manifest_sha256": sha256(
                (output / "wine11-runtime-layout.json").read_bytes()),
            "sandbox_network": "none",
            "xvfb_display": ":339",
            "frame_capture": "XWD root capture via X11",
            "input_transport": "XTest through xdotool",
        })
        report_path.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        print(result["status"])
    except Exception as error:
        report_path.write_text(json.dumps({
            "status": "PF339_ISOLATED_WINE11_X11_XTEST_FAILED",
            "error": f"{type(error).__name__}: {error}",
        }, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        raise
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        subprocess.run(["wineserver", "-k"], env=process_environment or wine_env, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=10)
        if server is not None and server.poll() is None:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait(timeout=5)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    run_experiment(args.output)
