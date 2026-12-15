from pathlib import Path
import subprocess, os, sys, hashlib, zipfile, gzip

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import overlay, once, verify

proof = tmp/'proof277'
proof.mkdir()
with zipfile.ZipFile(tmp/'triangle277.zip') as z:
    assert sorted(z.namelist()) == ['control.rgba', 'pf277.exe']
    assert z.read('control.rgba') == (tmp/'proof272/control.rgba').read_bytes()
    exe = z.read('pf277.exe')
(proof/'pf277.exe').write_bytes(exe)
verify(proof/'pf277.exe')
assets = Path('android/app/src/main/assets/diagnostic')
boot = (assets/'winevirgl255/initramfs.bin').read_bytes()
assert hashlib.sha256(boot).hexdigest() == '39cfc0005589ead3c04a438525152b06067ee0dcf178053a4e74d30ec2c21c1e'
# Preserve the exact RGBA payload and markers. Measure only the encoder child in a fresh shell.
script = (tmp/'proof272/init-gui').read_bytes()
old = b') | base64 -w 76\n  echo PF272_RGBA_END'
assert script.count(old) == 1
script = script.replace(old, b") | sh -c 'base64 -w 76 && echo PF272_RGBA_END && times'")
subprocess.run(['sh','-n'], input=script, check=True)
(proof/'init-gui').write_bytes(script)
extra = overlay(script, exe)
assert script in gzip.decompress(extra) and exe in gzip.decompress(extra)
payload = boot + extra
digest = hashlib.sha256(payload).hexdigest()
(assets/'winevirgl277').mkdir()
(assets/'winevirgl277/initramfs.bin').write_bytes(payload)
(proof/'initramfs.sha256').write_text(digest)
root = Path('android/app/src/main/kotlin/com/playforge/playforge')
src = once((root/'WineVirgl276.kt').read_text(), (tmp/'proof276/initramfs.sha256').read_text(), digest)
for prefix in ('WineVirgl','motion','ANDROID_', 'winevirgl', 'guest=', 'Guest', 'stages', 'valid'):
    src = src.replace(prefix+'276',prefix+'277')
src = once(src, 'var decodeNs = 0L', '''var base64Ns = 0L
            private set
        var decodeNs = 0L''')
src = once(src, 'encoded.delete(0, chars)', '''base64Ns += System.nanoTime() - start
            encoded.delete(0, chars)''')
src = once(src, 'val host = lines.filter', '''val encoderCpu = lines.getOrNull(end + 2)?.takeIf {
                end >= 0 && it.length <= 64 && it.count { c -> c == 's' } == 2
            } ?: "unavailable"
            val host = lines.filter''')
src = once(src, '"MAP","WRITE"', '"MAP","PACK","UNMAP","WRITE"')
src = once(src, 'draw/copy/map/write+unmap', 'draw/copy/map/pack/unmap/write')
src = once(src, 'append("Guest clear', r'''append("Base64 CPU user/sys=$encoderCpu; Android Base64 decode us=${live273.base64Ns/1000}\n")
                append("Guest clear''')
(root/'WineVirgl277.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl276",',
            'val permitted = setOf("testWineVirgl277", "testWineVirgl276",')
i = text.index('                if (call.method == "testWineVirgl276") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('276','277')
assert 'WineVirgl277.run(' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  _Frame271? _paint276;')
j = ui.index('  _Frame271? _paint274;', i)
handler = ui[i:j].replace('276','277').replace('_decode277','_decode274')
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('276','277').replace('double buffer 277','packed RGBA 277').replace('قياس توقيت RGBA عبر VirGL 277','نقل إطار RGBA دفعة واحدة عبر VirGL 277')
assert '_start277' in card
screen.write_text(ui[:i] + card + ui[i:])
