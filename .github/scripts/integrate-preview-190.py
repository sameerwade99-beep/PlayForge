from pathlib import Path
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,(a[:180],s.count(a))
    s=s.replace(a,b)
edit('private val game189Request = 7223','private val game189Request = 7223\n    private val game190Request = 7224')
edit('&& requestCode != game189Request) return','&& requestCode != game189Request && requestCode != game190Request) return')
edit('game189Request -> importGame189(uri)','game189Request -> importGame189(uri)\n                    game190Request -> importGame190(uri)')
edit('"importGame189", "testWineGame189", "sendWineGui185FixedClick"','"importGame189", "testWineGame189", "importGame190", "testWineGame190", "sendWineGui185FixedClick"')
edit('if (call.method == "importGame189" ||','if (call.method == "importGame190" || call.method == "importGame189" ||')
edit('"importGame189" -> game189Request','"importGame189" -> game189Request\n                            "importGame190" -> game190Request')
edit('|| call.method == "testWineGame189") {','|| call.method == "testWineGame189" || call.method == "testWineGame190") {')
edit('val game = call.method == "testWineGame189"','val gameLive = call.method == "testWineGame190"\n                    val game = call.method == "testWineGame189" || gameLive')
edit('.setMessage(if (game) "Start authorizes one fixed automatic diagnostic click,','.setMessage(if (gameLive) "Start authorizes one fixed diagnostic click and five bounded live Freedoom scenes. Offline fixed demo only; no general input, FPS measurement or network. Stay in app. / عرض تجريبي محدود دون شبكة أو تحكم عام." else if (game) "Start authorizes one fixed automatic diagnostic click,')
edit('fragment, pointer, external, game) else null','fragment, pointer, external, game, gameLive) else null')
a=s.index('    private val game189Bytes =')
b=s.index('    private fun encodeGame189Png(',a)
clone=s[a:b].replace('game189','game190').replace('Game189','Game190').replace('gui189','gui190').replace('GAME_189','GAME_190').replace('Game 189','Game 190').replace('23613273L','23613298L').replace('753a897f7e2a5bd883da913592e166ae3ed16a3fd87312cac584f0c9902a030a','784c5061bc90138abd17649252eb1c676882dd4def0b7370b388719261cb2713')
s=s[:b]+clone+s[b:]
edit('val gameSource = if (game) game189Source().also { verifyGame189Source(it) } else null','val gameLive = live?.gameLive == true\n              val gameSource = if (gameLive) game190Source().also { verifyGame190Source(it) } else if (game) game189Source().also { verifyGame189Source(it) } else null\n              val gameBytes = if (gameLive) game190Bytes else game189Bytes\n              val gameSha = if (gameLive) game190Sha else game189Sha')
edit('if (game) game189Bytes else if (external)','if (game) gameBytes else if (external)')
edit('if (game) game189Sha else if (external)','if (game) gameSha else if (external)')
edit('checkNotNull(gameSource).inputStream().use { candidateComponentHash(it, game189Bytes) } == game189Sha','checkNotNull(gameSource).inputStream().use { candidateComponentHash(it, gameBytes) } == gameSha')
edit('try { GameFrame189Decoder.decode(report) }','''try {
                      if (gameLive) {
                          val replay = GameFrame190Stream()
                          val frames = report.lineSequence().mapNotNull { replay.accept(it)?.pixels }.toList()
                          check(replay.finish(exit, complete))
                          check(checkNotNull(live).finishGame190(exit, complete, frames))
                          frames
                      } else GameFrame189Decoder.decode(report)
                  }''')
edit('phases.add("PLAYFORGE_ANDROID_GAME_189_OK\\n5 verified actual Freedoom scenes after natural exit; not live game FPS.")','''if (gameLive) {
                              val count = checkNotNull(live).game190DeliveredCount()
                              phases.add("Game frames handed to Flutter while QEMU alive: $count/5")
                              phases.add(if (count == 5) "PLAYFORGE_ANDROID_GAME_190_NATIVE_OK" else "PLAYFORGE_ANDROID_GAME_190_NATIVE_INCOMPLETE")
                          } else phases.add("PLAYFORGE_ANDROID_GAME_189_OK\\n5 verified actual Freedoom scenes after natural exit; not live game FPS.")''')
edit('val game: Boolean = false) {','val game: Boolean = false, val gameLive: Boolean = false) {')
edit('var gameFrames: List<ByteArray> = emptyList()','''var gameFrames: List<ByteArray> = emptyList()
        private val game190Parser = if (gameLive) GameFrame190Stream() else null
        private val game190Pending = mutableListOf<ByteArray>()
        private var game190Delivered = 0
        @Synchronized fun game190DeliveredCount(): Int = game190Delivered
        @Synchronized fun finishGame190(exit: Int, complete: Boolean, replay: List<IntArray>): Boolean {
            return checkNotNull(game190Parser).finish(exit, complete) &&
                replay.size == 5 && game190Pending.size == 5 &&
                replay.indices.all { game190Pending[it].contentEquals(encodeGame189Png(replay[it])) }
        }
        @Synchronized private fun pollGame190(): Map<String, Any> {
            if (cancelled || game190Delivered >= game190Pending.size) return emptyMap()
            val i = game190Delivered++
            return mapOf("gameFramePng" to game190Pending[i], "gameIndex" to i, "guestRunning" to true)
        }''')
edit('require(!game || external); require(frameCount','require(!gameLive || game); require(!game || external); require(frameCount')
# The reader's line reset is unique inside the specific session; do not change other parsers.
a=s.index('private inner class Wine11Live180Session')
b=s.index('private fun decodeGui174Frame',a)
part=s[a:b]
assert part.count('line.reset()')==1
part=part.replace('line.reset()','''line.reset()
                game190Parser?.accept(text)?.let { frame ->
                    val png = encodeGame189Png(frame.pixels)
                    synchronized(this) {
                        check(!cancelled && frame.index == game190Pending.size && game190Pending.size < 5)
                        check(game190Pending.sumOf { it.size } + png.size <= 5 * 1048576)
                        game190Pending.add(png)
                    }
                }''')
assert part.count('return mapOf("status" to "waiting", "fixedInputReady"')==1
part=part.replace('return mapOf("status" to "waiting", "fixedInputReady" to (pointer && inputReady && !inputRequested && delivered == 1 && !cancelled))','return mapOf("status" to "waiting", "fixedInputReady" to (pointer && inputReady && !inputRequested && delivered == 1 && !cancelled)) + pollGame190()')
s=s[:a]+part+s[b:]
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
def u(a,b):
    global d
    assert d.count(a)==1,(a[:180],d.count(a))
    d=d.replace(a,b)
for a,b in [("operation == 'testWineGame189'","(operation == 'testWineGame189' || operation == 'testWineGame190')"),("_x11Operation == 'testWineGame189'","(_x11Operation == 'testWineGame189' || _x11Operation == 'testWineGame190')"),('_x11Operation == "testWineGame189"','(_x11Operation == "testWineGame189" || _x11Operation == "testWineGame190")')]:
    assert a in d
    d=d.replace(a,b)
u('  int _liveFrameIndex = -1;','  int _liveFrameIndex = -1;\n  Uint8List? _game190Frame;\n  int _game190Index = -1;')
u('      _liveFrameIndex = -1;','      _liveFrameIndex = -1;\n      _game190Frame = null;\n      _game190Index = -1;')
u("final index = packet['index'];","""final index = packet['index'];
                    final gameFrame = packet['gameFramePng'];
                    final gameIndex = packet['gameIndex'];
                    if (mounted && liveActive && operation == 'testWineGame190' &&
                        packet['guestRunning'] == true && gameIndex is int &&
                        gameIndex == _game190Index + 1 && gameIndex < 5 &&
                        gameFrame is Uint8List && gameFrame.isNotEmpty && gameFrame.length <= 1048576) {
                      setState(() { _game190Frame = gameFrame; _game190Index = gameIndex; });
                    }""")
u("final prior = result['message']?.toString() ?? '';","final prior = result['message']?.toString() ?? '';")
# The existing diagnostic result marker is preserved. Append a separate game marker after the GUI marker.
a="Delivery timing only; not display scan-out or game FPS.';"
u(a,a+r'''
                      if (operation == 'testWineGame190') {
                        final gameOk = _game190Index == 4 && prior.split('\n').contains('PLAYFORGE_ANDROID_GAME_190_NATIVE_OK') && ok;
                        final gameMarker = gameOk ? 'PLAYFORGE_ANDROID_GAME_190_LIVE_OK' : 'PLAYFORGE_ANDROID_GAME_190_LIVE_INCOMPLETE';
                        result['message'] = "${result['message']}\nGame frames accepted by Flutter: ${_game190Index + 1}/5\n$gameMarker";
                      }'''.replace(r'${','${'))
a="onTap: _busy ? null : () => _x11('testWineGame189'),\n          )),"
u(a,a+"""
          Card(child: ListTile(
            leading: const Icon(Icons.file_open),
            title: Text(t('استيراد ملف Freedoom 190', 'Import reviewed Freedoom 190 bootstrap')),
            subtitle: Text(t('اختر الملف الأصلي gui190-bootstrap.cpio.gz فقط.', 'Select exact gui190-bootstrap.cpio.gz only.')),
            onTap: _busy ? null : () => _x11('importGame190'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.sports_esports),
            title: Text(t('اختبار عرض Freedoom المباشر 190', 'Test live Freedoom scenes 190')),
            subtitle: Text(t('خمس لقطات أثناء التشغيل، دون تحكم عام أو قياس FPS.', 'Five bounded scenes during execution; no general input or FPS claim.')),
            onTap: _busy ? null : () => _x11('testWineGame190'),
          )),""")
u('if (_x11Result != null) _diagnosticReport(),',"""if (_x11Operation == 'testWineGame190' && _game190Frame != null)
            Card(child: Padding(padding: const EdgeInsets.all(16), child: Column(children: [
              Text(t('مشاهد اللعبة أثناء تشغيل الاختبار', 'Actual game scenes during diagnostic')),
              Image.memory(_game190Frame!, fit: BoxFit.contain, gaplessPlayback: true, filterQuality: FilterQuality.none),
              Text('GAME ${_game190Index + 1} / 5'),
            ]))),
          if (_x11Result != null) _diagnosticReport(),""".replace(r'${','${'))
ui.write_text(d)
assert 'game190Source().also { verifyGame190Source(it) }' in s
assert 'GameFrame189Decoder.decode(report)' in s
assert 'PLAYFORGE_ANDROID_GAME_190_LIVE_OK' in d
print("PLAYFORGE_190_INTEGRATION_SCOPE_OK")
