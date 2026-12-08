from pathlib import Path
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,(a[:160],s.count(a))
    s=s.replace(a,b)
edit('private val game191Request = 7225','private val game191Request = 7225\n    private val game194Request = 7226')
edit('&& requestCode != game191Request) return','&& requestCode != game191Request && requestCode != game194Request) return')
edit('game191Request -> importGame191(uri)','game191Request -> importGame191(uri)\n                    game194Request -> importGame194(uri)')
edit('"importGame191", "testWineGame191", "sendGameForward191"','"importGame191", "testWineGame191", "importGame194", "testWineGame194", "sendGameForward191"')
edit('if (call.method == "importGame191" ||','if (call.method == "importGame194" || call.method == "importGame191" ||')
edit('"importGame191" -> game191Request','"importGame191" -> game191Request\n                            "importGame194" -> game194Request')
edit('|| call.method == "testWineGame191") {','|| call.method == "testWineGame191" || call.method == "testWineGame194") {')
edit('val gameControl = call.method == "testWineGame191"','val gameTwo = call.method == "testWineGame194"\n                    val gameControl = call.method == "testWineGame191"')
edit('val gameLive = call.method == "testWineGame190" || gameControl','val gameLive = call.method == "testWineGame190" || gameControl || gameTwo')
edit('.setMessage(if (gameControl) "Fixed offline test:', '.setMessage(if (gameTwo) "Two bounded offline movements in the same recording. Tap Forward, then Backward when the separate Android prompts appear. / اضغط تقدم ثم تراجع عند ظهور كل نافذة. لا تغادر التطبيق." else if (gameControl) "Fixed offline test:')
edit('fragment, pointer, external, game, gameLive, gameControl) else null','fragment, pointer, external, game, gameLive, gameControl, gameTwo) else null')
a=s.index('    private val game191Bytes =')
b=s.index('    private fun encodeGame189Png(',a)
clone=s[a:b].replace('game191','game194').replace('Game191','Game194').replace('gui191-control-evidence-bootstrap','gui194-two-movements-bootstrap').replace('GAME_191','GAME_194').replace('Game 191','Game 194').replace('23725938L','23726252L').replace('0e832a5faecdf914323f83356e0d79d2c2384cd572c9eb7e6be034bb6b9bc52e','6ae0eac9f00d03d63692a08d436a79697660493db47cdcc663eb57b43a766a85')
assert '23726252L' in clone
s=s[:b]+clone+s[b:]
edit('val gameSource = if (gameControl) game191Source()', 'val gameTwo = live?.gameTwo == true\n              val gameSource = if (gameTwo) game194Source().also { verifyGame194Source(it) } else if (gameControl) game191Source()')
edit('val gameBytes = if (gameControl) game191Bytes','val gameBytes = if (gameTwo) game194Bytes else if (gameControl) game191Bytes')
edit('val gameSha = if (gameControl) game191Sha','val gameSha = if (gameTwo) game194Sha else if (gameControl) game191Sha')
edit('check(checkNotNull(live).finishGame190(exit, complete, frames))','''check(checkNotNull(live).finishGame190(exit, complete, frames))
                          if (gameTwo) {
                              val proof = checkNotNull(live).finishControl194(exit, complete, report)
                              phases.add("PLAYFORGE_ANDROID_GAME_194_MOVEMENT_OK")
                              phases.add("Forward tics: " + proof.forwardTics + "/" + proof.totalTics)
                              phases.add("Backward tics: " + proof.backwardTics + "/" + proof.totalTics)
                              phases.add("Before RGB SHA256: " + proof.before)
                              phases.add("Middle RGB SHA256: " + proof.middle)
                              phases.add("After RGB SHA256: " + proof.after)
                              phases.add("Record SHA256: " + proof.recordSha256)
                          }''')
edit('val gameControl: Boolean = false) {','val gameControl: Boolean = false, val gameTwo: Boolean = false) {')
edit('require(!gameControl || gameLive);','require(!gameTwo || (gameLive && !gameControl)); require(!gameControl || gameLive);')
edit('private val control191 = if (gameControl) GameControl191Evidence() else null','''private val control191 = if (gameControl) GameControl191Evidence() else null
        private val control194 = if (gameTwo) GameControl194Evidence() else null
        private val movementGate194 = GameMovement194Gate()
        private val images194 = arrayOfNulls<ByteArray>(2)
        private val handed194 = BooleanArray(2)
        private val shown194 = BooleanArray(2)
        private val taps194 = IntArray(2)
        private val accepted194 = BooleanArray(2)
        private var dialog194: android.app.AlertDialog? = null
        private var dialogError194 = ""
        var controlFrames194: List<ByteArray> = emptyList()
            private set

        @Synchronized private fun pollControl194(): Map<String, Any> {
            if (!gameTwo || cancelled) return emptyMap()
            val packet = mutableMapOf<String, Any>()
            for (step in 0..1) {
                val png = images194[step] ?: continue
                if (!handed194[step]) {
                    movementGate194.markFrameAccepted(step)
                    handed194[step] = true
                    packet["control194Frame"] = png
                    packet["control194FrameIndex"] = step
                }
                if (movementGate194.canRequest(step,true,true)) packet["control194Ready"] = step
            }
            return packet
        }

        fun maybeShowMovement194(step: Int) {
            if (!gameTwo || step !in 0..1 || shown194[step] || dialogError194.isNotEmpty()) return
            val ready = synchronized(linuxBootLock) {
                wine11Live180Session === this && linuxBootForeground &&
                    linuxBootProcess?.isAlive == true && !cancelled &&
                    movementGate194.canRequest(step,true,true)
            }
            if (!ready) return
            try {
                dismissMovement194()
                val forward = step == 0
                val label = if (forward) "تقدم ↑ / Forward" else "تراجع ↓ / Backward"
                val dialog = android.app.AlertDialog.Builder(this@MainActivity)
                    .setTitle(if (forward) "1/2 — تقدم / Forward" else "2/2 — تراجع / Backward")
                    .setMessage("اضغط الزر الآن لتنفيذ الحركة المحددة. / Tap now for this single movement.")
                    .setPositiveButton(label) { _, _ ->
                        taps194[step]++
                        accepted194[step] = synchronized(linuxBootLock) {
                            wine11Live180Session === this && linuxBootForeground && !cancelled &&
                                linuxBootProcess?.isAlive == true && movementGate194.request(step,true,true)
                        }
                    }
                    .setNegativeButton("إلغاء الاختبار / Cancel") { _, _ ->
                        synchronized(linuxBootLock) {
                            if (wine11Live180Session === this) {
                                cancelled = true
                                movementGate194.cancel()
                                linuxBootProcess?.destroyForcibly()
                            }
                        }
                    }
                    .setCancelable(false).create()
                dialog.setCanceledOnTouchOutside(false)
                dialog194 = dialog
                dialog.show()
                shown194[step] = true
            } catch (e: Exception) {
                dialogError194 = e.javaClass.simpleName
                dismissMovement194()
            }
        }
        fun dismissMovement194() {
            dialog194?.dismiss()
            dialog194 = null
        }
        fun telemetry194(): Map<String, Any> = mapOf(
            "movement194Shown" to shown194.toList(),
            "movement194Taps" to taps194.toList(),
            "movement194Accepted" to accepted194.toList(),
            "movement194Error" to dialogError194
        )
        fun finishControl194(exit: Int, complete: Boolean, report: String): GameControl194Evidence.Proof {
            check(gameTwo && !cancelled && movementGate194.confirmedBoth() && handed194.all { it })
            val parser = checkNotNull(control194)
            val proof = parser.finish(exit, complete)
            val replay = GameControl194Evidence()
            report.lineSequence().forEach(replay::accept)
            check(replay.finish(exit,complete)==proof)
            val pngs = (0..2).map { encodeGame189Png(parser.frameAfterFinish(it)) }
            check((0..1).all { checkNotNull(images194[it]).contentEquals(pngs[it]) })
            check((0..2).all { pngs[it].contentEquals(encodeGame189Png(replay.frameAfterFinish(it))) })
            controlFrames194 = pngs
            return proof
        }''')
# Copy the already device-tested polling transport, changing only the
# expected readiness word and per-step gate. The original function remains.
a=s.index('        private fun runGameForward191(')
b=s.index('\n        }',a)+len('\n        }')
serial=s[a:b]
assert 'Forward acknowledgement missing' in serial
serial=serial.replace('runGameForward191(child: Process, socket: android.net.LocalSocket)', 'runMovement194(child: Process, socket: android.net.LocalSocket, step: Int)')
serial=serial.replace('val expected = "PF_ARMED_GAME_191\\n".toByteArray(Charsets.US_ASCII)','val expected = (if (step == 0) "PF_ARMED_GAME_191\\n" else "PF_ARMED_SECOND_194\\n").toByteArray(Charsets.US_ASCII)')
serial=serial.replace('forwardGate191.markSerialReady()','movementGate194.markSerialReady(step)').replace('forwardGate191.takeToken(child.isAlive','movementGate194.takeToken(step, child.isAlive').replace('forwardGate191.confirmed()','movementGate194.confirmed(step)')
x=serial.index(' { "Forward not requested in time;')
y=serial.index('\n',x)
serial=serial[:x]+' { "Movement 194 step " + step + " not requested in time" }'+serial[y:]
serial=serial.replace('Forward acknowledgement missing','Movement 194 acknowledgement missing')
assert 'forwardGate191' not in serial and 'PF_ARMED_SECOND_194' in serial
s=s[:b]+'\n'+serial+s[b:]
edit('if (gameControl) runGameForward191(child, socket)','''if (gameControl) runGameForward191(child, socket)
                    if (gameTwo) {
                        runMovement194(child, socket, 0)
                        runMovement194(child, socket, 1)
                    }''')
edit('line.reset()\n                control191?.let', '''line.reset()
                control194?.let { parser ->
                    parser.accept(text)
                    when (text) {
                        "PF191_EVIDENCE_FRAME_END before", "PF191_EVIDENCE_FRAME_END middle" -> synchronized(this) {
                            val step = if (text.endsWith("before")) 0 else 1
                            check(!cancelled && images194[step] == null)
                            images194[step] = encodeGame189Png(parser.provisionalFrame(step))
                        }
                        "PF191_HOST_INPUT_READY" -> movementGate194.markGuestReady(0)
                        "PF194_SECOND_INPUT_READY" -> movementGate194.markGuestReady(1)
                        "PF191_HOST_FORWARD_TOKEN_ACCEPTED" -> movementGate194.markAccepted(0)
                        "PF194_BACKWARD_TOKEN_ACCEPTED" -> movementGate194.markAccepted(1)
                    }
                }
                control191?.let''')
edit('+ pollGame190() + pollControl191()','+ pollGame190() + pollControl191() + pollControl194()')
edit('if (response["controlForwardReady"] == true) session?.maybeShowForward193()','''if (response["controlForwardReady"] == true) session?.maybeShowForward193()
                    (response["control194Ready"] as? Int)?.let { session?.maybeShowMovement194(it) }''')
edit('session?.dismissForward193()','session?.dismissForward193()\n                                        session?.dismissMovement194()')
edit('if (gameControl && session != null) {\n                                            response["forward193DialogShown"]','''if (gameTwo && session != null) {
                                            response.putAll(session.telemetry194())
                                            if (session.controlFrames194.size == 3) response["controlFrames194"] = session.controlFrames194
                                        }
                                        if (gameControl && session != null) {
                                            response["forward193DialogShown"]''')
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
def u(a,b):
    global d
    assert d.count(a)==1,(a[:160],d.count(a))
    d=d.replace(a,b)
# Include the new mode in the existing live poll and five-scene accounting,
# without making it eligible for the older Flutter one-shot forward button.
for var,q in [('operation',"'"),('_x11Operation',"'"),('_x11Operation','"')]:
    a=f"({var} == {q}testWineGame190{q} || {var} == {q}testWineGame191{q})"
    b=a[:-1]+f" || {var} == {q}testWineGame194{q})"
    assert a in d,a
    d=d.replace(a,b)
u("onTap: _busy ? null : () => _x11('testWineGame191'),\n          )),","""onTap: _busy ? null : () => _x11('testWineGame191'),
          )),
          Card(child: ListTile(
            title: Text(t('استيراد ملف الحركتين 194', 'Import reviewed two-movement 194 bootstrap')),
            subtitle: const Text('gui194-two-movements-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame194'),
          )),
          Card(child: ListTile(
            title: Text(t('اختبار التقدم والتراجع 194', 'Test Freedoom two movements 194')),
            subtitle: Text(t('اضغط تقدم ثم تراجع عند ظهور نافذتي Android.', 'Tap Forward and then Backward in separate Android prompts.')),
            onTap: _busy ? null : () => _x11('testWineGame194'),
          )),""")
u("final gameFrame = packet['gameFramePng'];","""final gameFrame = packet['gameFramePng'];
                    final image194 = packet['control194Frame'];
                    final index194 = packet['control194FrameIndex'];
                    if (mounted && liveActive && operation == 'testWineGame194' &&
                        image194 is Uint8List && image194.isNotEmpty && image194.length <= 1048576 &&
                        index194 is int && index194 == _movement194Index + 1 && index194 < 2) {
                      setState(() {
                        _movement194Frame = image194;
                        _movement194Index = index194;
                      });
                    }""")
u('  int _game190Index = -1;','  int _game190Index = -1;\n  Uint8List? _movement194Frame;\n  int _movement194Index = -1;')
u('      _game190Index = -1;','      _game190Index = -1;\n      _movement194Frame = null;\n      _movement194Index = -1;')
u("final gameMarker = gameOk ? 'PLAYFORGE_ANDROID_GAME_190_LIVE_OK' : 'PLAYFORGE_ANDROID_GAME_190_LIVE_INCOMPLETE';","""final gameMarker = gameOk ? 'PLAYFORGE_ANDROID_GAME_190_LIVE_OK' : 'PLAYFORGE_ANDROID_GAME_190_LIVE_INCOMPLETE';
                        if (operation == 'testWineGame194') {
                          final shown = result['movement194Shown'];
                          final taps = result['movement194Taps'];
                          final accepted = result['movement194Accepted'];
                          final both = gameOk && _movement194Index == 1 &&
                              shown is List && shown.length == 2 && shown.every((e) => e == true) &&
                              taps is List && taps.length == 2 && taps.every((e) => e == 1) &&
                              accepted is List && accepted.length == 2 && accepted.every((e) => e == true) &&
                              prior.split('\\n').contains('PLAYFORGE_ANDROID_GAME_194_MOVEMENT_OK');
                          final marker194 = both ? 'PLAYFORGE_ANDROID_GAME_194_TOUCH_OK' : 'PLAYFORGE_ANDROID_GAME_194_TOUCH_INCOMPLETE';
                          result['message'] = "${result['message']}\\nMovement 194 images accepted: ${_movement194Index + 1}/2\\nNative dialogs: $shown\\nNative taps: $taps\\nNative requests: $accepted\\nNative dialog error: ${result['movement194Error'] ?? ''}\\n$marker194";
                        }""")
u("if (_x11Result != null) _diagnosticReport(),","""if (_x11Operation == 'testWineGame194' && _movement194Frame != null)
            Card(child: Column(children: [
              Text(_movement194Index == 0 ? t('قبل التقدم', 'Before forward') : t('قبل التراجع', 'Before backward')),
              Image.memory(_movement194Frame!, fit: BoxFit.contain, gaplessPlayback: true),
            ])),
          if (_x11Result?['controlFrames194'] is List &&
              (_x11Result!['controlFrames194'] as List).length == 3)
            Card(child: Column(children: [
              Text(t('صور الحركة الثلاث المثبتة', 'Three verified movement images')),
              for (final frame in (_x11Result!['controlFrames194'] as List))
                if (frame is Uint8List && frame.isNotEmpty && frame.length <= 1048576)
                  Image.memory(frame, fit: BoxFit.contain),
            ])),
          if (_x11Result != null) _diagnosticReport(),""")
ui.write_text(d)
assert 'game191Source().also { verifyGame191Source(it) }' in s
assert 'PLAYFORGE_ANDROID_GAME_191_TOUCH_OK' in d
assert 'PLAYFORGE_ANDROID_GAME_194_TOUCH_OK' in d
print("PLAYFORGE_194_ANDROID_TWO_MOVEMENT_SCOPE_OK")
