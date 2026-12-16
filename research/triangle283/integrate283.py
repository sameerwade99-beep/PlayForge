"""Change only Android read-ahead. Share the exact 280 guest and 279 parser."""
from pathlib import Path
import os, sys

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import once

root = Path('android/app/src/main/kotlin/com/playforge/playforge')
(root/'ReadAhead283.kt').write_bytes((tmp/'src283/ReadAhead283.kt').read_bytes())
(root/'Trace283.kt').write_bytes((tmp/'src283/Trace283.kt').read_bytes())
src = (root/'WineVirgl282.kt').read_text()
for prefix in ('WineVirgl','motion','ANDROID_'):
    src = src.replace(prefix+'282',prefix+'283')
src = once(src, 'ReadAhead282(live273::observe)', 'ReadAhead283(trace283, live273::observe)')
src = once(src,'var deliveredBytes = 0','val trace283 = Trace283()\n            var deliveredBytes = 0')
src = once(src,'p.isAlive && publish(index, rgba)', 'p.isAlive && trace283.publish(index) { publish(index, rgba) }')
src = once(src,'live273.complete &&','trace283.complete() && live273.complete &&')
src = once(src,'append("Guest280',r'''append("${trace283.summary()}\n")
                append("Guest280''')
assert 'Binary279.extract' in src and 'live273.accepted == 64' in src
assert (tmp/'proof280/initramfs.sha256').read_text() in src and 'winevirgl280' in src
(root/'WineVirgl283.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl282",',
            'val permitted = setOf("testWineVirgl283", "testWineVirgl282",')
i = text.index('                if (call.method == "testWineVirgl282") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('282','283').replace('Batch283', 'Timing283')
assert 'WineVirgl283.run(' in dispatch and 'gaps283.size == 63' in dispatch and 'waits283.size == 64' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  _Frame271? _paint282;')
j = ui.index('  _Frame271? _paint281;', i)
handler = ui[i:j].replace('282','283')
assert '_count283 >= 64' in handler
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('282','283').replace('batched RGBA 283','frame timing 283').replace('تجميع القراءات','توقيت وصول الإطارات')
assert '_start283' in card and 'frame timing 283' in card
screen.write_text(ui[:i] + card + ui[i:])
