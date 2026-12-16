from pathlib import Path
import gzip, hashlib, os, sys, zipfile

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import overlay, once, verify

root = Path('android/app/src/main/kotlin/com/playforge/playforge')
for name in ('Trace300.kt','ReadAhead300.kt'):
    (root/name).write_bytes((tmp/'src300'/name).read_bytes())
src = (root/'WineVirgl299.kt').read_text()
for prefix in ('WineVirgl','motion','ANDROID_'):
    src = src.replace(prefix+'299',prefix+'300')
src = once(src,'Trace299()', 'Trace300()')
src = once(src,'ReadAhead299(', 'ReadAhead300(')
assert (tmp/'proof296/initramfs.sha256').read_text() in src
assert all(k in src for k in ('Binary285.extract','Binary290(', 'live273.accepted == 64','trace283.complete()', 'deliveredBytes == 1048576','winevirgl296','trace283.summary()'))
(root/'WineVirgl300.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl299",',
            'val permitted = setOf("testWineVirgl300", "testWineVirgl299",')
i = text.index('                if (call.method == "testWineVirgl299") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('299','300')
assert 'WineVirgl300.run(' in dispatch and 'gaps300.size == 63' in dispatch and 'waits300.size == 64' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  state284.ValueNotifier<_Paint284?>? _frames299;')
j = ui.index('  state284.ValueNotifier<_Paint284?>? _frames298;', i)
handler = ui[i:j].replace('299','300')
assert '_count300 >= 64' in handler and '!frame.painted' in handler
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('299','300').replace('8 ms trend 300','gap windows 300').replace('تتبع الانتظار 8 مللي ثانية','الانتظار قبل الفجوة وبعدها')
assert '_start300' in card and 'gap windows 300' in card
screen.write_text(ui[:i]+card+ui[i:])
