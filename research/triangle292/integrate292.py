"""Bit-packed transport for the binary-channel 64-frame control."""
from pathlib import Path
import gzip, hashlib, os, sys, zipfile

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import overlay, once, verify

proof = tmp/'proof292'
proof.mkdir()
with zipfile.ZipFile(tmp/'triangle292.zip') as z:
    assert sorted(z.namelist()) == ['control.packed', 'control.rgba', 'pf292.exe']
    packed = z.read('control.packed')
    assert len(packed) == 131072
    (proof/'control.packed').write_bytes(packed)
    assert packed == (tmp/'proof285/control.packed').read_bytes()
    control = z.read('control.rgba')
    assert control == (tmp/'proof279/control.rgba').read_bytes()
    assert len(control) == 1048576 and set(control) == {0,255}
    exe = z.read('pf292.exe')
(proof/'control.rgba').write_bytes(control)
(proof/'pf292.exe').write_bytes(exe)
verify(proof/'pf292.exe')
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
(assets/'winevirgl292').mkdir()
(assets/'winevirgl292/initramfs.bin').write_bytes(payload)
(proof/'initramfs.sha256').write_text(digest)
root = Path('android/app/src/main/kotlin/com/playforge/playforge')
src = once((root/'WineVirgl291.kt').read_text(), (tmp/'proof288/initramfs.sha256').read_text(), digest)
for prefix in ('WineVirgl','motion','ANDROID_'):
    src = src.replace(prefix+'291',prefix+'292')
for prefix in ('winevirgl','guest=', 'Guest', 'stages', 'valid'):
    src = src.replace(prefix+'288',prefix+'292')
assert all(k in src for k in ('Binary285.extract','Binary290(', 'live273.accepted == 64','trace283.complete()', 'deliveredBytes == 1048576','winevirgl292','Trace291()', 'ReadAhead291('))
(root/'WineVirgl292.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl291",',
            'val permitted = setOf("testWineVirgl292", "testWineVirgl291",')
i = text.index('                if (call.method == "testWineVirgl291") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('291','292')
assert 'WineVirgl292.run(' in dispatch and 'gaps292.size == 63' in dispatch and 'waits292.size == 64' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  state284.ValueNotifier<_Paint284?>? _frames291;')
j = ui.index('  state284.ValueNotifier<_Paint284?>? _frames290;', i)
handler = ui[i:j].replace('291','292')
assert '_count292 >= 64' in handler and '!frame.painted' in handler
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('291','292').replace('pair latency 292','40 ms pairs 292').replace('زمن انتظار الإطارين','كل إطارين في 40 مللي ثانية')
assert '_start292' in card and '40 ms pairs 292' in card
screen.write_text(ui[:i]+card+ui[i:])
