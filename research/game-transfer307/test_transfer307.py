import hashlib
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from transfer307 import write_disk

def fixture(root, exe=None):
    stage = root / 'snapshot'
    data = stage / 'files'
    (data / 'Game Data').mkdir(parents=True)
    files = {'REPO-fixture.exe': exe.read_bytes() if exe else b'MZ-test-data-only',
             'Game Data/resource.bin': bytes(range(256)) * 4096, 'zero.bin': b''}
    manifest = {'schema': 1, 'entry': 'REPO-fixture.exe', 'architecture': 'x86_64',
                'executed': False, 'executionAuthorized': False, 'files': [], 'bytes': 0}
    for name, body in files.items():
        (data / name).write_bytes(body)
        manifest['files'].append({'path': name, 'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()})
        manifest['bytes'] += len(body)
    (stage / 'manifest.json').write_text(json.dumps(manifest))
    return stage, files, manifest

class TransferTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.stage, self.files, self.manifest = fixture(self.root)
        self.disk, self.checksums = self.root / 'game.raw', self.root / 'expected.sha256'

    def write(self):
        return write_disk(self.stage, self.disk, self.checksums)

    def edit(self):
        (self.stage/'manifest.json').write_text(json.dumps(self.manifest))

    def test_round_trip(self):
        result = self.write()
        self.assertEqual(result['files'], 3)
        self.assertFalse(result['executed'])
        self.assertEqual(result['diskBytes'] % 512, 0)
        with tarfile.open(self.disk) as tar:
            self.assertEqual(set(tar.getnames()), set(self.files))
            for m in tar.getmembers():
                self.assertTrue(m.isfile())
                self.assertEqual(m.mode, 0o600)
                self.assertEqual(tar.extractfile(m).read(), self.files[m.name])
        with self.assertRaises(FileExistsError):
            self.write()

    def test_changed_bytes(self):
        (self.stage/'files'/'REPO-fixture.exe').write_bytes(b'x'*len(self.files['REPO-fixture.exe']))
        with self.assertRaises(ValueError):
            self.write()
        self.assertFalse(self.disk.exists())
        self.assertFalse(self.checksums.exists())

    def test_symlink_rejected(self):
        p = self.stage/'files'/'zero.bin'
        p.unlink()
        p.symlink_to('/dev/null')
        with self.assertRaises(OSError):
            self.write()
        self.assertFalse(self.disk.exists())

    def test_traversal(self):
        self.manifest['files'][0]['path'] = '../REPO-fixture.exe'
        self.edit()
        with self.assertRaises(ValueError):
            self.write()

    def test_duplicate_case(self):
        self.manifest['files'].append(dict(self.manifest['files'][0], path='repo-FIXTURE.exe'))
        self.edit()
        with self.assertRaises(ValueError):
            self.write()

    def test_forbid_output_in_snapshot(self):
        with self.assertRaises(ValueError):
            write_disk(self.stage, self.stage/'bad.raw', self.checksums)

if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == 'fixture':
        root = Path(sys.argv[2])
        root.mkdir(parents=True, exist_ok=True)
        stage, _, _ = fixture(root, Path(sys.argv[3]))
        disk = root/'game.raw'
        print(write_disk(stage, disk, root/'expected.sha256'))
        bad = root/'tampered.raw'
        bad.write_bytes(disk.read_bytes())
        with tarfile.open(disk) as t:
            offset = t.getmember('Game Data/resource.bin').offset_data
        with bad.open('r+b') as out:
            out.seek(offset)
            first = out.read(1)
            out.seek(offset)
            out.write(bytes([first[0] ^ 1]))
    else:
        unittest.main()
