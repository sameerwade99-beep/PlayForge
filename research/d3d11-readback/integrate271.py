"""Add a paint-specific ACK to the verified 270 transport, keeping test 270 intact."""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def once(text, anchor, replacement):
    assert text.count(anchor) == 1, anchor
    return text.replace(anchor, replacement)


def main():
    root = Path('android/app/src/main/kotlin/com/playforge/playforge')
    activity = root/'MainActivity.kt'
    text = activity.read_text()
    key = 'val permitted = setOf("testWineVirgl270",'
    text = once(text, key, 'val permitted = setOf("testWineVirgl271", "testWineVirgl270",')
    start = text.index('                if (call.method == "testWineVirgl270") {')
    end = text.index('\n                }\n', text.index('return@setMethodCallHandler', start)) + 19
    dispatch = text[start:end].replace('testWineVirgl270','testWineVirgl271').replace('com.playforge/virgl270','com.playforge/virgl271')
    assert dispatch.count('WineVirgl270.run(')==1
    dispatch = once(dispatch, 'val report = try {', '''val waits271 = java.util.concurrent.CopyOnWriteArrayList<Long>()
                            val report = try {''')
    dispatch = once(dispatch, 'val ack = java.util.concurrent.CountDownLatch(1)', '''val sent271 = System.nanoTime()
                                        val ack = java.util.concurrent.CountDownLatch(1)''')
    dispatch = once(dispatch, 'ack.await(2,java.util.concurrent.TimeUnit.SECONDS) && valid.get()', '''val painted = ack.await(2,java.util.concurrent.TimeUnit.SECONDS) && valid.get()
                                        if (painted) waits271.add((System.nanoTime()-sent271)/1000)
                                        painted''')
    dispatch = once(dispatch, 'runOnUiThread { result.success(report) }', r'''val ok271 = report["status"] == "ok" && waits271.size == 8
                            val original271 = report["message"].toString()
                            val message271 = buildString {
                                append(if (ok271) "PLAYFORGE_ANDROID_271_PAINT_OK" else "PLAYFORGE_ANDROID_271_PAINT_FAILED")
                                append("\nFlutter paint ACK=${waits271.size}/8; round trips us=$waits271\n")
                                append("Draw callbacks during QEMU. No panel scan-out or FPS measurement.\n")
                                append(original271.substringAfter('\n', original271))
                            }
                            val reply271 = mutableMapOf<String,Any>("message" to message271,
                                "status" to if (ok271) "ok" else "failed")
                            if (ok271) report["motion269"]?.let { reply271["paint271"] = it }
                            runOnUiThread { result.success(reply271) }''')
    activity.write_text(text[:start] + dispatch + '\n' + text[start:])
    screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')
    ui = "import 'dart:ui' as ui271;\n" + screen.read_text()
    key = '  String? _x11Operation;'
    ui = once(ui, key, key + '\n' + (HERE/'paint271.dart').read_text())
    key = '_quickEnginePanel(),'
    ui = once(ui,key,key + """
          Card(child: Column(children: [
            ListTile(
              leading: const Icon(Icons.brush),
              title: Text(t('اختبار رسم VirGL 271', 'VirGL paint test 271')),
              subtitle: Text(t('أبقِ البطاقة ظاهرة حتى اكتمال الإطارات الثمانية',
                  'Keep this card visible for all eight frames')),
              onTap: _busy ? null : _start271,
            ),
            if (_x11Operation == 'testWineVirgl271') ...[
              Text(_paint271 == null ? t('تجهيز Wine', 'Preparing Wine') : '${(_count271 + 1).clamp(1, 8)} / 8'),
              SizedBox.square(dimension: 256, child: _paint271 == null
                  ? const Center(child: CircularProgressIndicator())
                  : CustomPaint(painter: _paint271)),
            ],
            if (_x11Result?['paint271'] is List)
              _MotionReplay269(
                key: ObjectKey(_x11Result?['paint271']),
                frames: (_x11Result!['paint271'] as List).cast<Uint8List>(),
                label: t('إعادة عرض الإطارات', 'Replay captured frames'),
                caption: t('تسجيل 271 بعد اكتمال الاختبار', '271 recording after completion'),
              ),
          ])),""")
    ui = once(ui,'Image.memory(widget.frames[index], width: 224, height: 224,',
              'Image.memory(widget.frames[index], width: 256, height: 256, fit: BoxFit.fill,')
    screen.write_text(ui + (HERE/'canvas271.dart').read_text())


if __name__ == '__main__':
    main()
