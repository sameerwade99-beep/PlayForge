import unittest
from classify357 import classify
D='PF354_WINE_DIALOG: 163.570:0024:trace:msgbox:MSGBOX_OnInit L"Please run Grand Theft Auto V using Rockstar Games Launcher.\\n"'
G='PF354_GRAPHICS_ERROR: 158.406:0134:warn:wgl:egldrv_context_create Context creation failed (error 0x3009).'
F="PF354_GRAPHICS_ERROR: 158.407:0134:warn:d3d:wined3d_adapter_gl_init Couldn't create an OpenGL {} context, trying fallback to a lower version."
P=["PF355_CONTROL_METADATA_ONLY","PF355_DIRECT_SOURCE_MOUNT_READY","PF355_DIRECT_ENTRY_READY","PF355_DIRECT_SOURCE_UNMOUNTED"]
T="PF356_ANDROID_DIRECT_TRANSPORT stage=CLEAN_EOF peer=verified headers=538 guard=not_rejected"
class TestReport357(unittest.TestCase):
    def test_actual_independent_markers(self):
        result=classify("\n".join([T]+P+[D,G,F.format("4.4"),F.format("3.2"),"OpenGL version string: 2.1 Mesa 22.3.6"]))
        self.assertTrue(result["direct_source_ordered_clean"])
        self.assertTrue(result["launcher_required_dialog_observed"])
        self.assertTrue(result["egl_bad_match_observed"])
        self.assertEqual(result["failed_desktop_context_versions"],["3.2","4.4"])
        self.assertEqual(result["guest_gl_version"],"2.1")
        self.assertFalse(result["gameplay_certified"])
    def test_incomplete_source_not_success(self):
        for report in ("\n".join([T]+P[:-1]),"\n".join([T]+list(reversed(P))),"\n".join([T,T]+P)):
            self.assertFalse(classify(report)["direct_source_ordered_clean"])
    def test_renderer_versus_guest_not_confused(self):
        a=classify("PF251_ANDROID_QEMU_GL_VERSION=OpenGL ES 3.2")
        self.assertIsNone(a["guest_gl_version"])
        self.assertFalse(a["gameplay_certified"])
    def test_launcher_and_graphics_independent(self):
        self.assertTrue(classify(D)["launcher_required_dialog_observed"])
        self.assertFalse(classify(D)["egl_bad_match_observed"])
        self.assertTrue(classify(G)["egl_bad_match_observed"])
        self.assertFalse(classify(G)["launcher_required_dialog_observed"])
    def test_exact_match_only(self):
        self.assertFalse(classify("user says "+D)["launcher_required_dialog_observed"])
        self.assertFalse(classify(D+" extra")["launcher_required_dialog_observed"])
        self.assertFalse(classify(G.replace("0x3009","0x3001"))["egl_bad_match_observed"])
    def test_bound(self):
        with self.assertRaises(ValueError):classify("a"*32769)
if __name__=="__main__":unittest.main()
