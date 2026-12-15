"""Keep the 279 binary protocol and 64-frame workload. Change staging depth only."""
from pathlib import Path
import gzip, hashlib, os, sys, zipfile

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import overlay, once, verify

proof = tmp/'proof280'
proof.mkdir()
with zipfile.ZipFile(tmp/'triangle280.zip') as z:
    assert sorted(z.namelist()) == ['control.rgba', 'pf280.exe']
    control = z.read('control.rgba')
    assert control == (tmp/'proof279/control.rgba').read_bytes()
    assert len(control) == 1048576 and set(control) == {0,255}
    exe = z.read('pf280.exe')
(proof/'control.rgba').write_bytes(control)
(proof/'pf280.exe').write_bytes(exe)
verify(proof/'pf280.exe')
script = (tmp/'proof279/init-gui').read_bytes()
(proof/'init-gui').write_bytes(script)
assets = Path('android/app/src/main/assets/diagnostic')
boot = (assets/'winevirgl255/initramfs.bin').read_bytes()
assert hashlib.sha256(boot).hexdigest() == '39cfc0005589ead3c04a438525152b06067ee0dcf178053a4e74d30ec2c21c1e'
extra = overlay(script, exe)
assert script in gzip.decompress(extra) and exe in gzip.decompress(extra)
payload = boot + extra
digest = hashlib.sha256(payload).hexdigest()
(assets/'winevirgl280').mkdir()
(assets/'winevirgl280/initramfs.bin').write_bytes(payload)
(proof/'initramfs.sha256').write_text(digest)
root = Path('android/app/src/main/kotlin/com/playforge/playforge')
src = once((root/'WineVirgl279.kt').read_text(), (tmp/'proof279/initramfs.sha256').read_text(), digest)
for prefix in ('WineVirgl','motion','ANDROID_', 'winevirgl', 'guest=', 'Guest', 'stages', 'valid'):
    src = src.replace(prefix+'279',prefix+'280')
assert 'Binary279.extract' in src and 'live273.accepted == 64' in src
src = once(src, 'Binary279 bytes=', 'Binary280 protocol=Binary279 bytes=')
(root/'WineVirgl280.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl279",',
            'val permitted = setOf("testWineVirgl280", "testWineVirgl279",')
i = text.index('                if (call.method == "testWineVirgl279") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('279','280').replace('Triple280', 'Double280')
assert 'WineVirgl280.run(' in dispatch and 'gaps280.size == 63' in dispatch and 'waits280.size == 64' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  _Frame271? _paint279;')
j = ui.index('  _Frame271? _paint278;', i)
handler = ui[i:j].replace('279','280')
assert '_count280 >= 64' in handler
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('279','280').replace('triple buffer 280','double buffer 280').replace('التخزين الثلاثي','التخزين المزدوج')
assert '_start280' in card and 'double buffer 280' in card
screen.write_text(ui[:i] + card + ui[i:])
print('280 double buffer: 64 frames identical to 279 WARP reference')
