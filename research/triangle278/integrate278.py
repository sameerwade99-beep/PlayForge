from pathlib import Path
import subprocess, os, sys, hashlib, zipfile, gzip

tmp = Path(os.environ['RUNNER_TEMP'])
sys.path.insert(0, str(tmp/'src272'))
from integrate272 import overlay, once, verify

proof = tmp/'proof278'
proof.mkdir()
with zipfile.ZipFile(tmp/'triangle277.zip') as z:
    assert sorted(z.namelist()) == ['control.rgba', 'pf277.exe']
    assert z.read('control.rgba') == (tmp/'proof272/control.rgba').read_bytes()
    exe = z.read('pf277.exe')
(proof/'pf277.exe').write_bytes(exe)
verify(proof/'pf277.exe')
assets = Path('android/app/src/main/assets/diagnostic')
boot = (assets/'winevirgl255/initramfs.bin').read_bytes()
assert hashlib.sha256(boot).hexdigest() == '39cfc0005589ead3c04a438525152b06067ee0dcf178053a4e74d30ec2c21c1e'
# Keep the verified 277 executable and existing launcher.
script = (tmp/'proof272/init-gui').read_bytes()
old = b') | base64 -w 76\n  echo PF272_RGBA_END'
assert script.count(old) == 1
# Only this fixed blue/green control uses the serial binary section.
control = (tmp/'proof272/control.rgba').read_bytes()
assert set(control) == {0,255}
begin = b'  echo PF272_RGBA_BEGIN\n'
assert script.count(begin) == 1
script = script.replace(begin, begin + b"  printf 'PF278_BIN:'\n")
script = script.replace(old, b") | cat\n  echo ':END278'\n  echo PF272_RGBA_END")
subprocess.run(['sh','-n'], input=script, check=True)
(proof/'init-gui').write_bytes(script)
extra = overlay(script, exe)
assert script in gzip.decompress(extra) and exe in gzip.decompress(extra)
payload = boot + extra
digest = hashlib.sha256(payload).hexdigest()
(assets/'winevirgl278').mkdir()
(assets/'winevirgl278/initramfs.bin').write_bytes(payload)
(proof/'initramfs.sha256').write_text(digest)
root = Path('android/app/src/main/kotlin/com/playforge/playforge')
(root/'Binary278.kt').write_bytes((tmp/'src278/Binary278.kt').read_bytes())
src = once((root/'WineVirgl277.kt').read_text(), (tmp/'proof277/initramfs.sha256').read_text(), digest)
for prefix in ('WineVirgl','motion','ANDROID_', 'winevirgl', 'guest=', 'Guest', 'stages', 'valid'):
    src = src.replace(prefix+'277',prefix+'278')
a = src.index('    // Only publish a frame')
b = src.index('    private val nativePins',a)
src = src[:a]+src[b:]
src = once(src,'val live273 = Stream273(', 'val live273 = Binary278(')
src = once(src,'live273.accepted == 32','live273.complete && live273.accepted == 32')
a = src.index('            val raw = try {')
b = src.index('            val reference = File',a)
src = src[:a]+'''            val raw = if (!reader.isAlive && begin >= 0 && end > begin && lines.subList(begin+1,end).filter { it.isNotBlank() } == listOf("binary278"))
                Binary278.extract(captured.toByteArray()) else ByteArray(0)
'''+src[b:]
a = src.index('            val encoderCpu =')
b = src.index('            val host = lines.filter',a)
src = src[:a]+src[b:]
src = once(src,'captured.toString("UTF-8")','''captured.toString("ISO-8859-1").let { log ->
                val a = log.indexOf(Binary278.START)
                val b = log.indexOf(Binary278.END)
                if (a >= 0 && b > a) log.replaceRange(a,b+Binary278.END.length,"binary278")
                else "Missing binary markers"
            }''')
src = once(src,'Base64 CPU user/sys=$encoderCpu; Android Base64 decode us=${live273.base64Ns/1000}',
           'Binary278 bytes=${live273.decodedBytes} complete=${live273.complete} Base64=off')
src = src.replace('import android.util.Base64','').replace('Live decode bytes=', 'Live binary bytes=').replace('decode+copy us=', 'copy us=')
assert 'Base64.decode' not in src
(root/'WineVirgl278.kt').write_text(src)
activity = root/'MainActivity.kt'
text = once(activity.read_text(), 'val permitted = setOf("testWineVirgl277",',
            'val permitted = setOf("testWineVirgl278", "testWineVirgl277",')
i = text.index('                if (call.method == "testWineVirgl277") {')
j = text.index('\n                }\n', text.index('return@setMethodCallHandler', i)) + 19
dispatch = text[i:j].replace('277','278')
assert 'WineVirgl278.run(' in dispatch
activity.write_text(text[:i] + dispatch + '\n' + text[i:])
screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
ui = screen.read_text()
i = ui.index('  _Frame271? _paint277;')
j = ui.index('  _Frame271? _paint276;', i)
handler = ui[i:j].replace('277','278').replace('_decode278','_decode274')
ui = ui[:i] + handler + ui[i:]
i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
j = ui.index('          ])),', i) + len('          ])),')
card = ui[i:j].replace('277','278').replace('packed RGBA 278','binary RGBA 278').replace('نقل إطار RGBA دفعة واحدة عبر VirGL 278','نقل RGBA ثنائي عبر VirGL 278')
assert '_start278' in card
screen.write_text(ui[:i] + card + ui[i:])
