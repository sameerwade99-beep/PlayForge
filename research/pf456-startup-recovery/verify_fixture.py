"""Read-only PF456 diagnostic; never extracts, executes or authorizes a fixture."""
import argparse
import hashlib
import json
import pathlib
import stat
import zipfile


ORIGINAL = {
    "bzImage": "83c9ad01c3198d234cdf451e416bb10f969c369b04855be1b5bcf9133b0c13cd",
    "initramfs.cpio.gz": "bc6ff688c2c39364b3cdf2b19fc9f29559ae20cb0fcf2dd4126fa76664dbc537",
    "init.c": "99dbca8a60672271623ec0130ceb2e492f3e8afc34ea4708170417e54f8fabb0",
    "package.txt": "89fa74ec58511a5ac5ac3fff1d73f09ec7cc664bb9fb932119a02f496adb6660",
}
MAX_ZIP = 64 * 1024 * 1024
MAX_MEMBER = 32 * 1024 * 1024


def digest(stream, limit):
    h = hashlib.sha256()
    total = 0
    while chunk := stream.read(65536):
        total += len(chunk)
        if total > limit:
            raise ValueError("size limit exceeded")
        h.update(chunk)
    return h.hexdigest(), total


def inspect(path, expected_zip_sha, pins=ORIGINAL):
    """Compare exact fixture bytes to known metadata and original component pins."""
    path = pathlib.Path(path)
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_ZIP:
        raise ValueError("invalid fixture path or size")
    with path.open("rb") as f:
        zip_sha, _ = digest(f, MAX_ZIP)
    if zip_sha != expected_zip_sha:
        raise ValueError("fixture archive transport digest mismatch")
    results = {}
    with zipfile.ZipFile(path) as z:
        entries = z.infolist()
        for name, expected in pins.items():
            matches = [m for m in entries if m.filename == name]
            if len(matches) != 1:
                raise ValueError(f"missing or duplicate fixed member: {name}")
            m = matches[0]
            filetype = stat.S_IFMT(m.external_attr >> 16)
            if m.is_dir() or filetype not in (0, stat.S_IFREG) or not 0 < m.file_size <= MAX_MEMBER:
                raise ValueError(f"invalid fixed member: {name}")
            with z.open(m) as f:
                actual, length = digest(f, MAX_MEMBER)
            if length != m.file_size:
                raise ValueError(f"member length mismatch: {name}")
            results[name] = {"sha256": actual, "bytes": length, "matches_original": actual == expected}
    return {"fixture_sha256": zip_sha, "matches": sum(r["matches_original"] for r in results.values()), "total": len(results), "members": results, "original_component_match": all(r["matches_original"] for r in results.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=pathlib.Path)
    parser.add_argument("expected_zip_sha256", help="exact artifact digest from GitHub metadata")
    args = parser.parse_args()
    result = inspect(args.fixture, args.expected_zip_sha256)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["original_component_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
