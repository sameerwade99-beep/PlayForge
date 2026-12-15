"""Change only Android read-ahead. Share the exact 280 guest and 279 parser."""
from pathlib import Path
import os, sys

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import once

root = Path('android/app/src/main/kotlin/com/playforge/playforge')
(root/'ReadAhead282.kt').write_bytes((tmp/'src282/ReadAhead282.kt').read_bytes())
src = (root/'WineVirgl281.kt').read_text()
for prefix in ('WineVirgl','motion','ANDROID_'):
    src = src.replace(prefix+'281',prefix+'282')
src = once(src, 'ReadAhead281(live273::observe)', 'ReadAhead282(live273::observe)')
assert 'Binary279.extract' in src and 'live273.accepted == 64' in src
assert (tmp/'proof280/initramfs.sha256').read_text() in src and 'winevirgl280' in src
(root/'WineVirgl282.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl281",',
            'val permitted = setOf("testWineVirgl282", "testWineVirgl281",')
i = text.index('                if (call.method == "testWineVirgl281") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('281','282').replace('Ring282', 'Batch282')
assert 'WineVirgl282.run(' in dispatch and 'gaps282.size == 63' in dispatch and 'waits282.size == 64' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  _Frame271? _paint281;')
j = ui.index('  _Frame271? _paint280;', i)
handler = ui[i:j].replace('281','282')
assert '_count282 >= 64' in handler
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('281','282').replace('ring buffer 282','batched RGBA 282').replace('المخزن الدائري','تجميع القراءات')
assert '_start282' in card and 'batched RGBA 282' in card
screen.write_text(ui[:i] + card + ui[i:])
