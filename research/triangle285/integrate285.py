"""Bit-packed transport for the binary-channel 64-frame control."""
from pathlib import Path
import gzip, hashlib, os, sys, zipfile

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import overlay, once, verify

proof = tmp/'proof285'
proof.mkdir()
with zipfile.ZipFile(tmp/'triangle285.zip') as z:
    assert sorted(z.namelist()) == ['control.packed', 'control.rgba', 'pf285.exe']
    packed = z.read('control.packed')
    assert len(packed) == 131072
    (proof/'control.packed').write_bytes(packed)
    control = z.read('control.rgba')
    assert control == (tmp/'proof279/control.rgba').read_bytes()
    assert len(control) == 1048576 and set(control) == {0,255}
    exe = z.read('pf285.exe')
(proof/'control.rgba').write_bytes(control)
(proof/'pf285.exe').write_bytes(exe)
verify(proof/'pf285.exe')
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
(assets/'winevirgl285').mkdir()
(assets/'winevirgl285/initramfs.bin').write_bytes(payload)
(proof/'initramfs.sha256').write_text(digest)
root = Path('android/app/src/main/kotlin/com/playforge/playforge')
for file in ('Binary285.kt','ReadAhead285.kt'):
    (root/file).write_bytes((tmp/'src285'/file).read_bytes())
src = once((root/'WineVirgl284.kt').read_text(), (tmp/'proof280/initramfs.sha256').read_text(), digest)
for prefix in ('WineVirgl','motion','ANDROID_'):
    src = src.replace(prefix+'284',prefix+'285')
for prefix in ('winevirgl','guest=', 'Guest', 'stages', 'valid','Binary'):
    src = src.replace(prefix+'280',prefix+'285')
src = src.replace('Binary279','Binary285').replace('binary279','binary285').replace('ReadAhead283','ReadAhead285')
src = once(src,'live273.decodedBytes == 1048576','live273.decodedBytes == 131072')
src = once(src,'"PACK","UNMAP","WRITE"', '"PACK","UNMAP","WRITE","ENCODE"')
src = src.replace('pack/unmap/write us=', 'pack/unmap/write/encode us=').replace(' copy us=', ' copy+expand us=')
assert all(k in src for k in ('Binary285.extract','live273.accepted == 64','trace283.complete()', 'deliveredBytes == 1048576','winevirgl285','ReadAhead285'))
(root/'WineVirgl285.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl284",',
            'val permitted = setOf("testWineVirgl285", "testWineVirgl284",')
i = text.index('                if (call.method == "testWineVirgl284") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('284','285')
assert 'WineVirgl285.run(' in dispatch and 'gaps285.size == 63' in dispatch and 'waits285.size == 64' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  state284.ValueNotifier<_Paint284?>? _frames284;')
j = ui.index('  _Frame271? _paint283;', i)
handler = ui[i:j].replace('284','285').replace('state285','state284').replace('_Paint285','_Paint284').replace('local285','local284')
assert '_count285 >= 64' in handler and '!frame.painted' in handler
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('284','285').replace('_Preview285','_Preview284').replace('local paint 285','packed bits 285').replace('تحديث المعاينة','نقل قنوات الألوان المضغوطة')
assert '_start285' in card and 'packed bits 285' in card
screen.write_text(ui[:i]+card+ui[i:])
