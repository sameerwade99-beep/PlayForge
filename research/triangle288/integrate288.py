"""Bit-packed transport for the binary-channel 64-frame control."""
from pathlib import Path
import gzip, hashlib, os, sys, zipfile

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import overlay, once, verify

proof = tmp/'proof288'
proof.mkdir()
with zipfile.ZipFile(tmp/'triangle288.zip') as z:
    assert sorted(z.namelist()) == ['control.packed', 'control.rgba', 'pf288.exe']
    packed = z.read('control.packed')
    assert len(packed) == 131072
    (proof/'control.packed').write_bytes(packed)
    assert packed == (tmp/'proof285/control.packed').read_bytes()
    control = z.read('control.rgba')
    assert control == (tmp/'proof279/control.rgba').read_bytes()
    assert len(control) == 1048576 and set(control) == {0,255}
    exe = z.read('pf288.exe')
(proof/'control.rgba').write_bytes(control)
(proof/'pf288.exe').write_bytes(exe)
verify(proof/'pf288.exe')
script = (tmp/'proof279/init-gui').read_bytes()
assert script.count(b'PF279_BIN:') == script.count(b':END279') == 1
script = script.replace(b'PF279_BIN:',b'PF285_BIN:').replace(b':END279',b':END285')
(proof/'init-gui').write_bytes(script)
assets = Path('android/app/src/main/assets/diagnostic')
boot = (assets/'winevirgl255/initramfs.bin').read_bytes()
assert hashlib.sha256(boot).hexdigest() == '39cfc0005589ead3c04a438525152b06067ee0dcf178053a4e74d30ec2c21c1e'
extra = overlay(script, exe)
assert script in gzip.decompress(extra) and exe in gzip.decompress(extra)
payload = boot + extra
digest = hashlib.sha256(payload).hexdigest()
(assets/'winevirgl288').mkdir()
(assets/'winevirgl288/initramfs.bin').write_bytes(payload)
(proof/'initramfs.sha256').write_text(digest)
root = Path('android/app/src/main/kotlin/com/playforge/playforge')
src = once((root/'WineVirgl285.kt').read_text(), (tmp/'proof285/initramfs.sha256').read_text(), digest)
for prefix in ('WineVirgl','motion','ANDROID_', 'winevirgl','guest=', 'Guest', 'stages', 'valid'):
    src = src.replace(prefix+'285',prefix+'288')
src = once(src, '"WRITE","ENCODE"', '"WRITE","ENCODE","PACE"')
src = once(src, 'write/encode us=', 'write/encode/pace us=')
assert all(k in src for k in ('Binary285.extract','live273.accepted == 64','trace283.complete()', 'deliveredBytes == 1048576','winevirgl288','ReadAhead285'))
(root/'WineVirgl288.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl287",',
            'val permitted = setOf("testWineVirgl288", "testWineVirgl287",')
i = text.index('                if (call.method == "testWineVirgl287") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('287','288')
assert 'WineVirgl288.run(' in dispatch and 'gaps288.size == 63' in dispatch and 'waits288.size == 64' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  state284.ValueNotifier<_Paint284?>? _frames287;')
j = ui.index('  state284.ValueNotifier<_Paint284?>? _frames286;', i)
handler = ui[i:j].replace('287','288')
assert '_count288 >= 64' in handler and '!frame.painted' in handler
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('287','288').replace('paired readback 288','paced pairs 288').replace('قراءة إطارين معًا','تنظيم توقيت أزواج الإطارات')
assert '_start288' in card and 'paced pairs 288' in card
screen.write_text(ui[:i]+card+ui[i:])
