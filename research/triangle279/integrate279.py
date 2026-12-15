from pathlib import Path
import subprocess, os, sys, hashlib, zipfile, gzip

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import overlay, once, verify

proof = tmp/'proof279'
proof.mkdir()
with zipfile.ZipFile(tmp/'triangle279.zip') as z:
    assert sorted(z.namelist()) == ['control.rgba', 'pf279.exe']
    assert z.read('control.rgba') == (tmp/'proof272/control.rgba').read_bytes() * 2
    exe = z.read('pf279.exe')
(proof/'pf279.exe').write_bytes(exe)
verify(proof/'pf279.exe')
assets = Path('android/app/src/main/assets/diagnostic')
boot = (assets/'winevirgl255/initramfs.bin').read_bytes()
assert hashlib.sha256(boot).hexdigest() == '39cfc0005589ead3c04a438525152b06067ee0dcf178053a4e74d30ec2c21c1e'
# Use the checked triple-buffer executable with the same launcher.
script = (tmp/'proof272/init-gui').read_bytes()
old = b') | base64 -w 76\n  echo PF272_RGBA_END'
assert script.count(old) == 1
# Only this fixed blue/green control uses the serial binary section.
control = (tmp/'proof272/control.rgba').read_bytes()
assert set(control) == {0,255}
begin = b'  echo PF272_RGBA_BEGIN\n'
assert script.count(begin) == 1
script = script.replace(begin, begin + b"  printf 'PF279_BIN:'\n")
script = script.replace(old, b") | cat\n  echo ':END279'\n  echo PF272_RGBA_END")
subprocess.run(['sh','-n'], input=script, check=True)
(proof/'init-gui').write_bytes(script)
extra = overlay(script, exe)
assert script in gzip.decompress(extra) and exe in gzip.decompress(extra)
payload = boot + extra
digest = hashlib.sha256(payload).hexdigest()
(assets/'winevirgl279').mkdir()
(assets/'winevirgl279/initramfs.bin').write_bytes(payload)
(proof/'initramfs.sha256').write_text(digest)
root = Path('android/app/src/main/kotlin/com/playforge/playforge')
(root/'Binary279.kt').write_bytes((tmp/'src279/Binary279.kt').read_bytes())
(proof/'control.rgba').write_bytes(control * 2)
src = once((root/'WineVirgl278.kt').read_text(), (tmp/'proof278/initramfs.sha256').read_text(), digest)
for prefix in ('WineVirgl','motion','ANDROID_', 'winevirgl', 'guest=', 'Guest', 'stages', 'valid','Binary','binary'):
    src = src.replace(prefix+'278',prefix+'279')
for old,new in [('raw.size != 524288','raw.size != 1048576'),
                ('live273.decodedBytes == 524288','live273.decodedBytes == 1048576'),
                ('deliveredBytes == 524288','deliveredBytes == 1048576'),
                ('live273.accepted == 32','live273.accepted == 64'),
                ('mismatches.size == 32','mismatches.size == 64'),
                ('(0 until 32).map','(0 until 64).map')]:
    src = once(src,old,new)
src = src.replace('/32;', '/64;').replace('32 offscreen','64 offscreen')
(root/'WineVirgl279.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl278",',
            'val permitted = setOf("testWineVirgl279", "testWineVirgl278",')
i = text.index('                if (call.method == "testWineVirgl278") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('278','279').replace('/32;', '/64;')
dispatch = once(dispatch,'gaps279.size == 31','gaps279.size == 63')
dispatch = once(dispatch,'waits279.size == 32','waits279.size == 64')
dispatch = once(dispatch,'append("Draw callbacks',r'''if (ok279) {
                                    val firstUs = (times279[31]-times279[0])/1000
                                    val lastUs = (times279[63]-times279[32])/1000
                                    append("Triple279 first32_us=$firstUs last32_us=$lastUs bridge_us=${gaps279[31]} gap_p95_us=${gaps279.sorted()[59]}\n")
                                }
                                append("Draw callbacks''')
assert 'WineVirgl279.run(' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  _Frame271? _paint278;')
j = ui.index('  _Frame271? _paint277;', i)
handler = once(ui[i:j].replace('278','279'),'_count279 >= 32','_count279 >= 64')
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('278','279').replace('32','64').replace('binary RGBA 279','triple buffer 279').replace('نقل RGBA ثنائي عبر VirGL 279','اختبار التخزين الثلاثي عبر VirGL 279')
assert '_start279' in card
ui = ui[:i] + card + ui[i:]
ui = once(ui, 'widget.frames.length != 32)', 'widget.frames.length != 32 && widget.frames.length != 64)')
ui = once(ui, 'widget.frames.length == 32 ? 4800 : 2400', 'widget.frames.length == 64 ? 9600 : (widget.frames.length == 32 ? 4800 : 2400)')
screen.write_text(ui)
