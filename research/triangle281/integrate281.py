"""Change only Android read-ahead. Share the exact 280 guest and 279 parser."""
from pathlib import Path
import os, sys

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import once

root = Path('android/app/src/main/kotlin/com/playforge/playforge')
(root/'ReadAhead281.kt').write_bytes((tmp/'src281/ReadAhead281.kt').read_bytes())
src = (root/'WineVirgl280.kt').read_text()
for prefix in ('WineVirgl','motion','ANDROID_'):
    src = src.replace(prefix+'280',prefix+'281')
src = once(src, 'ReadAhead276(live273::observe)', 'ReadAhead281(live273::observe)')
src = once(src, 'append("Guest280', r'''append("${pipe276.summary()}\n")
                append("Guest280''')
assert 'Binary279.extract' in src and 'live273.accepted == 64' in src
assert (tmp/'proof280/initramfs.sha256').read_text() in src and 'winevirgl280' in src
(root/'WineVirgl281.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl280",',
            'val permitted = setOf("testWineVirgl281", "testWineVirgl280",')
i = text.index('                if (call.method == "testWineVirgl280") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('280','281').replace('Double281', 'Ring281')
assert 'WineVirgl281.run(' in dispatch and 'gaps281.size == 63' in dispatch and 'waits281.size == 64' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  _Frame271? _paint280;')
j = ui.index('  _Frame271? _paint279;', i)
handler = ui[i:j].replace('280','281')
assert '_count281 >= 64' in handler
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('280','281').replace('double buffer 281','ring buffer 281').replace('التخزين المزدوج','المخزن الدائري')
assert '_start281' in card and 'ring buffer 281' in card
screen.write_text(ui[:i] + card + ui[i:])
