import unittest
from prepare_integration import ROOT, generate, ZIP, GUEST, GUI, REFERENCE, SIZE

class PinnedIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=(ROOT/"research/pf344-android/integrate.py").read_text()
        cls.staged=generate(cls.original)
        cls.ns={"__name__":"pf345_test"}
        exec(compile(cls.staged,"integrate.py","exec"),cls.ns)
    def test_pins(self):
        self.assertEqual(self.ns["PIN"],GUEST)
        self.assertEqual(self.ns["ZIP"],ZIP)
        self.assertEqual(self.ns["REF"],REFERENCE)
        self.assertIn(str(SIZE),self.staged)
        self.assertIn(GUI,self.staged)
    def test_unverified_manifest(self):
        for constraint in ("manifest['android_verified'] is False",
                           "manifest['build_only'] is True",
                           "manifest['diagnostic_only'] is True"):
            self.assertIn(constraint,self.staged)
    def test_security_and_markers_preserved(self):
        for token in ("SECURITY_REVIEW","linuxBootForeground","wineCandidateBusy.compareAndSet",
                      "PF256B_NATIVE_CAPABILITY_POLICY=upstream_no_forced_bits",
                      '"-nic","none"',"sha(source)==sourceDigest",
                      "PF344_STAGE_FAILED","PF344_DRAW_FAILED","PF341_STAGE_FAILED",
                      "PF342_FL93_FXC_READBACK_OK","PF342_RGBA_BEGIN","PF342_GUEST_COMPLETE"):
            self.assertIn(token,self.original)
            self.assertIn(token,self.staged)
    def test_new_summary(self):
        self.assertIn('include(4) { it.startsWith("PF345_PIXEL") }',self.staged)
        self.assertIn('include(24) { it.startsWith("PF344_") }',self.staged)
        self.assertIn("ANDROID_345_WINE_FL93",self.staged)
    def test_fail_on_wrong_source(self):
        with self.assertRaises(ValueError):
            generate(self.original.replace("len(boot)==17226728","len(boot)==1"))

if __name__=="__main__":
    unittest.main()
