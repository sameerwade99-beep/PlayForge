#!/usr/bin/env python3
"""Preview 248: read-only validation of a user-selected, privately staged game EXE.

This is a host/guest integration component, not an execution authorization.
The caller must stage the selected directory in an isolated, trusted workspace
and prevent concurrent modification. No executable is started by this module.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import struct
import sys


class Rejected(ValueError):
    pass


def inspect(root, entry):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise Rejected("Game root is not a directory")
    # Accept a relative POSIX path only; do not accept host or Windows paths.
    if not entry or "\\" in entry or ":" in entry or "\0" in entry:
        raise Rejected("Invalid relative game entry")
    parts = entry.split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise Rejected("Absolute paths and traversal are not accepted")
    if not parts[-1].lower().endswith(".exe"):
        raise Rejected("Select a Windows .exe entry")
    # Open relative to directory descriptors; never follow symbolic links.
    # The caller owns the lifetime and isolation of the staging directory.
    flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW
    directory = os.open(root, flags | os.O_DIRECTORY)
    try:
        for part in parts[:-1]:
            child = os.open(part, flags | os.O_DIRECTORY, dir_fd=directory)
            os.close(directory)
            directory = child
        fd = os.open(parts[-1], flags | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, "rb") as f:
            before = os.fstat(f.fileno())
            if not stat.S_ISREG(before.st_mode) or before.st_size < 64:
                raise Rejected("Entry must be a regular PE file")
            dos = f.read(64)
            if dos[:2] != b"MZ":
                raise Rejected("Missing DOS header")
            offset = struct.unpack_from("<I", dos, 60)[0]
            if not 64 <= offset <= min(before.st_size - 24, 16 * 1024 * 1024):
                raise Rejected("Invalid PE offset")
            f.seek(offset)
            pe = f.read(24)
            if pe[:4] != b"PE\0\0":
                raise Rejected("Missing PE signature")
            machine, sections, _, _, _, opt_size, characteristics = struct.unpack(
                "<HHIIIHH", pe[4:])
            if machine != 0x8664 or not (characteristics & 2) or characteristics & 0x2000:
                raise Rejected("Only executable Windows x86-64 PE images are accepted")
            if not 1 <= sections <= 96 or opt_size < 112:
                raise Rejected("Invalid PE section or optional-header count")
            end = offset + 24 + opt_size + 40 * sections
            if end > before.st_size:
                raise Rejected("Truncated PE headers")
            optional = f.read(opt_size)
            if struct.unpack_from("<H", optional)[0] != 0x20B:
                raise Rejected("Expected PE32+")
            for _ in range(sections):
                section = f.read(40)
                raw_size, raw_offset = struct.unpack_from("<II", section, 16)
                if raw_size and (raw_offset < end or raw_offset + raw_size > before.st_size):
                    raise Rejected("PE section outside file bounds")
            f.seek(0)
            digest = hashlib.sha256()
            while True:
                block = f.read(1024 * 1024)
                if not block:
                    break
                digest.update(block)
            after = os.fstat(f.fileno())
            if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                after.st_size, after.st_mtime_ns, after.st_ctime_ns):
                raise Rejected("Entry changed during inspection")
            return {
                "status": "PLAYFORGE_248_EXTERNAL_PE_PREFLIGHT_OK",
                "relative_entry": entry,
                "architecture": "x86_64",
                "format": "PE32+",
                "size": before.st_size,
                "sha256": digest.hexdigest(),
                "execution_authorized": False,
                "executed": False,
            }
    finally:
        os.close(directory)


def self_test():
    import tempfile
    import unittest

    class Tests(unittest.TestCase):
        def setUp(self):
            self.temp = tempfile.TemporaryDirectory()
            self.addCleanup(self.temp.cleanup)
            self.root = Path(self.temp.name)
            blob = bytearray(512)
            blob[:2] = b"MZ"
            struct.pack_into("<I", blob, 60, 64)
            blob[64:68] = b"PE\0\0"
            struct.pack_into("<HHIIIHH", blob, 68, 0x8664, 1, 0, 0, 0, 112, 2)
            struct.pack_into("<H", blob, 88, 0x20B)
            struct.pack_into("<II", blob, 216, 272, 240)
            self.blob = blob
            (self.root / "GTA5.exe").write_bytes(blob)

        def test_valid(self):
            report = inspect(self.root, "GTA5.exe")
            self.assertEqual(report["sha256"], hashlib.sha256(self.blob).hexdigest())
            self.assertFalse(report["executed"])
            self.assertFalse(report["execution_authorized"])

        def test_invalid_paths(self):
            for value in ("../GTA5.exe", "/GTA5.exe", "C:\\GTA5.exe", "a//GTA5.exe"):
                with self.subTest(value=value), self.assertRaises(Rejected):
                    inspect(self.root, value)

        def test_symlink(self):
            (self.root / "other.exe").symlink_to("GTA5.exe")
            with self.assertRaises(OSError):
                inspect(self.root, "other.exe")

        def test_invalid_image(self):
            for location, value in ((0, 0), (68, 0), (220, 255)):
                blob = bytearray(self.blob)
                blob[location] = value
                (self.root / "bad.exe").write_bytes(blob)
                with self.subTest(location=location), self.assertRaises(Rejected):
                    inspect(self.root, "bad.exe")

        def test_truncated(self):
            (self.root / "short.exe").write_bytes(self.blob[:100])
            with self.assertRaises(Rejected):
                inspect(self.root, "short.exe")

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root")
    parser.add_argument("--entry")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.root is None or args.entry is None:
        parser.error("--root and --entry are required")
    try:
        print(json.dumps(inspect(args.root, args.entry), sort_keys=True))
        return 0
    except (OSError, Rejected, struct.error) as error:
        print(json.dumps({"status": "PLAYFORGE_248_EXTERNAL_PE_PREFLIGHT_FAILED",
                          "error": str(error), "executed": False}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
