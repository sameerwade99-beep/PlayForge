from pathlib import Path
import gzip, hashlib, os, sys, zipfile

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import overlay, once, verify

root = Path('android/app/src/main/kotlin/com/playforge/playforge')
(root/'Binary289.kt').write_bytes((tmp/'src289/Binary289.kt').read_bytes())
src = (root/'WineVirgl288.kt').read_text()
for prefix in ('WineVirgl','motion','ANDROID_'):
    src = src.replace(prefix+'288',prefix+'289')
src = once(src,'val live273 = Binary285(', 'val live273 = Binary289(')
src = once(src,'Binary285 protocol=Binary285','Binary289 protocol=Binary285')
assert (tmp/'proof288/initramfs.sha256').read_text() in src
assert all(k in src for k in ('Binary285.extract','live273.accepted == 64','trace283.complete()', 'deliveredBytes == 1048576','winevirgl288','ReadAhead285'))
(root/'WineVirgl289.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl288",',
            'val permitted = setOf("testWineVirgl289", "testWineVirgl288",')
i = text.index('                if (call.method == "testWineVirgl288") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('288','289')
assert 'WineVirgl289.run(' in dispatch and 'gaps289.size == 63' in dispatch and 'waits289.size == 64' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  state284.ValueNotifier<_Paint284?>? _frames288;')
j = ui.index('  state284.ValueNotifier<_Paint284?>? _frames287;', i)
handler = ui[i:j].replace('288','289')
assert '_count289 >= 64' in handler and '!frame.painted' in handler
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('288','289').replace('paced pairs 289','lookup decode 289').replace('تنظيم توقيت أزواج الإطارات','فك الترميز بالجدول')
assert '_start289' in card and 'lookup decode 289' in card
screen.write_text(ui[:i]+card+ui[i:])
