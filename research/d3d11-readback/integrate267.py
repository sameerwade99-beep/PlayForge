"""Build an isolated, pinned FL9_3 guest from the verified 255C bootstrap."""
import gzip
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

from build_probe import SOURCE, build, verify


def once(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)


def guest_script(original):
    start = original.index('install -o 1000 -g 1000 -m 644 /pf-7zip/pf249.exe /home/pfprobe/pf250c/pf249.exe')
    end = original.index('run_wine /usr/bin/env DISPLAY=:98 /github/home/wine-wow64/bin/wineserver -w', start)
    assert '--draw-10-1' in original[start:end]
    script = original[:start] + (SOURCE / 'guest267.sh').read_text() + original[end:]
    script = once(script, 'echo PF250C_WINE_VIRGL_DRAW_OK', 'echo PF267_TRANSFER_READY')
    script = once(script, '/home/pfprobe/pf250c/d3d11-rgba.bin', '/home/pfprobe/pf250c/pf267.bin')
    script = script.replace('PF254_WINE_RGBA_', 'PF267_RGBA_')
    return once(script, 'PF254_WINE_GUEST_COMPLETE', 'PF267_GUEST_COMPLETE')


def overlay(script, probe):
    # Linux newc, regular files only. Reuse the directories created by 255C.
    data = bytearray()
    for ino, (name, mode, content) in enumerate((
            ('pf-overlay/init-gui', 0o100755, script),
            ('pf-overlay/pf250c/pf267.exe', 0o100644, probe),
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
    src = src[:start] + (SOURCE/'verify267.kt').read_text() + src[end:]
    src = once(src, base, digest).replace('WineVirgl255', 'WineVirgl267').replace('winevirgl255-', 'winevirgl267-')
    src = once(src, 'assets.open("diagnostic/winevirgl255/$assetName")',
               'val folder = if (name == "initramfs.gz") "winevirgl267" else "winevirgl255"\n'
               '                assets.open("diagnostic/$folder/$assetName")')
    (root/'WineVirgl267.kt').write_text(src)
    main = root/'MainActivity.kt'
    text = once(main.read_text(), 'val permitted = setOf("stageWine264Data",',
                'val permitted = setOf("testWineVirgl267", "stageWine264Data",')
    start = text.index('                if (call.method == "testWineVirgl255") {')
    end = text.index('\n                }\n', text.index('return@setMethodCallHandler', start)) + 19
    dispatch = text[start:end].replace('WineVirgl255', 'WineVirgl267').replace('255_WINE_D3D11_VIRGL','267_FL93')
    main.write_text(text[:start] + dispatch + '\n' + text[start:])
    screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
    anchor = '_quickEnginePanel(),'
    screen.write_text(once(screen.read_text(), anchor, anchor + """
          Card(child: ListTile(
            leading: const Icon(Icons.palette),
            title: Text(t('اختبار ألوان VirGL 267 (FL9_3)', 'VirGL color test 267 (FL9_3)')),
            subtitle: Text(t('ثلاثة ألوان دون اتصال، 10 GiB مساحة و6 GiB ذاكرة متاحة',
                'Offline RGB readback, 10 GiB disk and 6 GiB available RAM')),
            onTap: _busy ? null : () => _x11('testWineVirgl267'),
          )),"""))


def main():
    temp = Path(os.environ['RUNNER_TEMP'])
    dest = temp/'proof267'
    dest.mkdir()
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        first, second = (build(Path(d), True, True) for d in (a, b))
        verify(first)
        exe = first.read_bytes()
        assert exe == second.read_bytes()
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
    folder = Path('android/app/src/main/assets/diagnostic/winevirgl267')
    folder.mkdir()
    (folder/'initramfs.bin').write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    (dest/'initramfs.sha256').write_text(digest)
    integrate(digest, base)
    print('PF267_BUILD_OK', digest, hashlib.sha256(exe).hexdigest())


if __name__ == '__main__':
    main()
