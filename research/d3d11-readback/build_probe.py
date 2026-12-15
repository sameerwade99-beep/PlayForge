#!/usr/bin/env python3
"""Build the standalone D3D11 probe twice and check the Windows PE imports.
No Android changes. Build success is not a runtime graphics result.
"""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

SOURCE = Path(__file__).resolve().parent
FILES = ('pf_d3d11_probe.c', 'kernel32.def', 'd3d11.def')
EXE = 'PlayForge-D3D11-Probe.exe'

def run(*args, cwd=None):
    return subprocess.check_output(args, cwd=cwd, text=True, stderr=subprocess.STDOUT)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def build(folder, fl93=False, android=False):
    for name in FILES:
        shutil.copyfile(SOURCE / name, folder / name)
    for dll in ('kernel32', 'd3d11'):
        run('lld-link', '/lib', '/def:' + dll + '.def', '/machine:x64', '/out:' + dll + '.lib', cwd=folder)
    run('clang', *(['-DPF_ANDROID267'] if android else []), *(['-DPF_FL93'] if fl93 else []), '--target=x86_64-pc-windows-msvc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-ffreestanding', '-fno-stack-protector', '-c', FILES[0], '-o', 'probe.obj', cwd=folder)
    run('lld-link', '/entry:mainCRTStartup', '/subsystem:console', '/machine:x64', '/nodefaultlib', '/Brepro', '/out:' + EXE, 'probe.obj', 'kernel32.lib', 'd3d11.lib', cwd=folder)
    return folder / EXE

def verify(exe):
    info = run('objdump', '-f', '-p', str(exe))
    if 'pei-x86-64' not in info or not re.search(r'Magic\s+020b', info) or not re.search(r'Subsystem\s+00000003', info):
        raise RuntimeError('Expected x64 PE32+ console application')
    dlls = {m.lower() for m in re.findall(r'DLL Name:\s*(\S+)', info)}
    if dlls != {'kernel32.dll', 'd3d11.dll'}:
        raise RuntimeError(f'Unexpected imports: {dlls}')
    for symbol in ('ExitProcess', 'GetStdHandle', 'WriteFile', 'D3D11CreateDevice'):
        if not re.search(r'\b' + symbol + r'\b', info):
            raise RuntimeError('Missing expected import: ' + symbol)
    return sorted(dlls)

def build_pair(fl93):
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        first, second = build(Path(a), fl93), build(Path(b), fl93)
        imports = verify(first)
        verify(second)
        if first.read_bytes() != second.read_bytes():
            raise RuntimeError('Reproducibility check failed')
        output = SOURCE / 'build'
        if fl93:
            output /= 'fl93'
        output.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(first, output / EXE)
        report = {'profile': 'FL93' if fl93 else 'FL10_PLUS', 'build': 'PASS', 'reproducible': True, 'architecture': 'x86_64', 'imports': imports, 'sha256': digest(first), 'source_sha256': {n: digest(SOURCE / n) for n in FILES}, 'runtime': 'NOT_RUN', 'android_apk': 'NOT_BUILT'}
        (output / 'build-report.json').write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps(report, indent=2))

if __name__ == '__main__':
    build_pair(False)
    build_pair(True)
