"""Read-only APK upgrade compatibility check using Android SDK build tools."""
import argparse
import json
import re
import subprocess
from pathlib import Path


def parse_metadata(badging, signing):
    package = re.search(r"(?m)^package: name='([^']+)' versionCode='([0-9]+)'", badging)
    certs = re.findall(r'(?im)^Signer #\d+ certificate SHA-256 digest:\s*([0-9a-f]{64})\s*$', signing)
    if not package or not certs or len(certs) != len(set(certs)):
        raise ValueError('Missing or ambiguous package/signing metadata')
    return {'package': package[1], 'version_code': int(package[2]),
            'certificates': sorted(c.lower() for c in certs)}


def compare(old, new):
    errors = []
    if old['package'] != new['package']:
        errors.append('PACKAGE_CHANGED')
    if old['certificates'] != new['certificates']:
        errors.append('SIGNING_CERTIFICATE_CHANGED')
    if new['version_code'] <= old['version_code']:
        errors.append('VERSION_CODE_NOT_INCREASED')
    return {'upgrade_metadata': 'FAIL' if errors else 'PASS', 'errors': errors,
            'previous': old, 'candidate': new, 'device_upgrade': 'NOT_RUN',
            'data_retention': 'NOT_VERIFIED'}


def inspect(apk, aapt, apksigner):
    if not apk.is_file():
        raise ValueError('APK file missing: ' + str(apk))
    badging = subprocess.check_output([aapt, 'dump', 'badging', str(apk.resolve())], text=True)
    signing = subprocess.check_output([apksigner, 'verify', '--print-certs', str(apk.resolve())], text=True)
    return parse_metadata(badging, signing)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('previous', type=Path)
    p.add_argument('candidate', type=Path)
    p.add_argument('--aapt', default='aapt')
    p.add_argument('--apksigner', default='apksigner')
    args = p.parse_args()
    try:
        report = compare(inspect(args.previous, args.aapt, args.apksigner),
                         inspect(args.candidate, args.aapt, args.apksigner))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        report = {'upgrade_metadata': 'NOT_VERIFIED', 'reason': str(exc),
                  'device_upgrade': 'NOT_RUN', 'data_retention': 'NOT_VERIFIED'}
    print(json.dumps(report, indent=2))
    return 0 if report['upgrade_metadata'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
