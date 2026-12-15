"""Compare raw RGBA delivery against 273 with identical guest and pixel checks."""
from pathlib import Path


def once(text, key, value):
    assert text.count(key) == 1, key
    return text.replace(key, value)


def main():
    root = Path('android/app/src/main/kotlin/com/playforge/playforge')
    src = (root/'WineVirgl273.kt').read_text()
    # Keep PF272 guest evidence and the final independent pixel comparison.
    src = src.replace('WineVirgl273','WineVirgl274').replace('ANDROID_273','ANDROID_274')
    src = once(src, 'val replay = ArrayList<ByteArray>(32)', 'var deliveredBytes = 0')
    src = once(src, """val png = encodeFrames(rgba).single()
                p.isAlive && publish(index, png) && replay.add(png)""", """if (rgba.size == 16384 && p.isAlive && publish(index, rgba)) {
                    deliveredBytes += rgba.size
                    true
                } else false""")
    src = once(src, 'replay.size == 32', 'deliveredBytes == 524288')
    src = once(src, '"motion273" to replay', '"motion274" to encodeFrames(raw)')
    src = once(src, 'append("Live decode', r'''append("Flutter raw RGBA bytes=$deliveredBytes (PNG replay after checks)\n")
                append("Live decode''')
    (root/'WineVirgl274.kt').write_text(src)
    activity = root/'MainActivity.kt'
    key = 'val permitted = setOf("testWineVirgl273",'
    text = once(activity.read_text(), key, 'val permitted = setOf("testWineVirgl274", "testWineVirgl273",')
    start = text.index('                if (call.method == "testWineVirgl273") {')
    end = text.index('\n                }\n', text.index('return@setMethodCallHandler', start)) + 19
    activity.write_text(text[:start] + text[start:end].replace('273','274') + '\n' + text[start:])
    screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
    ui = screen.read_text()
    i = ui.index('  _Frame271? _paint273;')
    j = ui.index('  _Frame271? _paint272;', i)
    handler = ui[i:j].replace('273','274')
    a = handler.index('      final png =')
    b = handler.index('      if (!active', a)
    handler = handler[:a] + '''      final bytes = args[1] as Uint8List;
      if (bytes.length != 16384) return -1;
      final image = await _decode274(bytes);
''' + handler[b:]
    ui = ui[:i] + handler + ui[i:] + Path(__file__).with_name('raw274.dart').read_text()
    i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
    j = ui.index('          ])),', i) + len('          ])),')
    card = ui[i:j].replace('273','274').replace('VirGL incremental test 274','VirGL RGBA test 274')
    card = card.replace('اختبار البث التدريجي VirGL 274','اختبار RGBA عبر VirGL 274')
    assert '_start274' in card
    screen.write_text(ui[:i] + card + ui[i:])


if __name__ == '__main__':
    main()
