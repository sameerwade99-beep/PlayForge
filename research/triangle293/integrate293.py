from pathlib import Path
import gzip, hashlib, os, sys, zipfile

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import overlay, once, verify

root = Path('android/app/src/main/kotlin/com/playforge/playforge')
for name in ('Trace293.kt','ReadAhead293.kt'):
    (root/name).write_bytes((tmp/'src293'/name).read_bytes())
src = (root/'WineVirgl292.kt').read_text()
for prefix in ('WineVirgl','motion','ANDROID_'):
    src = src.replace(prefix+'292',prefix+'293')
src = once(src,'Trace291()', 'Trace293()')
src = once(src,'ReadAhead291(', 'ReadAhead293(')
assert (tmp/'proof292/initramfs.sha256').read_text() in src
assert all(k in src for k in ('Binary285.extract','Binary290(', 'live273.accepted == 64','trace283.complete()', 'deliveredBytes == 1048576','winevirgl292','trace283.summary()'))
(root/'WineVirgl293.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl292",',
            'val permitted = setOf("testWineVirgl293", "testWineVirgl292",')
i = text.index('                if (call.method == "testWineVirgl292") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('292','293')
assert 'WineVirgl293.run(' in dispatch and 'gaps293.size == 63' in dispatch and 'waits293.size == 64' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  state284.ValueNotifier<_Paint284?>? _frames292;')
j = ui.index('  state284.ValueNotifier<_Paint284?>? _frames291;', i)
handler = ui[i:j].replace('292','293')
assert '_count293 >= 64' in handler and '!frame.painted' in handler
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('292','293').replace('40 ms pairs 293','gap analysis 293').replace('كل إطارين في 40 مللي ثانية','تحليل فواصل الرسم')
assert '_start293' in card and 'gap analysis 293' in card
screen.write_text(ui[:i]+card+ui[i:])
