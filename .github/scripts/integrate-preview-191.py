from pathlib import Path
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,(a[:160],s.count(a))
    s=s.replace(a,b)
edit('private val game190Request = 7224','private val game190Request = 7224\n    private val game191Request = 7225')
edit('&& requestCode != game190Request) return','&& requestCode != game190Request && requestCode != game191Request) return')
edit('game190Request -> importGame190(uri)','game190Request -> importGame190(uri)\n                    game191Request -> importGame191(uri)')
edit('"importGame190", "testWineGame190", "sendWineGui185FixedClick"','"importGame190", "testWineGame190", "importGame191", "testWineGame191", "sendGameForward191", "sendWineGui185FixedClick"')
edit('if (call.method == "importGame190" ||','if (call.method == "importGame191" || call.method == "importGame190" ||')
edit('"importGame190" -> game190Request','"importGame190" -> game190Request\n                            "importGame191" -> game191Request')
edit('|| call.method == "testWineGame190") {','|| call.method == "testWineGame190" || call.method == "testWineGame191") {')
edit('val gameLive = call.method == "testWineGame190"','val gameControl = call.method == "testWineGame191"\n                    val gameLive = call.method == "testWineGame190" || gameControl')
edit('.setMessage(if (gameLive) "Start authorizes','.setMessage(if (gameControl) "Fixed offline test: automatic diagnostic click and five demo scenes, then tap Forward once when ready. No general input, network or FPS. Stay in app. / اضغط تقدم مرة واحدة عند الجاهزية." else if (gameLive) "Start authorizes')
edit('fragment, pointer, external, game, gameLive) else null','fragment, pointer, external, game, gameLive, gameControl) else null')
edit('if (call.method == "sendWineGui185FixedClick") {','''if (call.method == "sendGameForward191") {
                    val accepted = synchronized(linuxBootLock) {
                        call.arguments == null && linuxBootForeground && linuxBootProcess?.isAlive == true &&
                            wine11Live180Session?.requestGameForward191() == true
                    }
                    result.success(mapOf("status" to if (accepted) "accepted" else "not_ready"))
                    return@setMethodCallHandler
                }
                if (call.method == "sendWineGui185FixedClick") {''')
a=s.index('    private val game190Bytes =')
b=s.index('    private fun encodeGame189Png(',a)
clone=s[a:b].replace('game190','game191').replace('Game190','Game191').replace('gui190-bootstrap','gui191-control-evidence-bootstrap').replace('GAME_190','GAME_191').replace('Game 190','Game 191').replace('23613298L','23725938L').replace('784c5061bc90138abd17649252eb1c676882dd4def0b7370b388719261cb2713','0e832a5faecdf914323f83356e0d79d2c2384cd572c9eb7e6be034bb6b9bc52e')
assert '23725938L' in clone
s=s[:b]+clone+s[b:]
edit('val gameSource = if (gameLive) game190Source().also { verifyGame190Source(it) }','val gameControl = live?.gameControl == true\n              val gameSource = if (gameControl) game191Source().also { verifyGame191Source(it) } else if (gameLive) game190Source().also { verifyGame190Source(it) }')
edit('val gameBytes = if (gameLive) game190Bytes else game189Bytes','val gameBytes = if (gameControl) game191Bytes else if (gameLive) game190Bytes else game189Bytes')
edit('val gameSha = if (gameLive) game190Sha else game189Sha','val gameSha = if (gameControl) game191Sha else if (gameLive) game190Sha else game189Sha')
edit('check(checkNotNull(live).finishGame190(exit, complete, frames))','''check(checkNotNull(live).finishGame190(exit, complete, frames))
                          if (gameControl) {
                              val proof = checkNotNull(live).finishControl191(exit, complete, report)
                              phases.add("PLAYFORGE_ANDROID_GAME_191_MOVEMENT_OK")
                              phases.add("Forward tics: " + proof.forwardTics + "/" + proof.totalTics)
                              phases.add("Before RGB SHA256: " + proof.before)
                              phases.add("After RGB SHA256: " + proof.after)
                              phases.add("Record SHA256: " + proof.recordSha256)
                          }''')
edit('val gameLive: Boolean = false) {','val gameLive: Boolean = false, val gameControl: Boolean = false) {')
edit('require(!gameLive || game);','require(!gameControl || gameLive); require(!gameLive || game);')
edit('private val game190Parser = if (gameLive) GameFrame190Stream() else null','''private val game190Parser = if (gameLive) GameFrame190Stream() else null
        private val control191 = if (gameControl) GameControl191Evidence() else null
        private val forwardGate191 = GameForward191Gate()
        private var controlBefore191: ByteArray? = null
        private var controlBeforeHanded191 = false
        var controlFrames191: List<ByteArray> = emptyList()
            private set
        @Synchronized fun requestGameForward191(): Boolean {
            if (!gameControl || cancelled || !controlBeforeHanded191) return false
            return forwardGate191.request(true, true)
        }
        @Synchronized private fun pollControl191(): Map<String, Any> {
            if (!gameControl || cancelled) return emptyMap()
            val before = controlBefore191 ?: return emptyMap()
            val first = !controlBeforeHanded191
            if (first) {
                forwardGate191.markBeforeAccepted()
                controlBeforeHanded191 = true
            }
            val packet = mutableMapOf<String, Any>("controlForwardReady" to forwardGate191.canRequest(true,true))
            if (first) packet["controlBeforePng"] = before
            return packet
        }
        fun finishControl191(exit: Int, complete: Boolean, report: String): GameControl191Evidence.Proof {
            check(gameControl && !cancelled && forwardGate191.confirmed() && controlBeforeHanded191)
            val parser = checkNotNull(control191)
            val proof = parser.finish(exit, complete)
            val replay = GameControl191Evidence()
            report.lineSequence().forEach(replay::accept)
            check(replay.finish(exit,complete)==proof)
            val before = encodeGame189Png(parser.frameAfterFinish(true))
            val after = encodeGame189Png(parser.frameAfterFinish(false))
            check(checkNotNull(controlBefore191).contentEquals(before))
            check(before.contentEquals(encodeGame189Png(replay.frameAfterFinish(true))))
            check(after.contentEquals(encodeGame189Png(replay.frameAfterFinish(false))))
            controlFrames191 = listOf(before, after)
            return proof
        }
        private fun controlForeground191(): Boolean = synchronized(linuxBootLock) { linuxBootForeground }
        private fun runGameForward191(child: Process, socket: android.net.LocalSocket) {
            val expected = "PF_ARMED_GAME_191\\n".toByteArray(Charsets.US_ASCII)
            val fd = checkNotNull(socket.fileDescriptor)
            val pfd = android.system.StructPollfd().apply { this.fd = fd; events = android.system.OsConstants.POLLIN.toShort() }
            val byte = ByteArray(1)
            val deadline = android.os.SystemClock.elapsedRealtime() + 100000L
            var index = 0
            while (index < expected.size) {
                check(child.isAlive && !cancelled && controlForeground191() && android.os.SystemClock.elapsedRealtime() < deadline)
                pfd.revents = 0
                val n = try { android.system.Os.poll(arrayOf(pfd), 100) } catch (e: android.system.ErrnoException) {
                    if (e.errno == android.system.OsConstants.EINTR) 0 else throw e
                }
                if (n == 0) continue
                val flags = pfd.revents.toInt()
                check((flags and (android.system.OsConstants.POLLERR or android.system.OsConstants.POLLHUP or android.system.OsConstants.POLLNVAL)) == 0)
                check((flags and android.system.OsConstants.POLLIN) != 0)
                val got = try { android.system.Os.read(fd,byte,0,1) } catch (e: android.system.ErrnoException) {
                    if (e.errno == android.system.OsConstants.EINTR || e.errno == android.system.OsConstants.EAGAIN) -2 else throw e
                }
                if (got == -2) continue
                check(got == 1 && byte[0] == expected[index++])
            }
            forwardGate191.markSerialReady()
            val tapDeadline = android.os.SystemClock.elapsedRealtime() + 17000L
            while (true) {
                check(child.isAlive && !cancelled && controlForeground191() && android.os.SystemClock.elapsedRealtime() < tapDeadline) { "Forward not requested in time" }
                val sent = synchronized(linuxBootLock) {
                    val token = forwardGate191.takeToken(child.isAlive && !cancelled, linuxBootForeground)
                    if (token == null) false else {
                        socket.outputStream.write(token)
                        socket.outputStream.flush()
                        true
                    }
                }
                if (sent) break
                Thread.sleep(20)
            }
            val ackDeadline = android.os.SystemClock.elapsedRealtime() + 5000L
            while (!forwardGate191.confirmed()) {
                check(child.isAlive && !cancelled && controlForeground191() && android.os.SystemClock.elapsedRealtime() < ackDeadline) { "Forward acknowledgement missing" }
                Thread.sleep(20)
            }
        }''')
edit('inputStatus = "confirmed"\n                }','inputStatus = "confirmed"\n                    if (gameControl) runGameForward191(child, socket)\n                }')
edit('line.reset()\n                game190Parser?.accept(text)','''line.reset()
                control191?.let { parser ->
                    parser.accept(text)
                    when (text) {
                        "PF191_EVIDENCE_FRAME_END before" -> synchronized(this) {
                            check(!cancelled && controlBefore191 == null)
                            controlBefore191 = encodeGame189Png(parser.provisionalBefore191())
                        }
                        "PF191_HOST_INPUT_READY" -> forwardGate191.markGuestReady()
                        "PF191_HOST_FORWARD_TOKEN_ACCEPTED" -> forwardGate191.markAccepted()
                    }
                }
                game190Parser?.accept(text)''')
edit('+ pollGame190()','+ pollGame190() + pollControl191()')
edit('if (game && session?.gameFrames?.size == GameFrame189Decoder.COUNT) response["gameSequencePng"] = checkNotNull(session).gameFrames','''if (game && session?.gameFrames?.size == GameFrame189Decoder.COUNT) response["gameSequencePng"] = checkNotNull(session).gameFrames
                                  if (gameControl && session?.controlFrames191?.size == 2) response["controlFrames191"] = checkNotNull(session).controlFrames191''')
p.write_text(s)
decoder=p.parent/"GameControl191Evidence.kt"
k=decoder.read_text()
anchor='    fun frameAfterFinish(before: Boolean): IntArray {'
assert k.count(anchor)==1
decoder.write_text(k.replace(anchor,'''    fun provisionalBefore191(): IntArray {
        check(!failed && !finished && event>=4)
        return checkNotNull(beforePixels).copyOf()
    }
'''+anchor))
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
def u(a,b):
    global d
    assert d.count(a)==1,(a[:160],d.count(a))
    d=d.replace(a,b)
for a,b in [("operation == 'testWineGame190'","(operation == 'testWineGame190' || operation == 'testWineGame191')"),("_x11Operation == 'testWineGame190'","(_x11Operation == 'testWineGame190' || _x11Operation == 'testWineGame191')"),('_x11Operation == "testWineGame190"','(_x11Operation == "testWineGame190" || _x11Operation == "testWineGame191")')]:
    assert a in d
    d=d.replace(a,b)
u('  int _game190Index = -1;','''  int _game190Index = -1;
  Uint8List? _controlBefore191;
  bool _forward191Ready = false;
  bool _forward191Sending = false;
  bool _forward191Sent = false;''')
u('      _game190Index = -1;','''      _game190Index = -1;
      _controlBefore191 = null;
      _forward191Ready = false;
      _forward191Sending = false;
      _forward191Sent = false;''')
u("final gameFrame = packet['gameFramePng'];",'''final gameFrame = packet['gameFramePng'];
                    final before191 = packet['controlBeforePng'];
                    if (mounted && liveActive && operation == 'testWineGame191') {
                      final newBefore = before191 is Uint8List && before191.isNotEmpty && before191.length <= 1048576 ? before191 : null;
                      final ready191 = packet['controlForwardReady'] == true && !_forward191Sent && (newBefore != null || _controlBefore191 != null);
                      if (newBefore != null || ready191 != _forward191Ready) {
                        setState(() {
                          if (newBefore != null) {
                            _controlBefore191 = newBefore;
                          }
                          _forward191Ready = ready191;
                        });
                      }
                    }''')
u("final gameMarker = gameOk ? 'PLAYFORGE_ANDROID_GAME_190_LIVE_OK' : 'PLAYFORGE_ANDROID_GAME_190_LIVE_INCOMPLETE';","""final gameMarker = gameOk ? 'PLAYFORGE_ANDROID_GAME_190_LIVE_OK' : 'PLAYFORGE_ANDROID_GAME_190_LIVE_INCOMPLETE';
                        if (operation == 'testWineGame191') {
                          final movementOk = gameOk && _forward191Sent &&
                              prior.split('\\n').contains('PLAYFORGE_ANDROID_GAME_191_MOVEMENT_OK');
                          result['message'] = "${result['message']}\\n${movementOk ? 'PLAYFORGE_ANDROID_GAME_191_TOUCH_OK' : 'PLAYFORGE_ANDROID_GAME_191_TOUCH_INCOMPLETE'}";
                        }""")
u("onTap: _busy ? null : () => _x11('testWineGame190'),\n          )),","""onTap: _busy ? null : () => _x11('testWineGame190'),
          )),
          Card(child: ListTile(
            title: Text(t('استيراد ملف التحكم 191', 'Import reviewed control 191 bootstrap')),
            subtitle: const Text('gui191-control-evidence-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame191'),
          )),
          Card(child: ListTile(
            title: Text(t('اختبار زر الحركة 191', 'Test Freedoom forward control 191')),
            subtitle: Text(t('اضغط تقدم عند الجاهزية مرة واحدة.', 'Tap Forward once when ready.')),
            onTap: _busy ? null : () => _x11('testWineGame191'),
          )),""")
u("if (_x11Result != null) _diagnosticReport(),","""if (_x11Operation == 'testWineGame191' && _controlBefore191 != null)
            Card(child: Padding(padding: const EdgeInsets.all(16), child: Column(children: [
              Text(t('المشهد قبل الحركة', 'Before movement')),
              Image.memory(_controlBefore191!, fit: BoxFit.contain, gaplessPlayback: true),
              FilledButton(onPressed: _busy && _forward191Ready && !_forward191Sending && !_forward191Sent ? _sendForward191 : null,
                child: Text(_forward191Sent ? t('تم إرسال الحركة', 'Forward sent') : t('تقدم ↑', 'Forward ↑'))),
              Text(t('حركة واحدة محددة، اضغط فور الجاهزية.', 'One bounded movement; tap when ready.')),
            ]))),
          if (_x11Operation == 'testWineGame191' && _x11Result?['controlFrames191'] is List &&
              (_x11Result!['controlFrames191'] as List).length == 2)
            Card(child: Column(children: [
              Text(t('قبل وبعد الحركة المثبتة', 'Verified before and after movement')),
              for (final frame in (_x11Result!['controlFrames191'] as List))
                if (frame is Uint8List && frame.isNotEmpty && frame.length <= 1048576)
                  Image.memory(frame, fit: BoxFit.contain),
            ])),
          if (_x11Result != null) _diagnosticReport(),""")
u('  Future<void> _sendWine185Click() async {','''  Future<void> _sendForward191() async {
    if (!_busy || _x11Operation != 'testWineGame191' || !_forward191Ready || _forward191Sent || _forward191Sending) {
      return;
    }
    setState(() => _forward191Sending = true);
    try {
      final result = await RuntimeBridge.x11('sendGameForward191');
      if (mounted && _x11Operation == 'testWineGame191' && result['status'] == 'accepted') {
        setState(() { _forward191Ready = false; _forward191Sent = true; });
      }
    } catch (error) {
      if (mounted) {
        setState(() => _error = error.toString());
      }
    } finally {
      if (mounted) {
        setState(() => _forward191Sending = false);
      }
    }
  }

  Future<void> _sendWine185Click() async {''')
ui.write_text(d)
assert 'game191Source().also { verifyGame191Source(it) }' in s
assert 'GameFrame189Decoder.decode(report)' in s and 'game190Source().also { verifyGame190Source(it) }' in s
assert 'PLAYFORGE_ANDROID_GAME_191_TOUCH_OK' in d
print("PLAYFORGE_191_INTEGRATION_SCOPE_OK")
