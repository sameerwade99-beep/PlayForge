from pathlib import Path
import gzip, hashlib, os, sys, zipfile

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import overlay, once, verify

root = Path('android/app/src/main/kotlin/com/playforge/playforge')
for name in ('Trace295.kt','ReadAhead295.kt'):
    (root/name).write_bytes((tmp/'src295'/name).read_bytes())
src = (root/'WineVirgl294.kt').read_text()
for prefix in ('WineVirgl','motion','ANDROID_'):
    src = src.replace(prefix+'294',prefix+'295')
src = once(src,'Trace293()', 'Trace295()')
src = once(src,'ReadAhead293(', 'ReadAhead295(')
assert (tmp/'proof294/initramfs.sha256').read_text() in src
assert all(k in src for k in ('Binary285.extract','Binary290(', 'live273.accepted == 64','trace283.complete()', 'deliveredBytes == 1048576','winevirgl294','trace283.summary()'))
(root/'WineVirgl295.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl294",',
            'val permitted = setOf("testWineVirgl295", "testWineVirgl294",')
i = text.index('                if (call.method == "testWineVirgl294") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('294','295')
assert 'WineVirgl295.run(' in dispatch and 'gaps295.size == 63' in dispatch and 'waits295.size == 64' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  state284.ValueNotifier<_Paint284?>? _frames294;')
j = ui.index('  state284.ValueNotifier<_Paint284?>? _frames293;', i)
handler = ui[i:j].replace('294','295')
assert '_count295 >= 64' in handler and '!frame.painted' in handler
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('294','295').replace('8 ms lead 295','queue timing 295').replace('تقديم التوقيت 8 مللي ثانية','توقيت انتظار الإطارات')
assert '_start295' in card and 'queue timing 295' in card
screen.write_text(ui[:i]+card+ui[i:])
