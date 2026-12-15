"""Build an isolated, pinned FL9_3 guest from the verified 255C bootstrap."""
import gzip
import hashlib
import os
from pathlib import Path
import subprocess
import zipfile

from build_probe import SOURCE, verify


def once(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)


def guest_script(original):
    start = original.index('install -o 1000 -g 1000 -m 644 /pf-7zip/pf249.exe /home/pfprobe/pf250c/pf249.exe')
    end = original.index('run_wine /usr/bin/env DISPLAY=:98 /github/home/wine-wow64/bin/wineserver -w', start)
    assert '--draw-10-1' in original[start:end]
    script = original[:start] + (SOURCE / 'guest269.sh').read_text() + original[end:]
    script = once(script, 'echo PF250C_WINE_VIRGL_DRAW_OK', 'echo PF269_TRANSFER_READY')
    script = once(script, '/home/pfprobe/pf250c/d3d11-rgba.bin', '/home/pfprobe/pf250c/pf269.bin')
    script = script.replace('PF254_WINE_RGBA_', 'PF269_RGBA_')
    return once(script, 'PF254_WINE_GUEST_COMPLETE', 'PF269_GUEST_COMPLETE')


def overlay(script, probe):
    # Linux newc, regular files only. Reuse the directories created by 255C.
    data = bytearray()
    for ino, (name, mode, content) in enumerate((
            ('pf-overlay/init-gui', 0o100755, script),
            ('pf-overlay/pf250c/pf269.exe', 0o100644, probe),
            ('TRAILER!!!', 0, b'')), 1):
        fields = (ino, mode, 0, 0, 1, 0, len(content), 0, 0, 0, 0, len(name)+1, 0)
        data.extend(('070701' + ''.join(f'{x:08x}' for x in fields) + name).encode() + b'\0')
        data.extend(bytes(-len(data) % 4))
        data.extend(content)
        data.extend(bytes(-len(data) % 4))
    data.extend(bytes(-len(data) % 512))
    return gzip.compress(bytes(data), mtime=0)


def integrate(digest, base):
    root = Path('android/app/src/main/kotlin/com/playforge/playforge')
    src = (root/'WineVirgl255.kt').read_text()
    start = src.index('            val begin = lines.indexOf("PF254_WINE_RGBA_BEGIN")')
    end = src.index('        } finally {\n            child?', start)
    src = src[:start] + (SOURCE/'verify269.kt').read_text() + src[end:]
    src = once(src, base, digest).replace('WineVirgl255', 'WineVirgl269').replace('winevirgl255-', 'winevirgl269-')
    src = once(src, 'assets.open("diagnostic/winevirgl255/$assetName")',
               'val folder = if (name == "initramfs.gz") "winevirgl269" else "winevirgl255"\n'
               '                assets.open("diagnostic/$folder/$assetName")')
    src = once(src, ': Map<String,String> {', ': Map<String,Any> {')
    src = once(src, '    private val nativePins', (SOURCE/'motion269.kt').read_text() + '    private val nativePins')
    src = once(src, '            val reader = Thread {', '            val timing = ReceiveClock()\n            val reader = Thread {')
    src = once(src, 'captured.write(b,0,n)', 'timing.observe(b,n)\n                            captured.write(b,0,n)')
    src = once(src, '            val begin = lines.indexOf', '            val receiveUs = if (reader.isAlive) null else timing.elapsedUs()\n            val begin = lines.indexOf')
    (root/'WineVirgl269.kt').write_text(src)
    main = root/'MainActivity.kt'
    text = once(main.read_text(), 'val permitted = setOf("testWineVirgl268",',
                'val permitted = setOf("testWineVirgl269", "testWineVirgl268",')
    start = text.index('                if (call.method == "testWineVirgl255") {')
    end = text.index('\n                }\n', text.index('return@setMethodCallHandler', start)) + 19
    dispatch = text[start:end].replace('WineVirgl255', 'WineVirgl269').replace('255_WINE_D3D11_VIRGL','269_FL93')
    main.write_text(text[:start] + dispatch + '\n' + text[start:])
    screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
    anchor = '_quickEnginePanel(),'
    ui = screen.read_text()
    screen.write_text(once(ui, anchor, anchor + """
          Card(child: ListTile(
            leading: const Icon(Icons.movie),
            title: Text(t('اختبار حركة VirGL 269 (FL9_3)', 'VirGL motion test 269 (FL9_3)')),
            subtitle: Text(t('ثمانية إطارات وإعادة عرض، 10 GiB مساحة و6 GiB ذاكرة متاحة',
                'Eight frames and replay, 10 GiB disk and 6 GiB available RAM')),
            onTap: _busy ? null : () => _x11('testWineVirgl269'),
          )),
          if (_x11Result?['motion269'] is List)
            _MotionReplay269(
              key: ObjectKey(_x11Result?['motion269']),
              frames: (_x11Result!['motion269'] as List).cast<Uint8List>(),
              label: t('إعادة عرض حركة المثلث', 'Replay triangle motion'),
              caption: t('ثمانية إطارات مسجلة بعد الاختبار', 'Eight recorded frames after the test'),
            ),""") + """

class _MotionReplay269 extends StatefulWidget {
  const _MotionReplay269({super.key, required this.frames, required this.label, required this.caption});
  final List<Uint8List> frames;
  final String label;
  final String caption;
  @override
  State<_MotionReplay269> createState() => _MotionReplay269State();
}

class _MotionReplay269State extends State<_MotionReplay269> {
  int replay = 0;
  @override
  Widget build(BuildContext context) {
    if (widget.frames.length != 8 ||
        widget.frames.any((f) => f.isEmpty || f.length > 32768)) {
      return const SizedBox.shrink();
    }
    return Card(child: Column(children: [
      Text(widget.caption),
      TweenAnimationBuilder<double>(
        key: ValueKey(replay),
        tween: Tween<double>(begin: 0.0, end: 8.0),
        duration: const Duration(milliseconds: 2400),
        builder: (context, value, child) {
          final index = value.floor().clamp(0, 7).toInt();
          return Column(children: [
            Image.memory(widget.frames[index], width: 224, height: 224,
              filterQuality: FilterQuality.none, gaplessPlayback: true),
            Text('${index + 1} / 8'),
          ]);
        },
      ),
      TextButton.icon(onPressed: () => setState(() { replay++; }),
          icon: const Icon(Icons.replay), label: Text(widget.label)),
    ]));
  }
}
""")


def main():
    temp = Path(os.environ['RUNNER_TEMP'])
    dest = temp/'proof269'
    dest.mkdir()
    archive = temp/'triangle269.zip'
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == '5bf4cd944b4ed4d335d9ba714818ffbb28a6e6d31fd563081436739d94bb1ab4'
    with zipfile.ZipFile(archive) as z:
        assert sorted(z.namelist()) == ['control.rgba','pf269.exe']
        exe = z.read('pf269.exe')
        reference = z.read('control.rgba')
    assert len(reference) == 131072
    assert hashlib.sha256(reference).hexdigest() == 'eac979488eea965a7fd9d956776d5cdf97ff03904a67648644b6899afd58dd64'
    assert reference[:16384] == (temp/'winevirgl255/portable/249-d3d11-rgba.bin').read_bytes()
    (dest/'control.rgba').write_bytes(reference)
    (dest/'pf269.exe').write_bytes(exe)
    verify(dest/'pf269.exe')
    portable = temp/'winevirgl255/portable'
    boot = (portable/'gui187-bootstrap.cpio.gz').read_bytes()
    base = hashlib.sha256(boot).hexdigest()
    assert base == '39cfc0005589ead3c04a438525152b06067ee0dcf178053a4e74d30ec2c21c1e'
    original = (portable/'init-gui').read_bytes()
    assert original in gzip.decompress(boot)
    script = guest_script(original.decode()).encode()
    subprocess.run(['sh','-n'], input=script, check=True)
    (dest/'init-gui').write_bytes(script)
    extra = overlay(script, exe)
    (dest/'overlay.gz').write_bytes(extra)
    payload = boot + extra
    folder = Path('android/app/src/main/assets/diagnostic/winevirgl269')
    folder.mkdir()
    (folder/'initramfs.bin').write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    (dest/'initramfs.sha256').write_text(digest)
    integrate(digest, base)
    print('PF269_BUILD_OK', digest, hashlib.sha256(exe).hexdigest())


if __name__ == '__main__':
    main()
