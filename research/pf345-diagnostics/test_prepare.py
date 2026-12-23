import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest
from prepare import ROOT, SUMMARY, draw_candidate, integration_candidate

BLUE = bytes((0,0,255,255))
GREEN = bytes((0,255,0,255))
REF = b"".join(GREEN if 6.4<=y+.5<57.6 and abs(x+.5-32)<(y+.5-6.4)/2 else BLUE
               for y in range(64) for x in range(64))

class Diagnostics(unittest.TestCase):
    def summary(self, clear, draw):
        with tempfile.TemporaryDirectory() as path:
            Path(path,"clear.bin").write_bytes(clear)
            Path(path,"rgba.bin").write_bytes(draw)
            result = subprocess.run(["/bin/sh","-ec",SUMMARY], cwd=path,
                                    text=True,capture_output=True,check=True)
            return result.stdout.splitlines()
    def test_reference(self):
        clear, draw = self.summary(BLUE*4096, REF)
        self.assertIn("sha256=c34fb4331b2d031d7c644860b54a678424c66ef12352fc165a91dc09840d98fd",clear)
        self.assertIn("sha256=1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634",draw)
        self.assertIn(" mismatch=0 ",draw)
        self.assertIn("blue=2744 green=1352",draw)
    def test_zero(self):
        a,b = self.summary(bytes(16384),bytes(16384))
        for line in (a,b):
            self.assertIn("mismatch=4096",line)
            self.assertIn("zero=4096",line)
    def test_bgra(self):
        swap=lambda data: b"".join(bytes((b,g,r,a)) for r,g,b,a in zip(data[::4],data[1::4],data[2::4],data[3::4]))
        for line in self.summary(swap(BLUE*4096),swap(REF)):
            self.assertIn("bgra_mismatch=0",line)
            self.assertNotIn(" mismatch=0 ",line)
    def test_flip(self):
        flip=b"".join(REF[i:i+256] for i in range(63*256,-1,-256))
        _,line=self.summary(BLUE*4096,flip)
        self.assertIn("flip_mismatch=0",line)
        self.assertNotIn(" mismatch=0 ",line)
    def test_clear_only_and_corruption(self):
        _,line=self.summary(BLUE*4096,BLUE*4096)
        self.assertIn("mismatch=1352",line)
        _,line=self.summary(BLUE*4096,bytes([REF[0]^1])+REF[1:])
        self.assertIn(" mismatch=1 ",line)
    def test_short_or_extra(self):
        for raw in (REF[:-1],REF+b"abcd"):
            self.assertEqual(self.summary(BLUE*4096,raw)[1],"PF345_PIXEL_SUMMARY_UNAVAILABLE file=rgba.bin")
    def test_strict_gate_unchanged(self):
        original=(ROOT/"research/pf342-guest/draw.sh").read_text()
        candidate=draw_candidate(original)
        self.assertEqual(candidate.replace(SUMMARY+"\n",""),original)
        subprocess.run(["/bin/sh","-n"],input=candidate,text=True,check=True)
        self.assertIn('fail344 PIXEL_HASH_MISMATCH',candidate)
        self.assertIn('PF342_FL93_FXC_READBACK_OK',candidate)
    def test_android_source_transform(self):
        original=(ROOT/"research/pf344-android/integrate.py").read_text()
        candidate=integration_candidate(original)
        self.assertEqual(candidate.replace('include(4) { it.startsWith("PF345_PIXEL") }\\n                ',''),original)
        compile(candidate,"integrate.py","exec")
    def test_anchor_fail_closed(self):
        for fn in (draw_candidate,integration_candidate):
            with self.assertRaises(ValueError): fn("wrong revision")

if __name__ == "__main__":
    unittest.main()
