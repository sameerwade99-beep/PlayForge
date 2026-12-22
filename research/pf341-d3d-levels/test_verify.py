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
