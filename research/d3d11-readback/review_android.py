"""Review one copied PlayForge report. No device access or binary verification."""
import argparse
import hashlib
import json
import re
from pathlib import Path

PREFIX = 'PLAYFORGE_ANDROID_255_WINE_D3D11_VIRGL_'
BASE = 'PLAYFORGE_ANDROID_249_D3D11_SOFTWARE_OK'
STAGES = (
    'PF250C_DRM_MODULES_LOADED', 'PF250C_DRM_READY', 'PF250C_GLX_VIRGL_OK',
    'PF255B_FEATURE_10_1_CONFIRMED', 'PF250C_WINE_VIRGL_DRAW_OK',
    'PF254_WINE_RGBA_BEGIN', 'PF254_WINE_RGBA_END', 'PF254_WINE_GUEST_COMPLETE',
    'PLAYFORGE_VM_WINE_FIXED_TESTS_OK',
)


def failure_details(lines):
    # The 265 header repeats selected guest lines. Prefer it for short copies.
    details = [s.removeprefix('Diagnostic | ') for s in lines]
    missing = [s for s in lines if s.startswith('Missing markers:')]
    result = {}
    if len(missing) == 1:
        match = re.fullmatch(r'Missing markers: \[([A-Z0-9_, ]*)\]', missing[0])
        if match:
            result['reported_missing'] = match[1].split(', ') if match[1] else []
    pattern = re.compile(r'PF255_FEATURE_REQUEST=([a-f0-9]{4}) HRESULT=0x([a-f0-9]{8}) RETURNED=([a-f0-9]{4})', re.I)
    probes = {}
    for line in details:
        match = pattern.fullmatch(line)
        if match:
            level, hr, returned = (v.lower() for v in match.groups())
            probes.setdefault(level, set()).add((hr, returned))
    result['feature_probes'] = {}
    for level, observations in probes.items():
        if len(observations) != 1:
            status = 'CONFLICT'
        else:
            hr, returned = next(iter(observations))
            if int(hr, 16) >= 0x80000000:
                status = 'FAILED_0x' + hr
            else:
                status = 'CREATED' if returned == level else 'LEVEL_MISMATCH'
        result['feature_probes'][level] = status
    result['draw_errors'] = list(dict.fromkeys(
        s for s in details if s.startswith('PF249_FAILED ')))
    return result


def review(report):
    lines = [s.strip() for s in report.splitlines() if s.strip()]
    headers = [s for s in lines if s.startswith(PREFIX) or s == BASE or
               s.startswith('PLAYFORGE_ANDROID_254_WINE_D3D11_VIRGL_')]
    if len(headers) != 1:
        return {'status': 'UNKNOWN_OR_MIXED'}
    if headers[0] == BASE:
        return {'status': 'SOFTWARE_249_REPORTED', 'virgl': 'UNVERIFIED'}
    if headers[0].startswith(PREFIX + 'FAILED'):
        empty = 'RGBA SHA256: ' + hashlib.sha256(b'').hexdigest() in lines
        return {'status': 'FAILED_255_REPORTED',
                'empty_rgba_digest': empty,
                'diagnostics': [s for s in lines if s.startswith(
                    ('RGBA state:', 'Diagnostic | ', 'Missing markers:', 'Wine renderer:'))],
                'not_seen_in_excerpt': [s for s in STAGES if s not in lines],
                **failure_details(lines)}
    if headers[0] != PREFIX + 'OK':
        return {'status': 'UNSUPPORTED_REPORT'}

    issues = []
    def check(label, ok):
        if not ok:
            issues.append(label)

    for field, value in [('Process exit', '0'), ('Output complete', 'true'),
                         ('Stop reason', ''), ('Verified engine and guest assets', 'true'),
                         ('Original disk unchanged', 'true'), ('Ordered proof', 'true'),
                         ('Independent pixels OK', 'true; green=1352; reference mismatches=0')]:
        check(field, [s.split(':', 1)[1].strip() for s in lines
                      if s.startswith(field + ':')] == [value])
    check('runtime errors', not any(token in report for token in (
        'Kernel panic', 'PLAYFORGE_VM_WINE_FAILED', 'PF250C_MODULE_LOAD_FAILED')))
    check('GL limits', any(s.startswith('PF252A_ANDROID_GL_LIMITS ') for s in lines))
    check('stage sequence', [s for s in lines if s in STAGES] == list(STAGES))
    check('feature requests', sum(s.startswith('PF255_FEATURE_REQUEST=') for s in lines) == 6)
    adapters = [s for s in lines if s.startswith('PF249_D3D11_ADAPTER ')]
    check('FL10_1', len(adapters) == 1 and 'feature=a100' in adapters[0].split())
    for marker in ('PF251_ANDROID_QEMU_EGL_PIXEL_OK', 'PF251C_VIRGL_CALLBACK_INIT_RESULT=0'):
        check(marker, lines.count(marker) == 1)
    draw = 'PF249_D3D11_TRIANGLE_OK green_pixels=1352'
    start = lines.index(STAGES[2]) if STAGES[2] in lines else len(lines)
    check('VirGL triangle', lines[start:].count(draw) == 1)
    for name, prefix in [('host', 'PF251_ANDROID_QEMU_RENDERER='),
                         ('guest', 'OpenGL renderer string:'), ('Wine', 'GL_RENDERER:')]:
        if name == 'Wine':
            values = [s.split(prefix, 1)[1].strip().lower() for s in lines
                      if prefix in s and 'trace:d3d:' in s and not s.startswith('Wine renderer:')]
        else:
            values = [s[len(prefix):].strip().lower() for s in lines if s.startswith(prefix)]
        check(name, bool(values) and (name == 'Wine' or len(values) == 1) and all(
            'adreno' in v and not re.search('llvmpipe|softpipe|swrast', v)
            and (name == 'host' or re.match(r'^"?virgl\b', v)) for v in values))
    return {'status': 'INCOMPLETE_OR_CONFLICTING' if issues else 'CONSISTENT_255_REPORT',
            'issues': issues}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    result = review(parser.parse_args().log.read_text(encoding='utf-8-sig'))
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['status'] == 'CONSISTENT_255_REPORT' else 1)
