import importlib.util
import os
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


MODULE_PATH = Path(__file__).with_name("verify.py")
SPEC = importlib.util.spec_from_file_location("pf339_verify", MODULE_PATH)
verify = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(verify)


def pe64_fixture(machine=0x8664, magic=0x20B):
    data = bytearray(0x100)
    data[:2] = b"MZ"
    data[0x3C:0x40] = (0x80).to_bytes(4, "little")
    data[0x80:0x84] = b"PE\0\0"
    data[0x84:0x86] = machine.to_bytes(2, "little")
    data[0x94:0x96] = (0x20).to_bytes(2, "little")
    data[0x98:0x9A] = magic.to_bytes(2, "little")
    return bytes(data)


def xwd_fixture(pixel):
    words = [
        100, 7, 2, 24, 2, 2, 0, 0, 32, 0, 32, 32, 8, 4,
        0x00FF0000, 0x0000FF00, 0x000000FF, 8, 256, 0, 2, 2, 0, 0, 0,
    ]
    header = struct.pack("<25I", *words)
    return header + pixel.to_bytes(4, "little") * 4


class Pf339ExecutionTests(unittest.TestCase):
    def test_accepts_exact_wine_11_version_only(self):
        self.assertEqual(verify.check_wine_version("wine-11.0\n"), "wine-11.0")
        for bad in ("wine-10.0\n", "wine-11.1\n", "Wine 11.0\n", ""):
            with self.subTest(bad=bad), self.assertRaises(verify.VerificationError):
                verify.check_wine_version(bad)

    def test_accepts_only_amd64_pe32_plus(self):
        self.assertEqual(verify.parse_pe64(pe64_fixture()), (0x8664, 0x20B))
        for bad in (b"MZ", pe64_fixture(machine=0x14C), pe64_fixture(magic=0x10B)):
            with self.subTest(bad=bad[:4]), self.assertRaises(verify.VerificationError):
                verify.parse_pe64(bad)

    def test_controlled_executable_hash_is_required_before_launch(self):
        executable = pe64_fixture()
        digest = verify.sha256(executable)
        self.assertEqual(verify.verify_fixture_digest(executable, digest), (0x8664, 0x20B))
        with self.assertRaises(verify.VerificationError):
            verify.verify_fixture_digest(executable + b"changed", digest)

    def test_execution_refuses_to_run_outside_networkless_container(self):
        with patch.dict(os.environ, {"PF339_ISOLATED": "0"}):
            with self.assertRaises(verify.VerificationError):
                verify.require_isolated_environment()

    def test_xwd_pixel_decoder_reads_color_changes(self):
        self.assertEqual(verify.parse_xwd_pixel(xwd_fixture(0x00FF0000), 0, 0), (255, 0, 0))
        self.assertEqual(verify.parse_xwd_pixel(xwd_fixture(0x0000FF00), 1, 1), (0, 255, 0))
        with self.assertRaises(verify.VerificationError):
            verify.parse_xwd_pixel(xwd_fixture(0x00FF0000), 2, 0)

    def test_runtime_inventory_rejects_modified_file_and_escape_link(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            executable = root / "usr" / "bin" / "wine"
            executable.parent.mkdir(parents=True)
            executable.write_bytes(b"wine-11")
            executable.chmod(0o755)
            entry = verify.inventory_entry(root, executable)
            self.assertTrue(verify.verify_inventory(root, [entry]))
            executable.write_bytes(b"modified")
            with self.assertRaises(verify.VerificationError):
                verify.verify_inventory(root, [entry])

            outside = root.parent / "pf339-outside"
            outside.write_text("outside")
            link = root / "usr" / "bin" / "escape"
            link.symlink_to(outside)
            try:
                with self.assertRaises(verify.VerificationError):
                    verify.inventory_entry(root, link)
            finally:
                outside.unlink()

    def test_positive_process_pixel_and_input_evidence(self):
        stdout = "\n".join((
            "PF339_SESSION_READY",
            "PF339_XTEST_CLICK_ACK=1",
            "PF339_XTEST_KEY_ACK=space",
            "PF339_FIXTURE_EXIT=23",
        ))
        result = verify.verify_session(
            "wine-11.0", 0x8664, 0x20B, 23, stdout, "PF339_FIXTURE_STDERR\n",
            (255, 0, 0), (0, 255, 0), True,
        )
        self.assertEqual(result["status"], "PF339_ISOLATED_WINE11_X11_XTEST_OK")

    def test_rejects_missing_input_pixel_change_exit_and_oversized_output(self):
        stdout = "PF339_SESSION_READY\nPF339_XTEST_CLICK_ACK=1\nPF339_XTEST_KEY_ACK=space\nPF339_FIXTURE_EXIT=23\n"
        cases = (
            dict(return_code=0),
            dict(stdout=stdout.replace("PF339_XTEST_CLICK_ACK=1\n", "")),
            dict(after=(255, 0, 0)),
            dict(xtest_available=False),
            dict(stderr="PF339_FIXTURE_STDERR\n" + ("x" * verify.MAX_LOG_BYTES)),
        )
        for change in cases:
            values = dict(
                version="wine-11.0", pe_machine=0x8664, pe_magic=0x20B,
                return_code=23, stdout=stdout, stderr="PF339_FIXTURE_STDERR\n",
                before=(255, 0, 0), after=(0, 255, 0), xtest_available=True,
            )
            values.update(change)
            with self.subTest(change=change), self.assertRaises(verify.VerificationError):
                verify.verify_session(**values)

    def test_rejects_duplicate_or_reordered_acknowledgements(self):
        bad_logs = (
            "PF339_SESSION_READY\nPF339_XTEST_CLICK_ACK=1\nPF339_XTEST_CLICK_ACK=1\n"
            "PF339_XTEST_KEY_ACK=space\nPF339_FIXTURE_EXIT=23\n",
            "PF339_XTEST_CLICK_ACK=1\nPF339_SESSION_READY\nPF339_XTEST_KEY_ACK=space\nPF339_FIXTURE_EXIT=23\n",
        )
        for stdout in bad_logs:
            with self.subTest(stdout=stdout), self.assertRaises(verify.VerificationError):
                verify.verify_session(
                    "wine-11.0", 0x8664, 0x20B, 23, stdout, "PF339_FIXTURE_STDERR\n",
                    (255, 0, 0), (0, 255, 0), True,
                )


if __name__ == "__main__":
    unittest.main()
