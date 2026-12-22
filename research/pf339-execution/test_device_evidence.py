"""Validate bounded Android session evidence without claiming gameplay."""
import re
import unittest

def validate(report):
    def number(key):
        matches = re.findall(r"^" + re.escape(key) + r"=(\d+)$", report, re.M)
        if len(matches) != 1:
            raise ValueError(key)
        return int(matches[0])
    if number("PF317_ANDROID_LIBRARY_PROCESS_COMPLETE exit") != 0:
        raise ValueError("session exit")
    frames = number("PF328_ANDROID_LIVE_ROOT_FRAMES_VERIFIED")
    taps = number("PF328_ANDROID_XTEST_TAP_ACKS")
    used = number("PF330_ANDROID_LIVE_COMMANDS_USED")
    remaining = number("PF330_ANDROID_LIVE_COMMANDS_REMAINING")
    limit = number("PF330_ANDROID_LIVE_COMMAND_LIMIT")
    if not (frames > 0 and taps > 0 and frames + taps <= used and used + remaining == limit == 4096):
        raise ValueError("bounded transport evidence")
    return {"root_frames": frames, "tap_acks": taps, "gameplay_verified": False}

class DeviceEvidenceTests(unittest.TestCase):
    sample = """PF317_ANDROID_LIBRARY_PROCESS_COMPLETE exit=0
PF328_ANDROID_LIVE_ROOT_FRAMES_VERIFIED=84
PF328_ANDROID_XTEST_TAP_ACKS=7
PF330_ANDROID_LIVE_COMMANDS_USED=96
PF330_ANDROID_LIVE_COMMANDS_REMAINING=4000
PF330_ANDROID_LIVE_COMMAND_LIMIT=4096"""
    def test_bounded(self):
        self.assertFalse(validate(self.sample)["gameplay_verified"])
    def test_bad_exit(self):
        with self.assertRaises(ValueError):
            validate(self.sample.replace("exit=0", "exit=1"))
    def test_bad_budget(self):
        with self.assertRaises(ValueError):
            validate(self.sample.replace("4000", "4001"))
    def test_duplicate(self):
        with self.assertRaises(ValueError):
            validate(self.sample + "\nPF328_ANDROID_XTEST_TAP_ACKS=7")
