from pathlib import Path
import gzip, hashlib, os, sys, zipfile

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import overlay, once, verify

root = Path('android/app/src/main/kotlin/com/playforge/playforge')
for name in ('Trace299.kt','ReadAhead299.kt'):
    (root/name).write_bytes((tmp/'src299'/name).read_bytes())
src = (root/'WineVirgl298.kt').read_text()
for prefix in ('WineVirgl','motion','ANDROID_'):
    src = src.replace(prefix+'298',prefix+'299')
src = once(src,'Trace296()', 'Trace299()')
src = once(src,'ReadAhead296(', 'ReadAhead299(')
src = once(src, (tmp/'proof298/initramfs.sha256').read_text(), (tmp/'proof296/initramfs.sha256').read_text())
for prefix in ('winevirgl','guest=', 'Guest', 'stages', 'valid'):
    src = src.replace(prefix+'298',prefix+'296')
assert all(k in src for k in ('Binary285.extract','Binary290(', 'live273.accepted == 64','trace283.complete()', 'deliveredBytes == 1048576','winevirgl296','trace283.summary()'))
(root/'WineVirgl299.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl298",',
            'val permitted = setOf("testWineVirgl299", "testWineVirgl298",')
i = text.index('                if (call.method == "testWineVirgl298") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('298','299')
assert 'WineVirgl299.run(' in dispatch and 'gaps299.size == 63' in dispatch and 'waits299.size == 64' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  state284.ValueNotifier<_Paint284?>? _frames298;')
j = ui.index('  state284.ValueNotifier<_Paint284?>? _frames297;', i)
handler = ui[i:j].replace('298','299')
assert '_count299 >= 64' in handler and '!frame.painted' in handler
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('298','299').replace('10 ms split 299','8 ms trend 299').replace('فاصل 10 مللي ثانية','تتبع الانتظار 8 مللي ثانية')
assert '_start299' in card and '8 ms trend 299' in card
screen.write_text(ui[:i]+card+ui[i:])
