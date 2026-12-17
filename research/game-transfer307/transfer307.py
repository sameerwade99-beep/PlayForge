#!/usr/bin/env python3
"""PF307 data-only guest disk writer. No execution, mounts or host shares."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import tarfile

MAX_BYTES = 128 * 1024**3
MAX_FILES = 10000

def valid(name):
    if not isinstance(name, str) or not name or len(name.split('/')) > 17:
        raise ValueError("invalid path")
    for component in name.split('/'):
        if (not component or component in ('.', '..') or len(component) > 255
            or component.endswith(('.', ' '))
            or any(ord(c) < 32 or c in '\\:"<>|?*' for c in component)):
            raise ValueError("invalid path")
    return name

def open_file(root, name):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open(root, flags | os.O_DIRECTORY)
    try:
        parts = name.split('/')
        for part in parts[:-1]:
            new = os.open(part, flags | os.O_DIRECTORY, dir_fd=fd)
            os.close(fd)
            fd = new
        return os.fdopen(os.open(parts[-1], flags | os.O_NONBLOCK, dir_fd=fd), 'rb')
    finally:
        os.close(fd)

class HashReader:
    def __init__(self, source):
        self.source = source
        self.digest = hashlib.sha256()
    def read(self, size):
        data = self.source.read(size)
        self.digest.update(data)
        return data

def write_disk(snapshot, destination, checksums):
    snapshot, destination, checksums = map(Path, (snapshot, destination, checksums))
    if destination.exists() or checksums.exists():
        raise FileExistsError("refuse overwrite")
    if destination.resolve() == checksums.resolve() or snapshot.resolve() in destination.resolve().parents or snapshot.resolve() in checksums.resolve().parents:
        raise ValueError("output must be separate from snapshot")
    manifest_path = snapshot / 'manifest.json'
    if manifest_path.stat().st_size > 16 * 1024**2:
        raise ValueError("manifest too large")
    manifest = json.loads(manifest_path.read_text())
    if manifest['schema'] != 1 or manifest['executed'] is not False or manifest['executionAuthorized'] is not False:
        raise ValueError("unexpected manifest")
    files = manifest['files']
    if not 1 <= len(files) <= MAX_FILES:
        raise ValueError("file count")
    entries, paths, total = [], set(), 0
    for item in files:
        name = valid(item['path'])
        key = name.casefold()
        if key in paths:
            raise ValueError("duplicate path")
        paths.add(key)
        size, digest = item['bytes'], item['sha256']
        if type(size) is not int or size < 0 or not isinstance(digest, str) or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            raise ValueError("invalid file metadata")
        total += size
        if total > MAX_BYTES:
            raise ValueError("byte budget")
        entries.append((name, size, digest))
    if total != manifest['bytes'] or valid(manifest['entry']) not in {n for n, _, _ in entries}:
        raise ValueError("snapshot mismatch")
    for key in paths:
        if any('/'.join(key.split('/')[:i]) in paths for i in range(1, len(key.split('/')))):
            raise ValueError("file/directory collision")
    made_disk = made_checksums = False
    try:
        with destination.open('xb') as out:
            made_disk = True
            with tarfile.open(fileobj=out, mode='w|', format=tarfile.USTAR_FORMAT, encoding='utf-8', errors='strict') as tar:
                for name, size, digest in sorted(entries):
                    with open_file(snapshot / 'files', name) as source:
                        before = os.fstat(source.fileno())
                        if not stat.S_ISREG(before.st_mode) or before.st_size != size:
                            raise ValueError("source not expected regular file")
                        meta = tarfile.TarInfo(name)
                        meta.size, meta.mode, meta.mtime = size, 0o600, 0
                        reader = HashReader(source)
                        tar.addfile(meta, reader)
                        after = os.fstat(source.fileno())
                        if reader.digest.hexdigest() != digest or (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
                            raise ValueError("source changed or digest mismatch")
            out.flush()
            os.fsync(out.fileno())
        with checksums.open('x', encoding='utf-8', newline='\n') as f:
            made_checksums = True
            for name, _, digest in sorted(entries):
                f.write(f'{digest}  {name}\n')
        return {'files': len(entries), 'bytes': total, 'diskBytes': destination.stat().st_size, 'executed': False}
    except BaseException:
        if made_disk:
            destination.unlink(missing_ok=True)
        if made_checksums:
            checksums.unlink(missing_ok=True)
        raise

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('snapshot')
    p.add_argument('disk')
    p.add_argument('checksums')
    args = p.parse_args()
    print(json.dumps(write_disk(args.snapshot, args.disk, args.checksums)))
