import gzip
import unittest
from build_guest import rewrite, GUI, pack, parse

def entry(name, data, ino):
    return name, [ino,0o100644,0,0,1,0,len(data),0,0,0,0,len(name)+1,0], data

# Use a single exact anchor and two archive trailers.
GUI_SOURCE = b"#!/bin/sh\n  clear_ok=0\n  echo unchanged\n"

def fixture(gui=GUI_SOURCE):
    rows = [entry("init",b"first",1), entry("TRAILER!!!",b"",2),
            entry(GUI,gui,3), entry("pf-overlay/pinned.dxbc",b"fixed DXBC",4),
            entry("TRAILER!!!",b"",5)]
    return gzip.compress(pack(rows),mtime=0)

class GuestRewrite(unittest.TestCase):
    def test_only_gui_changed(self):
        raw = fixture()
        new, gui = rewrite(raw,GUI_SOURCE)
        original = parse(gzip.decompress(raw))
        actual = parse(gzip.decompress(new))
        self.assertEqual([x for x in original if x[0] != GUI],
                         [x for x in actual if x[0] != GUI])
        self.assertIn(b"PF345_PIXELS",gui)
        self.assertIn(b"echo unchanged",gui)
        self.assertEqual(rewrite(raw,GUI_SOURCE),(new,gui))
    def test_bad_gui(self):
        with self.assertRaises(ValueError):
            rewrite(fixture(),b"not the archived script")
    def test_missing_anchor(self):
        wrong=b"#!/bin/sh\ntrue\n"
        with self.assertRaises(ValueError):
            rewrite(fixture(wrong),wrong)

if __name__=="__main__":
    unittest.main()
