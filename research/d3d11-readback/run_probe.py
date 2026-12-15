"""Run a standalone Windows graphics probe using an installed Wine executable."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from verify_runtime import verify


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fl93', action='store_true')
    p.add_argument('--wine', default='wine')
    p.add_argument('--timeout', type=int, default=90, choices=range(1, 601), metavar='1..600')
    args = p.parse_args()
    folder = Path(__file__).resolve().parent / 'build'
    if args.fl93:
        folder /= 'fl93'
    folder.mkdir(parents=True, exist_ok=True)
    exe = folder / 'PlayForge-D3D11-Probe.exe'
    runtime = shutil.which(args.wine)
    report = {'runtime': 'NOT_RUN', 'android_apk': 'NOT_BUILT'}
    code = 4
    if not runtime or not exe.is_file():
        report['reason'] = 'WINE_NOT_AVAILABLE' if not runtime else 'PROBE_NOT_BUILT'
    else:
        try:
            result = subprocess.run([runtime, str(exe)], capture_output=True, timeout=args.timeout, check=False)
            (folder / 'runtime-stdout.txt').write_bytes(result.stdout)
            (folder / 'runtime-stderr.txt').write_bytes(result.stderr)
            report.update(runtime='EXECUTED', process_exit_code=result.returncode)
            report.update(verify(result.stdout.decode('utf-8'), result.returncode,
                                 result.stderr.decode('utf-8', errors='replace'), fl93=args.fl93))
            code = result.returncode
        except subprocess.TimeoutExpired as e:
            (folder / 'runtime-stdout.txt').write_bytes(e.stdout or b'')
            (folder / 'runtime-stderr.txt').write_bytes(e.stderr or b'')
            report.update(runtime='TIMEOUT', reason='TIME_LIMIT')
        except (OSError, ValueError) as e:
            report['reason'] = str(e)
    (folder / 'runtime-report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
