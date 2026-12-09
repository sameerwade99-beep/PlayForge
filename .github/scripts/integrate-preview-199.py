from pathlib import Path
import re
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
p=root/"MainActivity.kt"
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,(a[:140],s.count(a))
    s=s.replace(a,b)
edit('private val game198Request = 7229','private val game198Request = 7229\n    private val game199Request = 7230')
edit('&& requestCode != game198Request) return','&& requestCode != game198Request && requestCode != game199Request) return')
edit('game198Request -> importGame198(uri)','game198Request -> importGame198(uri)\n                    game199Request -> importGame199(uri)')
edit('"testWineGame198", "sendGameForward191"','"testWineGame198", "importGame199", "testWineGame199", "ackGame199", "sendGameForward191"')
edit('if (call.method == "importGame198" ||','if (call.method == "importGame199" || call.method == "importGame198" ||')
edit('"importGame198" -> game198Request','"importGame198" -> game198Request\n                            "importGame199" -> game199Request')
edit('|| call.method == "testWineGame198") {','|| call.method == "testWineGame198" || call.method == "testWineGame199") {')
edit('val gameHold = call.method == "testWineGame198"','val gameStream199 = call.method == "testWineGame199"\n                    val gameHold = call.method == "testWineGame198" || gameStream199')
edit('.setMessage(if (gameHold) "Five bounded holds:', '.setMessage(if (gameStream199) "Offline: 20 verified live scenes, then five bounded touch holds (0.35–1.2 seconds). Stay in app. No continuous play, network or FPS claim. / عشرون إطارا ثم خمس حركات محدودة باللمس. ابق داخل التطبيق." else if (gameHold) "Five bounded holds:')
edit('gamePanel, gameChoice, gameHold) else null','gamePanel, gameChoice, gameHold, gameStream199) else null')
edit('if (call.method == "pollWineGui180Live") {','''if (call.method == "ackGame199") {
                    val args = call.arguments as? Map<*, *>
                    val index = args?.get("index") as? Int
                    val accepted = synchronized(linuxBootLock) {
                        args?.size == 1 && index != null && index in 0..19 &&
                            linuxBootForeground && linuxBootProcess?.isAlive == true &&
                            wine11Live180Session?.ackGame199(index) == true
                    }
                    result.success(mapOf("status" to if (accepted) "accepted" else "not_ready"))
                    return@setMethodCallHandler
                }
                if (call.method == "pollWineGui180Live") {''')
a=s.index('    private val game198Bytes =')
b=s.index('    private fun encodeGame189Png(',a)
clone=s[a:b].replace('game198','game199').replace('Game198','Game199').replace('gui198-press-release-bootstrap','gui199-bounded-frame-stream-bootstrap').replace('GAME_198','GAME_199').replace('Game 198','Game 199').replace('23727555L','23730392L').replace('4769e1c6850baf9fcf5e485dcde81286fc970945846c47acb7304034653f4988','be69992be7ca17de2146074900c2531d9307ac83d98ed65d2d2ee35c69a0ba49')
assert '23730392L' in clone and 'game199Source()' in clone
s=s[:b]+clone+s[b:]
edit('val gameSource = if (gameHold) game198Source()', 'val gameStream199 = live?.gameStream199 == true\n              val gameSource = if (gameStream199) game199Source().also { verifyGame199Source(it) } else if (gameHold) game198Source()')
edit('val gameBytes = if (gameHold) game198Bytes','val gameBytes = if (gameStream199) game199Bytes else if (gameHold) game198Bytes')
edit('val gameSha = if (gameHold) game198Sha','val gameSha = if (gameStream199) game199Sha else if (gameHold) game198Sha')
# Scope the output budget to the Wine RAW boot function only.
a=s.index('    private fun testWineRaw170(')
b=s.index('    override fun onActivityResult',a)
boot=s[a:b]
old='if (output.size() + n > 1048576) {'
assert boot.count(old)==1,('Wine RAW report limit',boot.count(old))
s=s[:a]+boot.replace(old,'if (output.size() + n > (if (gameStream199) 8388608 else 1048576)) {')+s[b:]
edit('val gamePixels = if (game && complete','var game199Verified = false\n              val gamePixels = if (game && complete')
edit('''val replay = GameFrame190Stream()
                          val frames = report.lineSequence().mapNotNull { replay.accept(it)?.pixels }.toList()
                          check(replay.finish(exit, complete))
                          check(checkNotNull(live).finishGame190(exit, complete, frames))''','''val frames = if (gameStream199) {
                              check(checkNotNull(live).finishGame199(exit, complete, report))
                              emptyList<IntArray>()
                          } else {
                              val replay = GameFrame190Stream()
                              val decoded = report.lineSequence().mapNotNull { replay.accept(it)?.pixels }.toList()
                              check(replay.finish(exit, complete))
                              check(checkNotNull(live).finishGame190(exit, complete, decoded))
                              decoded
                          }''')
edit('                          frames\n                      } else GameFrame189Decoder.decode(report)','                          if (gameStream199) game199Verified = true\n                          frames\n                      } else GameFrame189Decoder.decode(report)')
edit('val gameVerified = !game || gamePixels.size == GameFrame189Decoder.COUNT','val gameVerified = !game || (if (gameStream199) game199Verified else gamePixels.size == GameFrame189Decoder.COUNT)')
edit('''val captured = gamePixels.map { encodeGame189Png(it) }
                          check(captured.sumOf { it.size } <= 5 * 1048576)
                          checkNotNull(live).gameFrames = captured
                          if (gameLive) {''','''if (gameStream199) {
                              phases.add("PLAYFORGE_ANDROID_GAME_199_NATIVE_OK")
                              phases.add("Game 199 acknowledged frames: " + checkNotNull(live).game199Accepted() + "/20")
                          } else {
                              val captured = gamePixels.map { encodeGame189Png(it) }
                              check(captured.sumOf { it.size } <= 5 * 1048576)
                              checkNotNull(live).gameFrames = captured
                          }
                          if (!gameStream199 && gameLive) {''')
edit('} else phases.add("PLAYFORGE_ANDROID_GAME_189_OK\\n5 verified actual Freedoom scenes after natural exit; not live game FPS.")','} else if (!gameStream199) phases.add("PLAYFORGE_ANDROID_GAME_189_OK\\n5 verified actual Freedoom scenes after natural exit; not live game FPS.")')
edit('val gameHold: Boolean = false) {','val gameHold: Boolean = false, val gameStream199: Boolean = false) {')
edit('require(!gameHold ||','require(!gameStream199 || gameHold); require(!gameHold ||')
edit('private val game190Parser = if (gameLive) GameFrame190Stream() else null','''private val game190Parser = if (gameLive && !gameStream199) GameFrame190Stream() else null
        private val frame199 = if (gameStream199) GameFrame199Session { encodeGame189Png(it) } else null
        fun game199Accepted(): Int = frame199?.acceptedCount() ?: 0
        fun ackGame199(index: Int): Boolean = !cancelled && frame199?.acknowledge(index, true, true) == true
        fun finishGame199(exit: Int, complete: Boolean, report: String): Boolean =
            !cancelled && frame199?.finish(exit, complete, report.lineSequence()) == true
        private fun pollGame199(): Map<String, Any> {
            if (cancelled) return emptyMap()
            val p = frame199?.poll(true, true) ?: return emptyMap()
            return mapOf("game199Frame" to p.bytes, "game199Index" to p.index, "guestRunning" to true)
        }''')
edit('game190Parser?.accept(text)?.let { frame ->','frame199?.accept(text)\n                game190Parser?.accept(text)?.let { frame ->')
edit('+ pollGame190() +','+ pollGame190() + pollGame199() +')
anchor='GameControl198Evidence(movementGate198::requestedDirection, movementGate198::releaseSent)'
assert s.count(anchor)==2,s.count(anchor)
s=s.replace(anchor,'GameControl198Evidence(movementGate198::requestedDirection, movementGate198::releaseSent, if (gameStream199) 8388608 else 1048576)')
q=root/"GameControl198Evidence.kt"
c=q.read_text()
old='private val releaseSent: (Int) -> Boolean) {'
assert c.count(old)==1
c=c.replace(old,'private val releaseSent: (Int) -> Boolean, private val reportLimit: Int = 1048576) {\n    init { require(reportLimit == 1048576 || reportLimit == 8388608) }')
assert c.count('require(bytes <= MAX_REPORT)')==1
c=c.replace('require(bytes <= MAX_REPORT)','require(bytes <= reportLimit)').replace('        private const val MAX_REPORT = 1048576\n','')
q.write_text(c)
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
def u(a,b):
    global d
    assert d.count(a)==1,(a[:140],d.count(a))
    d=d.replace(a,b)
for var,quote in [('operation',"'"),('_x11Operation',"'"),('_x11Operation','"')]:
    a=f"{var} == {quote}testWineGame198{quote}"
    d,n=re.subn(r"([^\n]*\|\| "+re.escape(a)+r")\)",lambda m:m[1]+f" || {var} == {quote}testWineGame199{quote})",d)
    assert n>0,(var,quote)
u('  int _game190Index = -1;','  int _game190Index = -1;\n  Uint8List? _game199Frame;\n  int _game199Index = -1;')
u('      _game190Index = -1;','      _game190Index = -1;\n      _game199Frame = null;\n      _game199Index = -1;')
u("final index = packet['index'];","""final index = packet['index'];
                    final game199Frame = packet['game199Frame'];
                    final game199Index = packet['game199Index'];
                    if (mounted && liveActive && operation == 'testWineGame199' &&
                        packet['guestRunning'] == true && game199Index is int &&
                        game199Index == _game199Index + 1 && game199Index < 20 &&
                        game199Frame is Uint8List && game199Frame.isNotEmpty && game199Frame.length <= 1048576) {
                      final ack = await RuntimeBridge.x11('ackGame199', {'index': game199Index});
                      if (mounted && liveActive && ack['status'] == 'accepted') {
                        setState(() { _game199Frame = game199Frame; _game199Index = game199Index; });
                      }
                    }""")
d,n=re.subn(r"operation == 'testWineGame198'(?!\s*\|\|)", "(operation == 'testWineGame198' || operation == 'testWineGame199')",d)
assert n>=2,n
u("final gameOk = _game190Index == 4 && prior.split('\\n').contains('PLAYFORGE_ANDROID_GAME_190_NATIVE_OK') && ok;","""final gameOk = operation == 'testWineGame199'
                          ? _game199Index == 19 && prior.split('\\n').contains('PLAYFORGE_ANDROID_GAME_199_NATIVE_OK') && ok
                          : _game190Index == 4 && prior.split('\\n').contains('PLAYFORGE_ANDROID_GAME_190_NATIVE_OK') && ok;""")
u("final gameMarker = gameOk ? 'PLAYFORGE_ANDROID_GAME_190_LIVE_OK' : 'PLAYFORGE_ANDROID_GAME_190_LIVE_INCOMPLETE';","""final gameMarker = operation == 'testWineGame199'
                          ? (gameOk ? 'PLAYFORGE_ANDROID_GAME_199_LIVE_OK' : 'PLAYFORGE_ANDROID_GAME_199_LIVE_INCOMPLETE')
                          : (gameOk ? 'PLAYFORGE_ANDROID_GAME_190_LIVE_OK' : 'PLAYFORGE_ANDROID_GAME_190_LIVE_INCOMPLETE');""")
u("Game frames accepted by Flutter: ${_game190Index + 1}/5","Game frames accepted by Flutter: ${operation == 'testWineGame199' ? _game199Index + 1 : _game190Index + 1}/${operation == 'testWineGame199' ? 20 : 5}")
u("onTap: _busy ? null : () => _x11('testWineGame198'),\n          )),","""onTap: _busy ? null : () => _x11('testWineGame198'),
          )),
          Card(child: ListTile(
            title: Text(t('استيراد ملف الإطارات 199', 'Import reviewed frame stream 199')),
            subtitle: const Text('gui199-bounded-frame-stream-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame199'),
          )),
          Card(child: ListTile(
            title: Text(t('اختبار عرض 20 إطارا والتحكم 199', 'Test 20 live frames and bounded control 199')),
            subtitle: Text(t('عشرون إطارا ثم خمس حركات محدودة. دون شبكة.', 'Twenty scenes then five bounded holds. Offline.')),
            onTap: _busy ? null : () => _x11('testWineGame199'),
          )),""")
u("          if (_x11Result != null) _diagnosticReport(),","""          if (_x11Operation == 'testWineGame199' && _game199Frame != null)
            Card(child: Column(children: [
              Text(t('إطارات اللعبة المستلمة أثناء الاختبار', 'Game frames accepted during the test')),
              Image.memory(_game199Frame!, fit: BoxFit.contain, gaplessPlayback: true, filterQuality: FilterQuality.none),
              Text('GAME ${_game199Index + 1} / 20'),
            ])),
          if (_x11Result != null) _diagnosticReport(),""")
ui.write_text(d)
assert 'PLAYFORGE_ANDROID_GAME_199_LIVE_OK' in d
assert 'PLAYFORGE_ANDROID_GAME_198_HOLD_OK' in d
assert 'game199Source().also { verifyGame199Source(it) }' in s
assert 'GameFrame190Stream()' in s
print("PLAYFORGE_199_ANDROID_INTEGRATION_SCOPE_OK")
