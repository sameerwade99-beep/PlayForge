from pathlib import Path
import os, sys, hashlib, zipfile, shutil, gzip

tmp = Path(os.environ['RUNNER_TEMP'])
here = tmp/'src276'
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import overlay, once, verify

proof = tmp/'proof276'
proof.mkdir()
with zipfile.ZipFile(tmp/'triangle276.zip') as z:
    assert sorted(z.namelist()) == ['control.rgba', 'pf276.exe']
    assert z.read('control.rgba') == (tmp/'proof272/control.rgba').read_bytes()
    exe = z.read('pf276.exe')
(proof/'pf276.exe').write_bytes(exe)
verify(proof/'pf276.exe')
assets = Path('android/app/src/main/assets/diagnostic')
boot = (assets/'winevirgl255/initramfs.bin').read_bytes()
assert hashlib.sha256(boot).hexdigest() == '39cfc0005589ead3c04a438525152b06067ee0dcf178053a4e74d30ec2c21c1e'
# Keep the validated 272 wire protocol, paths and launcher unchanged.
script = (tmp/'proof272/init-gui').read_bytes()
extra = overlay(script, exe)
assert script in gzip.decompress(extra) and exe in gzip.decompress(extra)
payload = boot + extra
digest = hashlib.sha256(payload).hexdigest()
(assets/'winevirgl276').mkdir()
(assets/'winevirgl276/initramfs.bin').write_bytes(payload)
(proof/'initramfs.sha256').write_text(digest)
root = Path('android/app/src/main/kotlin/com/playforge/playforge')
shutil.copyfile(here/'ReadAhead276.kt', root/'ReadAhead276.kt')
src = once((root/'WineVirgl274.kt').read_text(), (tmp/'proof272/initramfs.sha256').read_text(), digest)
for prefix in ('WineVirgl','motion','ANDROID_'):
    src = src.replace(prefix+'274',prefix+'276')
src = src.replace('winevirgl272','winevirgl276').replace('guest=PF272','guest=276 protocol=PF272')
src = once(src, 'val reader = Thread {', '''val pipe276 = ReadAhead276(live273::observe)
            val reader = Thread {''')
src = once(src, 'p.inputStream.use { stream ->', '''pipe276.use {
                    p.inputStream.use { stream ->''')
src = once(src, 'live273.observe(b,n)', 'pipe276.offer(b,n)')
src = once(src, 'complete.set(true)', '''pipe276.drain()
                    }
                    complete.set(true)''')
src = once(src, 'val host = lines.filter', '''val stages276 = listOf("DRAW","COPY","MAP","WRITE").map { stage ->
                lines.singleOrNull { it.startsWith("PF272_${stage}_US=") }
                    ?.substringAfter('=')?.toLongOrNull()?.takeIf { it in 0L..900000000L }
            }
            val valid276 = stages276.all { it != null } && drawUs != null &&
                (drawUs - stages276.take(3).filterNotNull().sum()) in 0L..2L
            val host = lines.filter''')
src = once(src, 'val good = stop.isEmpty()', 'val good = valid276 && stop.isEmpty()')
src = once(src, 'append("Guest clear', r'''append("Guest276 draw/copy/map/write+unmap us=$stages276 reader wait us=${pipe276.waitNs/1000}\n")
                append("Guest clear''')
(root/'WineVirgl276.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl274",',
            'val permitted = setOf("testWineVirgl276", "testWineVirgl274",')
i = text.index('                if (call.method == "testWineVirgl274") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('274','276')
assert 'WineVirgl276.run(' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:].replace('ANDROID_274_PAINT','ANDROID_275_PAINT'))
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  _Frame271? _paint274;')
j = ui.index('  _Frame271? _paint273;', i)
handler = ui[i:j].replace('274','276').replace('_decode276','_decode274')
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
old = ui[i:j].replace('274 recording','275 recording').replace('تسجيل 274','تسجيل 275')
card = old.replace('274','276').replace('275','276').replace('RGBA timing 276','double buffer 276')
assert '_start276' in card
screen.write_text(ui[:i] + card + old + ui[j:])
