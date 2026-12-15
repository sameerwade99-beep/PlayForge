"""Build an isolated, pinned FL9_3 guest from the verified 255C bootstrap."""
import gzip
import hashlib
import os
from pathlib import Path
import subprocess
import zipfile

from build_probe import SOURCE, verify


def once(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)


def guest_script(original):
    start = original.index('install -o 1000 -g 1000 -m 644 /pf-7zip/pf249.exe /home/pfprobe/pf250c/pf249.exe')
    end = original.index('run_wine /usr/bin/env DISPLAY=:98 /github/home/wine-wow64/bin/wineserver -w', start)
    assert '--draw-10-1' in original[start:end]
    script = original[:start] + (SOURCE / 'guest268.sh').read_text() + original[end:]
    script = once(script, 'echo PF250C_WINE_VIRGL_DRAW_OK', 'echo PF268_TRANSFER_READY')
    script = once(script, '/home/pfprobe/pf250c/d3d11-rgba.bin', '/home/pfprobe/pf250c/pf268.bin')
    script = script.replace('PF254_WINE_RGBA_', 'PF268_RGBA_')
    return once(script, 'PF254_WINE_GUEST_COMPLETE', 'PF268_GUEST_COMPLETE')


def overlay(script, probe):
    # Linux newc, regular files only. Reuse the directories created by 255C.
    data = bytearray()
    for ino, (name, mode, content) in enumerate((
            ('pf-overlay/init-gui', 0o100755, script),
            ('pf-overlay/pf250c/pf268.exe', 0o100644, probe),
            ('TRAILER!!!', 0, b'')), 1):
        fields = (ino, mode, 0, 0, 1, 0, len(content), 0, 0, 0, 0, len(name)+1, 0)
        data.extend(('070701' + ''.join(f'{x:08x}' for x in fields) + name).encode() + b'\0')
        data.extend(bytes(-len(data) % 4))
        data.extend(content)
        data.extend(bytes(-len(data) % 4))
    data.extend(bytes(-len(data) % 512))
    return gzip.compress(bytes(data), mtime=0)


def integrate(digest, base):
    root = Path('android/app/src/main/kotlin/com/playforge/playforge')
    src = (root/'WineVirgl255.kt').read_text()
    start = src.index('            val begin = lines.indexOf("PF254_WINE_RGBA_BEGIN")')
    end = src.index('        } finally {\n            child?', start)
    src = src[:start] + (SOURCE/'verify268.kt').read_text() + src[end:]
    src = once(src, base, digest).replace('WineVirgl255', 'WineVirgl268').replace('winevirgl255-', 'winevirgl268-')
    src = once(src, 'assets.open("diagnostic/winevirgl255/$assetName")',
               'val folder = if (name == "initramfs.gz") "winevirgl268" else "winevirgl255"\n'
               '                assets.open("diagnostic/$folder/$assetName")')
    (root/'WineVirgl268.kt').write_text(src)
    main = root/'MainActivity.kt'
    text = once(main.read_text(), 'val permitted = setOf("testWineVirgl267",',
                'val permitted = setOf("testWineVirgl268", "testWineVirgl267",')
    start = text.index('                if (call.method == "testWineVirgl255") {')
    end = text.index('\n                }\n', text.index('return@setMethodCallHandler', start)) + 19
    dispatch = text[start:end].replace('WineVirgl255', 'WineVirgl268').replace('255_WINE_D3D11_VIRGL','268_FL93')
    main.write_text(text[:start] + dispatch + '\n' + text[start:])
    screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
    anchor = '_quickEnginePanel(),'
    screen.write_text(once(screen.read_text(), anchor, anchor + """
          Card(child: ListTile(
            leading: const Icon(Icons.change_history),
            title: Text(t('اختبار مثلث VirGL 268 (FL9_3)', 'VirGL triangle test 268 (FL9_3)')),
            subtitle: Text(t('رسم مثلث دون اتصال، 10 GiB مساحة و6 GiB ذاكرة متاحة',
                'Offline triangle readback, 10 GiB disk and 6 GiB available RAM')),
            onTap: _busy ? null : () => _x11('testWineVirgl268'),
          )),"""))


def main():
    temp = Path(os.environ['RUNNER_TEMP'])
    dest = temp/'proof268'
    dest.mkdir()
    archive = temp/'triangle268.zip'
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == '3524edcceedb01a0a3c69d76bd4e14d2a269f5c0e453be73770d42cdf4856060'
    with zipfile.ZipFile(archive) as z:
        assert sorted(z.namelist()) == ['control.rgba','pf268.exe']
        exe = z.read('pf268.exe')
        reference = z.read('control.rgba')
    assert len(reference) == 16384
    assert hashlib.sha256(reference).hexdigest() == '1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634'
    assert reference == (temp/'winevirgl255/portable/249-d3d11-rgba.bin').read_bytes()
    (dest/'control.rgba').write_bytes(reference)
    (dest/'pf268.exe').write_bytes(exe)
    verify(dest/'pf268.exe')
    portable = temp/'winevirgl255/portable'
    boot = (portable/'gui187-bootstrap.cpio.gz').read_bytes()
    base = hashlib.sha256(boot).hexdigest()
    assert base == '39cfc0005589ead3c04a438525152b06067ee0dcf178053a4e74d30ec2c21c1e'
    original = (portable/'init-gui').read_bytes()
    assert original in gzip.decompress(boot)
    script = guest_script(original.decode()).encode()
    subprocess.run(['sh','-n'], input=script, check=True)
    (dest/'init-gui').write_bytes(script)
    extra = overlay(script, exe)
    (dest/'overlay.gz').write_bytes(extra)
    payload = boot + extra
    folder = Path('android/app/src/main/assets/diagnostic/winevirgl268')
    folder.mkdir()
    (folder/'initramfs.bin').write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    (dest/'initramfs.sha256').write_text(digest)
    integrate(digest, base)
    print('PF268_BUILD_OK', digest, hashlib.sha256(exe).hexdigest())


if __name__ == '__main__':
    main()
