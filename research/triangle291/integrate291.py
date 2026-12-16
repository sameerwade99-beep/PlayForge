from pathlib import Path
import gzip, hashlib, os, sys, zipfile

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import overlay, once, verify

root = Path('android/app/src/main/kotlin/com/playforge/playforge')
for name in ('Trace291.kt','ReadAhead291.kt'):
    (root/name).write_bytes((tmp/'src291'/name).read_bytes())
src = (root/'WineVirgl290.kt').read_text()
for prefix in ('WineVirgl','motion','ANDROID_'):
    src = src.replace(prefix+'290',prefix+'291')
src = once(src,'Trace283()', 'Trace291()')
src = once(src,'ReadAhead285(', 'ReadAhead291(')
assert (tmp/'proof288/initramfs.sha256').read_text() in src
assert all(k in src for k in ('Binary285.extract','Binary290(', 'live273.accepted == 64','trace283.complete()', 'deliveredBytes == 1048576','winevirgl288','trace283.summary()'))
(root/'WineVirgl291.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl290",',
            'val permitted = setOf("testWineVirgl291", "testWineVirgl290",')
i = text.index('                if (call.method == "testWineVirgl290") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('290','291')
assert 'WineVirgl291.run(' in dispatch and 'gaps291.size == 63' in dispatch and 'waits291.size == 64' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  state284.ValueNotifier<_Paint284?>? _frames290;')
j = ui.index('  state284.ValueNotifier<_Paint284?>? _frames289;', i)
handler = ui[i:j].replace('290','291')
assert '_count291 >= 64' in handler and '!frame.painted' in handler
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('290','291').replace('run decode 291','pair latency 291').replace('فك ترميز التكرارات','زمن انتظار الإطارين')
assert '_start291' in card and 'pair latency 291' in card
screen.write_text(ui[:i]+card+ui[i:])
