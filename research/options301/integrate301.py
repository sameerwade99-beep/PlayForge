"""Apply options after the pinned Android integrations and retain the branded dashboard."""
from pathlib import Path
import os,sys
tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import once
bundle = tmp/'src301'
root = Path('android/app/src/main/kotlin/com/playforge/playforge')
(root/'EngineOptions.kt').write_bytes((bundle/'EngineOptions.kt').read_bytes())
main = root/'MainActivity.kt'
s=main.read_text()
anchor='        super.configureFlutterEngine(flutterEngine)\n'
s=once(s,anchor,anchor+'        EngineOptions.register(applicationContext, flutterEngine.dartExecutor.binaryMessenger)\n')
main.write_text(s)
home = Path('lib/features/home/presentation/home_screen.dart')
original = home.read_text()
new = (bundle/'home_screen.dart').read_text()
start = 'class _HomeScreenState extends State<HomeScreen>'
end = '  Widget _dashboard()'
def shell(text):
    return text[text.index(start):text.index(end)]
assert 'assets/branding/cover.png' in original and '_toggleSettings' in shell(original)
home.write_text(once(original, shell(original), shell(new)))
settings = Path('lib/features/settings/presentation/settings_screen.dart')
settings.write_bytes((bundle/'settings_screen.dart').read_bytes())
Path('test/engine_options_test.dart').write_bytes((bundle/'engine_options_test.dart').read_bytes())
test=Path('test/widget_test.dart')
anchor="    expect(find.text('لغة التطبيق'), findsOneWidget);"
test.write_text(once(test.read_text(),anchor,"""    expect(find.text('الأزرار الافتراضية'), findsWidgets);
    await tester.tap(find.text('عام'));
    await tester.pumpAndSettle();
"""+anchor))

# Same guest, timings and frame checks as the previous diagnostic.
src = (root/'WineVirgl300.kt').read_text()
for prefix in ('WineVirgl','motion','ANDROID_'):
    src = src.replace(prefix+'300',prefix+'301')
assert (tmp/'proof296/initramfs.sha256').read_text() in src
assert all(k in src for k in ('Binary285.extract','Binary290(', 'live273.accepted == 64','trace283.complete()', 'deliveredBytes == 1048576','winevirgl296','trace283.summary()'))
(root/'WineVirgl301.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl300",',
            'val permitted = setOf("testWineVirgl301", "testWineVirgl300",')
i = text.index('                if (call.method == "testWineVirgl300") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('300','301')
assert 'WineVirgl301.run(' in dispatch and 'gaps301.size == 63' in dispatch and 'waits301.size == 64' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  state284.ValueNotifier<_Paint284?>? _frames300;')
j = ui.index('  state284.ValueNotifier<_Paint284?>? _frames299;', i)
handler = ui[i:j].replace('300','301')
assert '_count301 >= 64' in handler and '!frame.painted' in handler
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('300','301').replace('gap windows 301','8 ms baseline 301').replace('الانتظار قبل الفجوة وبعدها','القياس المرجعي 8 مللي ثانية')
assert '_start301' in card and '8 ms baseline 301' in card
screen.write_text(ui[:i]+card+ui[i:])
