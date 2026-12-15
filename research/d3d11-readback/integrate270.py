"""Reuse 269's pinned FL9_3 workload with incremental, validated Flutter delivery."""
from pathlib import Path
import gzip
import hashlib
import os
import subprocess
import sys

TEMP = Path(os.environ['RUNNER_TEMP'])
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(TEMP/'src269'))
from integrate269 import once, overlay


def guest(original):
    start = original.index('install -o 1000 -g 1000 -m 644 /pf250c/pf269.exe')
    end = original.index('run_wine /usr/bin/env DISPLAY=:98 /github/home/wine-wow64/bin/wineserver -w', start)
    script = original[:start] + (HERE/'guest270.sh').read_text() + original[end:]
    begin = script.index('echo PF269_TRANSFER_READY')
    finish = script.index('echo PF269_GUEST_COMPLETE', begin)
    return script[:begin] + once(script[finish:], 'PF269_GUEST_COMPLETE', 'PF270_GUEST_COMPLETE')


def kotlin(src, old, digest):
    src = once(src, old, digest).replace('WineVirgl269','WineVirgl270').replace('winevirgl269','winevirgl270')
    src = once(src, 'start: (ProcessBuilder)', 'publish: (Int,ByteArray) -> Boolean, start: (ProcessBuilder)')
    src = once(src, '    private val nativePins', (HERE/'stream270.kt').read_text() + '    private val nativePins')
    src = once(src, '(0 until 8).map { frame ->','(0 until raw.size / 16384).map { frame ->')
    src = once(src, 'val timing = ReceiveClock()', '''val timing = ReceiveClock()
            val live270 = Stream270(File(work,"reference-d3d11-rgba.bin").readBytes()) { index, rgba ->
                p.isAlive && publish(index, encodeFrames(rgba).single())
            }''')
    src = once(src,'timing.observe(b,n)','timing.observe(b,n)\n                            live270.observe(b,n)')
    i = src.index('                "PF250C_GLX_VIRGL_OK","PF269_START"')
    j = src.index('                "PLAYFORGE_VM_WINE_FIXED_TESTS_OK"', i)
    src = src[:i]+'''                "PF250C_GLX_VIRGL_OK","PF270_START","PF270_RGBA_BEGIN","PF270_RGBA_END",
                "PF269_DEVICE_FL93_OK","PF269_SHADERS_OK","PF269_DRAW_READBACK_OK",
                "PF270_EXIT=0","PF270_FL93_READBACK_OK","PF270_GUEST_COMPLETE",
''' + src[j:]
    src = src.replace('PF269_RGBA_', 'PF270_RGBA_').replace('ANDROID_269_FL93','ANDROID_270_LIVE')
    src = once(src,'renderers && mismatches.size', 'live270.accepted == 8 && live270.error.isEmpty() &&\n                renderers && mismatches.size')
    src = once(src, 'append("Guest clear', r'''append("Flutter live ACK=${live270.accepted}/8; first-to-last us=${live270.spanUs}; error=${live270.error}\n")
                append("Guest clear''')
    src = src.replace('Android serial receive us=', 'stream window including guest setup and ACKs us=')
    src = src.replace('Replay only. Timings include synchronization and are not display FPS.', 'Flutter ACKs during QEMU, not scan-out or game FPS.')
    return once(src, 'it.startsWith("PF269_")', 'it.startsWith("PF270_") || it.startsWith("PF269_")')


def integrate(old, digest):
    root = Path('android/app/src/main/kotlin/com/playforge/playforge')
    (root/'WineVirgl270.kt').write_text(kotlin((root/'WineVirgl269.kt').read_text(), old, digest))
    main = root/'MainActivity.kt'
    text = once(main.read_text(), 'val permitted = setOf("testWineVirgl269",',
                'val permitted = setOf("testWineVirgl270", "testWineVirgl269",')
    start = text.index('                if (call.method == "testWineVirgl269") {')
    end = text.index('\n                }\n', text.index('return@setMethodCallHandler', start)) + 19
    dispatch = text[start:end].replace('WineVirgl269','WineVirgl270').replace('269_FL93','270_LIVE')
    key = '                                    { builder ->'
    dispatch = once(dispatch, key, (HERE/'dispatch270.kt').read_text() + key)
    main.write_text(text[:start] + dispatch + '\n' + text[start:])
    screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
    ui = "import 'package:flutter/services.dart' as pf270;\n" + screen.read_text()
    key = '  String? _x11Operation;'
    ui = once(ui, key, key + '\n' + (HERE/'live270.dart').read_text())
    anchor = '_quickEnginePanel(),'
    screen.write_text(once(ui,anchor,anchor + """
          Card(child: Column(children: [
            ListTile(
              leading: const Icon(Icons.live_tv),
              title: Text(t('اختبار بث VirGL 270 (FL9_3)', 'VirGL stream test 270 (FL9_3)')),
              subtitle: Text(t('ثمانية إطارات أثناء التشغيل، 10 GiB مساحة و6 GiB ذاكرة متاحة',
                  'Eight frames during execution, 10 GiB disk and 6 GiB available RAM')),
              onTap: _busy ? null : _start270,
            ),
            if (_x11Operation == 'testWineVirgl270') ...[
              Text(t('استقبال الإطارات', 'Receiving frames')),
              Text('$_accepted270 / 8'),
              SizedBox(height: 224, child: Center(child: _image270 == null
                  ? const CircularProgressIndicator()
                  : Image.memory(_image270!, width: 224, height: 224,
                      filterQuality: FilterQuality.none, gaplessPlayback: true))),
            ],
          ])),"""))


def main():
    proof = TEMP/'proof269'
    dest = TEMP/'proof270'
    dest.mkdir()
    script = guest((proof/'init-gui').read_text()).encode()
    subprocess.run(['sh','-n'], input=script, check=True)
    assets = Path('android/app/src/main/assets/diagnostic')
    boot = (assets/'winevirgl255/initramfs.bin').read_bytes()
    assert hashlib.sha256(boot).hexdigest() == '39cfc0005589ead3c04a438525152b06067ee0dcf178053a4e74d30ec2c21c1e'
    extra = overlay(script, (proof/'pf269.exe').read_bytes())
    assert script in gzip.decompress(extra)
    payload = boot + extra
    digest = hashlib.sha256(payload).hexdigest()
    folder = assets/'winevirgl270'
    folder.mkdir()
    (folder/'initramfs.bin').write_bytes(payload)
    (dest/'init-gui').write_bytes(script)
    (dest/'initramfs.sha256').write_text(digest)
    integrate((proof/'initramfs.sha256').read_text(), digest)
    print('PF270_STREAM_INTEGRATED', digest)


if __name__ == '__main__':
    main()
