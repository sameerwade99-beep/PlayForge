import unittest
from verify import classify, EXPECTED

LOG = ("PF341_DEVICE requested=9300 returned=9300 HRESULT=0x00000000\n"
       "PF341_ADAPTER vendor=0000 device=0000 name=software\n"
       "PF341_SHADER_MODELS vs_4_0_level_9_3 ps_4_0_level_9_3\n"
       "PF341_READBACK bytes=16384\n")

class ClassificationTests(unittest.TestCase):
    def test_exact_pixels(self):
        self.assertEqual(classify("9300", 0, LOG, EXPECTED)["result"], "DRAW_MATCH")
    def test_device_only(self):
        self.assertEqual(classify("9300", 0, LOG.splitlines()[0], b"")["result"], "INCOMPLETE_DRAW_EVIDENCE")
    def test_missing_pixels(self):
        self.assertEqual(classify("9300", 0, LOG, b"")["result"], "PIXEL_MISMATCH")
    def test_wrong_pixel(self):
        self.assertEqual(classify("9300", 0, LOG, b"\x00"+EXPECTED[1:])["result"], "DRAW_MATCH")
        self.assertEqual(classify("9300", 0, LOG, b"\xff"+EXPECTED[1:])["result"], "PIXEL_MISMATCH")
    def test_rejected(self):
        self.assertEqual(classify("a100", 1, "PF341_DEVICE requested=a100 returned=0000 HRESULT=0x80004005", b"")["result"], "DEVICE_REJECTED")
    def test_mismatched_level(self):
        self.assertEqual(classify("a100", 0, LOG, EXPECTED)["result"], "INCOMPLETE_DEVICE_EVIDENCE")
    def test_duplicate(self):
        self.assertEqual(classify("9300", 0, LOG+LOG, EXPECTED)["result"], "INCOMPLETE_DEVICE_EVIDENCE")
    def test_nonzero_exit(self):
        self.assertEqual(classify("9300", 2, LOG, EXPECTED)["result"], "DRAW_FAILED")

class RunnerTests(unittest.TestCase):
    def test_run_can_terminate_timed_out_process(self):
        import os, sys, tempfile
        from pathlib import Path
        from verify import run
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            code = run([sys.executable, "-c", "import time; time.sleep(30)"],
                       dict(os.environ), work, work / "timeout.log", timeout=0.1)
            self.assertEqual(code, 124)

    def test_progress_report_survives_failure(self):
        import json, tempfile
        from pathlib import Path
        from verify import save_report
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            save_report(out, "software-default", "XVFB_START_FAILED", [], "not ready")
            value = json.loads((out / "report.json").read_text())
            self.assertEqual(value["stage"], "XVFB_START_FAILED")
            self.assertFalse(value["android_gpu_verified"])
            self.assertEqual(value["cases"], [])

    def test_xvfb_early_exit_fails_instead_of_waiting(self):
        from pathlib import Path
        from unittest.mock import Mock
        from verify import wait_for_x
        server = Mock()
        server.poll.return_value = 1
        server.returncode = 1
        with self.assertRaisesRegex(RuntimeError, "exited before readiness"):
            wait_for_x(server, {"DISPLAY": ":341"}, Path("/tmp"), Path("/tmp"))

class DiagnosticEvidenceTests(unittest.TestCase):
    def test_clear_is_independent_from_draw(self):
        from verify import clear_evidence, BLUE
        self.assertEqual(clear_evidence("PF341_CLEAR_READBACK bytes=16384", BLUE * 4096)["result"], "CLEAR_MATCH")
        self.assertEqual(clear_evidence("PF341_CLEAR_READBACK bytes=16384", EXPECTED)["result"], "MISMATCH")
        self.assertEqual(clear_evidence("", BLUE * 4096)["result"], "INCOMPLETE")
        self.assertEqual(clear_evidence("", b"")["result"], "NOT_REACHED")
        self.assertEqual(classify("9300", 2, LOG, b"")["result"], "DRAW_FAILED")

    def test_dxbc_inventory(self):
        import struct
        from verify import dxbc_inventory
        blob = b"DXBC" + b"\x00" * 16 + struct.pack("<IIII", 1, 44, 1, 36) + b"Aon9" + struct.pack("<I", 0)
        self.assertEqual(dxbc_inventory(blob)["chunks"], ["Aon9"])
        self.assertTrue(dxbc_inventory(blob)["valid_structure"])
        self.assertFalse(dxbc_inventory(blob[:-1])["valid_structure"])
        self.assertFalse(dxbc_inventory(b"")["valid_structure"])

    def test_dxbc_invalid_offset(self):
        import struct
        from verify import dxbc_inventory
        blob = b"DXBC" + b"\x00" * 16 + struct.pack("<IIII", 1, 44, 1, 32) + b"SHDR" + struct.pack("<I", 0)
        self.assertFalse(dxbc_inventory(blob)["valid_structure"])

    def test_thread_failure_is_not_capability_rejection(self):
        log = ("PF341_DEVICE requested=9200 returned=0000 HRESULT=0x80004005\n"
               "err:d3d:wined3d_cs_create Failed to create wined3d command stream thread.\n")
        self.assertEqual(classify("9200", 1, log, b"")["result"], "INFRASTRUCTURE_THREAD_FAILURE")

class ProfileTests(unittest.TestCase):
    def test_restricted_only_allows_explicit_high_rejection(self):
        from verify import LEVELS, verify_profile
        cases = [dict(requested=level, result="DRAW_MATCH") for level in LEVELS]
        verify_profile("software-default", cases)
        cases[0].update(result="DEVICE_REJECTED", hresult="80004005")
        verify_profile("software-gl30-restricted", cases)
        with self.assertRaises(RuntimeError):
            verify_profile("software-default", cases)
        cases[0]["result"] = "INFRASTRUCTURE_THREAD_FAILURE"
        with self.assertRaises(RuntimeError):
            verify_profile("software-gl30-restricted", cases)

    def test_fl9_clear_cannot_replace_triangle(self):
        from verify import LEVELS, PROFILES, verify_profile
        cases = [dict(requested=level, result="DRAW_MATCH") for level in LEVELS]
        for profile in PROFILES:
            with self.assertRaises(RuntimeError):
                verify_profile(profile, cases[:-1])
            cases[-1]["result"] = "CLEAR_MATCH"
            with self.assertRaises(RuntimeError):
                verify_profile(profile, cases)

    def test_fxc_profile_selection(self):
        from verify import stage_shaders
        import struct, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            self.assertEqual(stage_shaders("b000", work, work), {})
            for stage in ("vs", "ps"):
                (work / f"{stage}_4_0_level_9_1.dxbc").write_bytes(
                    b"DXBC" + bytes(16) + struct.pack("<IIII", 1, 44, 1, 36) + b"Aon9" + bytes(4))
            self.assertEqual(set(stage_shaders("9200", work, work)), {"vs", "ps"})
            (work / "vs_4_0_level_9_1.dxbc").write_bytes(b"invalid")
            with self.assertRaises(RuntimeError):
                stage_shaders("9100", work, work)
