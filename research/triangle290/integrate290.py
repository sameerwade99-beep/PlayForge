from pathlib import Path
import gzip, hashlib, os, sys, zipfile

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import overlay, once, verify

root = Path('android/app/src/main/kotlin/com/playforge/playforge')
(root/'Binary290.kt').write_bytes((tmp/'src290/Binary290.kt').read_bytes())
src = (root/'WineVirgl289.kt').read_text()
for prefix in ('WineVirgl','motion','ANDROID_'):
    src = src.replace(prefix+'289',prefix+'290')
src = once(src,'val live273 = Binary289(', 'val live273 = Binary290(')
src = once(src,'Binary289 protocol=Binary285','Binary290 protocol=Binary285')
assert (tmp/'proof288/initramfs.sha256').read_text() in src
assert all(k in src for k in ('Binary285.extract','live273.accepted == 64','trace283.complete()', 'deliveredBytes == 1048576','winevirgl288','ReadAhead285'))
(root/'WineVirgl290.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl289",',
            'val permitted = setOf("testWineVirgl290", "testWineVirgl289",')
i = text.index('                if (call.method == "testWineVirgl289") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('289','290')
assert 'WineVirgl290.run(' in dispatch and 'gaps290.size == 63' in dispatch and 'waits290.size == 64' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  state284.ValueNotifier<_Paint284?>? _frames289;')
j = ui.index('  state284.ValueNotifier<_Paint284?>? _frames288;', i)
handler = ui[i:j].replace('289','290')
assert '_count290 >= 64' in handler and '!frame.painted' in handler
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('289','290').replace('lookup decode 290','run decode 290').replace('فك الترميز بالجدول','فك ترميز التكرارات')
assert '_start290' in card and 'run decode 290' in card
screen.write_text(ui[:i]+card+ui[i:])
