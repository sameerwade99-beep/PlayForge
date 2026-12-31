import hashlib
import pathlib
import tempfile
import unittest
import warnings
import zipfile

from verify_fixture import inspect


class FixtureTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = pathlib.Path(self.temp.name) / "fixture.zip"
        self.pins = {"init.c": hashlib.sha256(b"expected").hexdigest()}

    def archive(self, entries):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(self.path, "w") as z:
                for name, value in entries:
                    z.writestr(name, value)
        return hashlib.sha256(self.path.read_bytes()).hexdigest()

    def test_exact(self):
        sha = self.archive([("init.c", b"expected")])
        self.assertTrue(inspect(self.path, sha, self.pins)["original_component_match"])

    def test_changed_payload_is_not_original(self):
        sha = self.archive([("init.c", b"changed")])
        self.assertFalse(inspect(self.path, sha, self.pins)["original_component_match"])

    def test_wrong_transport_digest_rejected(self):
        self.archive([("init.c", b"expected")])
        with self.assertRaisesRegex(ValueError, "transport digest"):
            inspect(self.path, "0" * 64, self.pins)

    def test_duplicate_rejected(self):
        sha = self.archive([("init.c", b"expected"), ("init.c", b"changed")])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            inspect(self.path, sha, self.pins)

    def test_missing_rejected(self):
        sha = self.archive([("unexpected", b"expected")])
        with self.assertRaisesRegex(ValueError, "missing"):
            inspect(self.path, sha, self.pins)

    def test_empty_rejected(self):
        sha = self.archive([("init.c", b"")])
        with self.assertRaisesRegex(ValueError, "invalid fixed member"):
            inspect(self.path, sha, self.pins)


if __name__ == "__main__":
    unittest.main()
