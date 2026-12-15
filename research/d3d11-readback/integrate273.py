"""Compare incremental decoding against 272 with identical guest and pixel checks."""
from pathlib import Path


def once(text, key, value):
    assert text.count(key) == 1, key
    return text.replace(key, value)


def main():
    root = Path('android/app/src/main/kotlin/com/playforge/playforge')
    src = (root/'WineVirgl272.kt').read_text()
    i = src.index('    // Only publish a frame')
    j = src.index('    private val nativePins', i)
    src = src[:i] + Path(__file__).with_name('stream273.kt').read_text() + src[j:]
    for name in ('WineVirgl', 'live', 'Stream', 'motion', 'ANDROID_'):
        src = src.replace(name+'272',name+'273')
    src = once(src, 'val live273 =', '''val replay = ArrayList<ByteArray>(32)
            val live273 =''')
    src = once(src, 'p.isAlive && publish(index, encodeFrames(rgba).single())', '''val png = encodeFrames(rgba).single()
                p.isAlive && publish(index, png) && replay.add(png)''')
    src = once(src, 'live273.accepted == 32', 'live273.decodedBytes == 524288 && replay.size == 32 && live273.accepted == 32')
    src = once(src, '"motion273" to encodeFrames(raw)', '"motion273" to replay')
    src = once(src, 'append("Guest clear', r'''append("Live decode bytes=${live273.decodedBytes} decode+copy us=${live273.decodeNs/1000} guest=PF272\n")
                append("Guest clear''')
    (root/'WineVirgl273.kt').write_text(src)
    activity = root/'MainActivity.kt'
    key = 'val permitted = setOf("testWineVirgl272",'
    text = once(activity.read_text(), key, 'val permitted = setOf("testWineVirgl273", "testWineVirgl272",')
    start = text.index('                if (call.method == "testWineVirgl272") {')
    end = text.index('\n                }\n', text.index('return@setMethodCallHandler', start)) + 19
    activity.write_text(text[:start] + text[start:end].replace('272','273') + '\n' + text[start:])
    screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
    ui = screen.read_text()
    i = ui.index('  _Frame271? _paint272;')
    j = ui.index('  _Frame271? _paint271;', i)
    ui = ui[:i] + ui[i:j].replace('272','273') + ui[i:]
    i = ui.index('_quickEnginePanel(),') + len('_quickEnginePanel(),')
    j = ui.index('          ])),', i) + len('          ])),')
    card = ui[i:j].replace('272','273').replace('VirGL paint test 273','VirGL incremental test 273')
    card = card.replace('اختبار رسم VirGL 273','اختبار البث التدريجي VirGL 273')
    assert '_start273' in card
    screen.write_text(ui[:i] + card + ui[i:])


if __name__ == '__main__':
    main()
