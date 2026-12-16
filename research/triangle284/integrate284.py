"""Keep the 283 transport, timings and paint ACK. Rebuild only the preview."""
from pathlib import Path
import os, sys

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import once

here = tmp/'src284'
root = Path('android/app/src/main/kotlin/com/playforge/playforge')
src = (root/'WineVirgl283.kt').read_text()
for prefix in ('WineVirgl','motion','ANDROID_'):
    src = src.replace(prefix+'283',prefix+'284')
assert 'trace283.complete()' in src and 'live273.accepted == 64' in src
assert (tmp/'proof280/initramfs.sha256').read_text() in src and 'winevirgl280' in src
(root/'WineVirgl284.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl283",',
            'val permitted = setOf("testWineVirgl284", "testWineVirgl283",')
i = text.index('                if (call.method == "testWineVirgl283") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('283','284')
assert 'WineVirgl284.run(' in dispatch and 'gaps284.size == 63' in dispatch and 'waits284.size == 64' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  _Frame271? _paint283;')
j = ui.index('  _Frame271? _paint282;', i)
handler = ui[i:j].replace('283','284')
handler = once(handler, '_Frame271? _paint284;', 'state284.ValueNotifier<_Paint284?>? _frames284;')
handler = once(handler, 'if (_busy) return;', '''if (_busy || _frames284 != null) return;
    final frames = state284.ValueNotifier<_Paint284?>(null);
    _frames284 = frames;''')
handler = once(handler, 'setState(() { _paint284 = frame; });', 'frames.value = _Paint284(index, frame);')
handler = once(handler, '_paint284 != frame', 'frames.value?.painter != frame')
handler = once(handler, 'if (mounted) setState(() { _paint284 = null; });',
               '''if (mounted) setState(() { _frames284 = null; });''')
handler = once(handler, 'for (final image in images)', 'frames.dispose();\n      for (final image in images)')
assert '_count284 >= 64' in handler and '!frame.painted' in handler and handler.count('setState(') == 1
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('283','284').replace('frame timing 284','local paint 284').replace('توقيت وصول الإطارات','تحديث المعاينة')
a = card.index("            if (_x11Operation == 'testWineVirgl284')")
b = card.index("            if (_x11Result?['paint284']",a)
card = card[:a]+"""            if (_x11Operation == 'testWineVirgl284' && _frames284 != null)
              _Preview284(_frames284!, t('تجهيز Wine', 'Preparing Wine')),
"""+card[b:]
assert '_start284' in card and 'local paint 284' in card
preview = (here/'preview284.dart').read_text()
screen.write_text("import 'package:flutter/foundation.dart' as state284;\nimport 'package:flutter/widgets.dart' as local284;\n"+ui[:i]+card+ui[i:]+preview)
canvas = (tmp/'src271/canvas271.dart').read_text()
assert canvas in ui
Path('test/virgl284_test.dart').write_text((here/'test284.txt').read_text()+canvas+preview)
