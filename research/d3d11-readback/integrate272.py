"""Integrate the pinned 32-draw FL9_3 control with Flutter paint acknowledgments."""
from pathlib import Path
import gzip
import hashlib
import os
import subprocess
import sys

TEMP = Path(os.environ['RUNNER_TEMP'])
HERE = Path(__file__).resolve().parent
import zipfile
sys.path.insert(0, str(TEMP/"src269"))
from integrate269 import once, verify


def kotlin(src, old, digest):
    src = once(src, old, digest)
    i = src.index('    // Only publish a frame')
    j = src.index('    private val nativePins', i)
    src = src[:i] + (HERE/'stream272.kt').read_text() + src[j:]
    for key in ('WineVirgl', 'winevirgl', 'PF', 'live', 'Stream'):
        src = src.replace(key+'270', key+'272')
    return (src.replace('it.startsWith("PF272_") || it.startsWith("PF269_")', 'it.startsWith("PF272_")')
            .replace('PF269_', 'PF272_').replace('ANDROID_270_LIVE', 'ANDROID_272_PAINT')
            .replace('end - begin <= 2302', 'end - begin <= 9202')
            .replace('raw.size != 131072', 'raw.size != 524288')
            .replace('shifts.indices.map', '(0 until 32).map')
            .replace('shifts[frame]', 'shifts[frame % shifts.size]')
            .replace('accepted == 8', 'accepted == 32').replace('mismatches.size == 8', 'mismatches.size == 32')
            .replace('/8;', '/32;').replace('8 offscreen', '32 offscreen').replace('motion269', 'motion272'))


def integrate(old, digest):
    root = Path('android/app/src/main/kotlin/com/playforge/playforge')
    (root/'WineVirgl272.kt').write_text(kotlin((root/'WineVirgl270.kt').read_text(), old, digest))
    activity = root/'MainActivity.kt'
    key = 'val permitted = setOf("testWineVirgl271",'
    text = once(activity.read_text(), key, 'val permitted = setOf("testWineVirgl272", "testWineVirgl271",')
    start = text.index('                if (call.method == "testWineVirgl271") {')
    end = text.index('\n                }\n', text.index('return@setMethodCallHandler', start)) + 19
    dispatch = (text[start:end].replace('271','272').replace('WineVirgl270.run','WineVirgl272.run')
                .replace('motion269','motion272').replace('waits272.size == 8','waits272.size == 32')
                .replace('/8;', '/32;').replace('270_LIVE_FAILED','272_PAINT_FAILED'))
    dispatch = once(dispatch, 'val waits272 =', '''val times272 = java.util.concurrent.CopyOnWriteArrayList<Long>()
                            val waits272 =''')
    dispatch = once(dispatch, 'if (painted) waits272.add', '''if (painted) times272.add(System.nanoTime())
                                        if (painted) waits272.add''')
    dispatch = once(dispatch, 'val ok272 =', '''val gaps272 = times272.zipWithNext { a, b -> (b - a) / 1000 }
                            val ok272 = gaps272.size == 31 &&''')
    dispatch = once(dispatch, 'append("Draw callbacks', r'''append("Paint ACK gaps us=$gaps272 median=${gaps272.sorted().getOrNull(gaps272.size/2)} max=${gaps272.maxOrNull()}\n")
                                append("Draw callbacks''')
    activity.write_text(text[:start] + dispatch + '\n' + text[start:])
    screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
    ui = screen.read_text()
    handler = (TEMP/'src271/paint271.dart').read_text().replace('271','272').replace('ui272','ui271')
    handler = handler.replace('_Frame272','_Frame271').replace('_count272 >= 8','_count272 >= 32')
    key = '  String? _x11Operation;'
    ui = once(ui,key,key+'\n'+handler)
    key = '_quickEnginePanel(),'
    i = ui.index(key)+len(key)
    card = ui[i:ui.index('          ])),',i)+14]
    card = (card.replace('271','272').replace('الثمانية','الـ32').replace('eight frames','32 frames')
            .replace('clamp(1, 8)} / 8','clamp(1, 32)} / 32'))
    ui = once(ui,key,key+card)
    ui = once(ui,'widget.frames.length != 8 ||','(widget.frames.length != 8 && widget.frames.length != 32) ||')
    ui = once(ui,'end: 8.0)','end: widget.frames.length.toDouble())')
    ui = once(ui,'duration: const Duration(milliseconds: 2400),\n        builder: (context, value, child)',
              'duration: Duration(milliseconds: widget.frames.length == 32 ? 4800 : 2400),\n        builder: (context, value, child)')
    ui = once(ui,'value.floor().clamp(0, 7)','value.floor().clamp(0, widget.frames.length - 1)')
    screen.write_text(once(ui,'${index + 1} / 8','${index + 1} / ${widget.frames.length}'))


def overlay(script, probe):
    # Linux newc, regular files only. Reuse the directories created by 255C.
    data = bytearray()
    for ino, (name, mode, content) in enumerate((
            ('pf-overlay/init-gui', 0o100755, script),
            ('pf-overlay/pf250c/pf272.exe', 0o100644, probe),
            ('TRAILER!!!', 0, b'')), 1):
        fields = (ino, mode, 0, 0, 1, 0, len(content), 0, 0, 0, 0, len(name)+1, 0)
        data.extend(('070701' + ''.join(f'{x:08x}' for x in fields) + name).encode() + b'\0')
        data.extend(bytes(-len(data) % 4))
        data.extend(content)
        data.extend(bytes(-len(data) % 4))
    data.extend(bytes(-len(data) % 512))
    return gzip.compress(bytes(data), mtime=0)

def main():
    temp = Path(os.environ['RUNNER_TEMP'])
    dest = temp/'proof272'
    dest.mkdir()
    archive = temp/'triangle272.zip'
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == '6d1fe25d7ce19cdc646bec0529ec64afb00354e90b031ab602933afbbae038e4'
    with zipfile.ZipFile(archive) as z:
        assert sorted(z.namelist()) == ['control.rgba','pf272.exe']
        exe = z.read('pf272.exe')
        reference = z.read('control.rgba')
    assert len(reference) == 524288
    assert hashlib.sha256(reference).hexdigest() == '70950847ff872835fda57a59fc5163b53d69eb9c645a002d76451a13c3477d30'
    assert reference[:16384] == (temp/'winevirgl255/portable/249-d3d11-rgba.bin').read_bytes()
    (dest/'control.rgba').write_bytes(reference)
    (dest/'pf272.exe').write_bytes(exe)
    verify(dest/'pf272.exe')
    proof = TEMP/'proof270'
    script = (proof/'init-gui').read_bytes().replace(b'pf269.exe',b'pf272.exe').replace(b'PF269_',b'PF272_').replace(b'PF270_',b'PF272_')
    subprocess.run(['sh','-n'], input=script, check=True)
    assets = Path('android/app/src/main/assets/diagnostic')
    boot = (assets/'winevirgl255/initramfs.bin').read_bytes()
    assert hashlib.sha256(boot).hexdigest() == '39cfc0005589ead3c04a438525152b06067ee0dcf178053a4e74d30ec2c21c1e'
    extra = overlay(script, exe)
    assert script in gzip.decompress(extra)
    payload = boot + extra
    digest = hashlib.sha256(payload).hexdigest()
    folder = assets/'winevirgl272'
    folder.mkdir()
    (folder/'initramfs.bin').write_bytes(payload)
    (dest/'init-gui').write_bytes(script)
    (dest/'initramfs.sha256').write_text(digest)
    integrate((proof/'initramfs.sha256').read_text(), digest)
    print('PF272_STREAM_INTEGRATED', digest)


if __name__ == '__main__':
    main()
