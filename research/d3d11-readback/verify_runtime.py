"""Validate the standalone D3D11 probe's actual stdout and exit code.
A HARDWARE request is not proof of a physical GPU. No Android integration.
"""
import argparse
import json
import re
from pathlib import Path

HEADER = 'PLAYFORGE_D3D11_READBACK_X64'
LEVELS = {0xb000: '11_0', 0xa100: '10_1', 0xa000: '10_0'}


def renderer_evidence(trace):
    """Classify WineD3D GL renderer lines without attributing them to a driver request."""
    values = set()
    for line in trace.splitlines():
        match = re.search(r":(?:trace|fixme|warn|err):d3d:\w+\s+GL_RENDERER:\s*(.+)", line)
        if match:
            values.add(match[1].strip().rstrip('.').strip('"').lower())
    if not values:
        return 'UNKNOWN'
    if len(values) > 1:
        return 'MIXED'
    return 'VIRGL' if re.match(r'virgl(?:$|[ (])', values.pop()) else 'OTHER'


def verify(output, exit_code, trace='', *, fl93=False):
    header = HEADER + '_FL93' if fl93 else HEADER
    levels = {0x9300: '9_3'} if fl93 else LEVELS
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    if not lines or lines[0] != header or lines.count(header) != 1:
        raise ValueError('Missing or repeated probe header')
    starts = [i for i, line in enumerate(lines) if line.startswith('BACKEND=')]
    if len(starts) != 2 or starts[0] != 1 or [lines[i] for i in starts] != ['BACKEND=HARDWARE_REQUEST', 'BACKEND=WARP_REQUEST']:
        raise ValueError('Missing, extra or out-of-order backend records')
    results = {}
    for index, name in enumerate(('HARDWARE', 'WARP')):
        part = lines[starts[index]+1:starts[index+1] if index == 0 else -1]
        if len(part) < 2:
            raise ValueError('Incomplete backend record')
        device = re.fullmatch(r'DEVICE_HRESULT=(0x[0-9a-f]{8}) FEATURE_LEVEL=(0x[0-9a-f]{8})', part[0])
        result = re.fullmatch(r'RESULT=(PASS|FAIL)', part[-1])
        if not device or not result:
            raise ValueError('Malformed backend record')
        hr, level = (int(value, 16) for value in device.groups())
        passed = result[1] == 'PASS'
        pixels = re.fullmatch(r'PIXELS_CHECKED=(\d+) MISMATCHES=(\d+)', part[1]) if len(part) == 3 else None
        counts = tuple(map(int, pixels.groups())) if pixels else None
        if counts and (counts[0] != 12288 or counts[1] > counts[0]):
            raise ValueError('Invalid pixel counts')
        if len(part) > 2 and (hr >= 0x80000000 or level not in levels):
            raise ValueError('Readback stage without a valid device')
        if passed:
            if hr >= 0x80000000 or level not in levels or counts != (12288, 0):
                raise ValueError('PASS without complete successful readback')
        elif counts == (12288, 0):
            raise ValueError('FAIL conflicts with successful pixel counts')
        elif not passed and counts is None:
            if len(part) == 2:
                if hr < 0x80000000 and level in levels:
                    raise ValueError('Missing failure evidence after successful device creation')
            elif len(part) == 3:
                failure = re.fullmatch(r'(?:CREATE_TARGET|CREATE_VIEW|CREATE_STAGING|MAP)_FAILED=(0x[0-9a-f]{8})', part[1])
                if part[1] != 'INVALID_READBACK' and not failure:
                    raise ValueError('Unrecognized failure record')
            else:
                raise ValueError('Unexpected extra backend records')
        results[name] = {'result': result[1], 'hresult': device[1], 'feature_level': device[2], 'feature_level_name': levels.get(level) if hr < 0x80000000 else None, 'pixels_checked': counts[0] if counts else None, 'mismatches': counts[1] if counts else None}
    summary = 'SUMMARY HARDWARE=' + results['HARDWARE']['result'] + ' WARP=' + results['WARP']['result']
    expected = int(results['HARDWARE']['result'] == 'FAIL') + 2 * int(results['WARP']['result'] == 'FAIL')
    if lines[-1] != summary or exit_code != expected:
        raise ValueError('Summary or actual process exit code mismatch')
    return {'profile': 'FL93' if fl93 else 'FL10_PLUS', 'session_gl_renderer': renderer_evidence(trace), 'report_consistency': 'PASS', 'backends': results, 'process_exit_code': exit_code, 'physical_gpu_acceleration': 'NOT_VERIFIED', 'android_apk': 'NOT_BUILT'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fl93', action='store_true')
    parser.add_argument('stdout', type=Path)
    parser.add_argument('--exit-code', type=int, required=True)
    parser.add_argument('--wine-stderr', type=Path)
    args = parser.parse_args()
    try:
        result = verify(args.stdout.read_text(encoding='utf-8'), args.exit_code,
                        args.wine_stderr.read_text(errors='replace') if args.wine_stderr else '', fl93=args.fl93)
    except ValueError as exc:
        parser.exit(4, f'INVALID_REPORT: {exc}\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
