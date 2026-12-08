from pathlib import Path
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,(a[:160],s.count(a))
    s=s.replace(a,b)
def clone(a,b,fn):
    global s
    i=s.index(a); j=s.index(b,i)
    s=s[:j]+fn(s[i:j])+s[j:]
edit('private val game197Request = 7228','private val game197Request = 7228\n    private val game198Request = 7229')
edit('&& requestCode != game197Request) return','&& requestCode != game197Request && requestCode != game198Request) return')
edit('game197Request -> importGame197(uri)','game197Request -> importGame197(uri)\n                    game198Request -> importGame198(uri)')
edit('"testWineGame197", "sendGameForward191"','"testWineGame197", "importGame198", "testWineGame198", "sendGameForward191"')
edit('if (call.method == "importGame197" ||','if (call.method == "importGame198" || call.method == "importGame197" ||')
edit('"importGame197" -> game197Request','"importGame197" -> game197Request\n                            "importGame198" -> game198Request')
edit('|| call.method == "testWineGame197") {','|| call.method == "testWineGame197" || call.method == "testWineGame198") {')
edit('val gameChoice = call.method == "testWineGame197"','val gameHold = call.method == "testWineGame198"\n                    val gameChoice = call.method == "testWineGame197"')
edit('|| gameFour || gameChoice','|| gameFour || gameChoice || gameHold')
edit('.setMessage(if (gameChoice) "Choose any of four directions', '.setMessage(if (gameHold) "Five bounded holds: press a direction for 0.35 to 1.2 seconds, then lift. Do not exceed 1.8 seconds. Stay in the app. / اضغط أي اتجاه لمدة 0.35 إلى 1.2 ثانية ثم حرر الزر. خمس حركات فقط. لا تغادر التطبيق." else if (gameChoice) "Choose any of four directions')
edit('gamePanel, gameChoice) else null','gamePanel, gameChoice, gameHold) else null')
clone('    private val game197Bytes =','    private fun encodeGame189Png(',lambda x:x.replace('game197','game198').replace('Game197','Game198').replace('gui197-choice-control-bootstrap','gui198-press-release-bootstrap').replace('GAME_197','GAME_198').replace('Game 197','Game 198').replace('23726291L','23727555L').replace('098251f78d9ddacddfe932b904153b9fca71514dd5e663070135376040136727','4769e1c6850baf9fcf5e485dcde81286fc970945846c47acb7304034653f4988'))
edit('val gameSource = if (gameChoice) game197Source()', 'val gameHold = live?.gameHold == true\n              val gameSource = if (gameHold) game198Source().also { verifyGame198Source(it) } else if (gameChoice) game197Source()')
edit('val gameBytes = if (gameChoice) game197Bytes','val gameBytes = if (gameHold) game198Bytes else if (gameChoice) game197Bytes')
edit('val gameSha = if (gameChoice) game197Sha','val gameSha = if (gameHold) game198Sha else if (gameChoice) game197Sha')
a=s.index('                          if (gameChoice) {\n                              val proof = checkNotNull(live).finishControl197')
b=s.index('\n                          }',a)+len('\n                          }')
s=s[:b]+'\n'+s[a:b].replace('gameChoice','gameHold').replace('197','198').replace('Choice ','Hold ')+s[b:]
edit('val gameChoice: Boolean = false) {','val gameChoice: Boolean = false, val gameHold: Boolean = false) {')
edit('require(!gameChoice ||','require(!gameHold || (gameLive && !gameChoice && !gameFour && !gameTwo && !gameControl && !gamePanel)); require(!gameChoice ||')
a=s.index('        private val movementGate197 =')
b=s.index('        private val forwardGate191 =',a)
block=s[a:b].replace('197','198').replace('gameChoice','gameHold')
block=block.replace('GameControl198Evidence(movementGate198::requestedDirection)','GameControl198Evidence(movementGate198::requestedDirection, movementGate198::releaseSent)')
assert block.count('movementGate198::releaseSent')==2
block=block.replace('private var panel198Ready = -1','''private var panel198Ready = -1
        private val releases198 = IntArray(5)
        private var heldStep198 = -1
        private var heldDirection198 = ""
        private var heldPointer198 = -1
        private var heldSince198 = 0L
        private val holdMs198 = LongArray(5)
        private val holdHandler198 = android.os.Handler(android.os.Looper.getMainLooper())
        private val holdTimeout198 = Runnable { if (heldStep198 >= 0) abortHold198("Hold timed out") }
        private fun abortHold198(reason: String) {
            dialogError198 = reason
            holdHandler198.removeCallbacks(holdTimeout198)
            heldStep198 = -1
            heldPointer198 = -1
            panel198Disable()
            synchronized(linuxBootLock) {
                if (wine11Live180Session === this) {
                    cancelled = true
                    movementGate198.cancel()
                    linuxBootProcess?.destroyForcibly()
                }
            }
        }''')
i=block.index('                        setOnClickListener {')
j=block.index('\n                    }\n                }',i)
block=block[:i]+'''                        setOnTouchListener { view, event ->
                            val direction = listOf("FORWARD","BACKWARD","LEFT","RIGHT")[index]
                            when(event.actionMasked) {
                                android.view.MotionEvent.ACTION_DOWN -> {
                                    val chosenStep = panel198Ready
                                    if (chosenStep in 0..4 && heldStep198 < 0 && isEnabled && event.pointerCount == 1) {
                                        val ok = synchronized(linuxBootLock) {
                                            wine11Live180Session === this@Wine11Live180Session &&
                                                linuxBootForeground && !cancelled && linuxBootProcess?.isAlive == true &&
                                                movementGate198.press(chosenStep,direction,true,true)
                                        }
                                        if (ok) {
                                            taps198[chosenStep]++
                                            heldStep198 = chosenStep
                                            heldDirection198 = direction
                                            heldPointer198 = event.getPointerId(0)
                                            heldSince198 = android.os.SystemClock.elapsedRealtime()
                                            view.isPressed = true
                                            panel198Buttons.forEachIndexed { i, button -> if (i != index) button.isEnabled = false }
                                            panel198Status?.text = "حرر الزر لإيقاف الحركة / Lift to stop"
                                            holdHandler198.postDelayed(holdTimeout198,1800L)
                                        } else abortHold198("Press not accepted")
                                    }
                                }
                                android.view.MotionEvent.ACTION_UP -> {
                                    if (heldStep198 >= 0 && heldDirection198 == direction && event.getPointerId(event.actionIndex) == heldPointer198) {
                                        val chosenStep = heldStep198
                                        holdHandler198.removeCallbacks(holdTimeout198)
                                        val elapsed = android.os.SystemClock.elapsedRealtime()-heldSince198
                                        holdMs198[chosenStep] = elapsed
                                        releases198[chosenStep]++
                                        heldStep198 = -1
                                        heldPointer198 = -1
                                        view.isPressed = false
                                        accepted198[chosenStep] = synchronized(linuxBootLock) {
                                            wine11Live180Session === this@Wine11Live180Session &&
                                                !cancelled && linuxBootProcess?.isAlive == true &&
                                                movementGate198.release(chosenStep,direction)
                                        }
                                        panel198Disable()
                                        if (!accepted198[chosenStep] || elapsed > 1800L) abortHold198("Release not accepted or hold exceeded limit")
                                        else panel198Status?.text = "تم التحرير — انتظر / Released — waiting"
                                    } else if (heldStep198 >= 0) abortHold198("Pointer mismatch")
                                }
                                android.view.MotionEvent.ACTION_CANCEL, android.view.MotionEvent.ACTION_POINTER_DOWN,
                                android.view.MotionEvent.ACTION_POINTER_UP -> if (heldStep198 >= 0) abortHold198("Touch cancelled")
                            }
                            true
                        }'''+block[j:]
block=block.replace('"/5 — اختر أي اتجاه / Choose any direction"','"/5 — اضغط ثم حرر / Press then lift"')
block=block.replace('fun dismissMovement198() {\n            panel198Disable()','fun dismissMovement198() {\n            holdHandler198.removeCallbacks(holdTimeout198)\n            heldStep198 = -1\n            heldPointer198 = -1\n            panel198Disable()')
block=block.replace('"movement198Error" to dialogError198,','"movement198Error" to dialogError198,\n            "movement198Releases" to releases198.toList(),\n            "movement198HoldMs" to holdMs198.toList(),')
assert 'movementGate198.request(' not in block and 'setOnTouchListener' in block and 'movement198Releases' in block
s=s[:b]+block+s[b:]
a=s.index('        private fun runMovement197('); b=s.index('\n        }',a)+len('\n        }')
serial=s[a:b].replace('197','198').replace('movementGate198.takeToken(', 'movementGate198.takeDown(')
i=serial.index('            val ackDeadline')
serial=serial[:i]+'''            val releaseDeadline = android.os.SystemClock.elapsedRealtime() + 5000L
            while (true) {
                check(child.isAlive && !cancelled && controlForeground191() && android.os.SystemClock.elapsedRealtime() < releaseDeadline) { "Movement 198 release missing" }
                val sent = synchronized(linuxBootLock) {
                    val token = movementGate198.takeUp(step, child.isAlive && !cancelled)
                    if (token == null) false else {
                        socket.outputStream.write(token)
                        socket.outputStream.flush()
                        true
                    }
                }
                if (sent) break
                Thread.sleep(10)
            }
            val ackDeadline = android.os.SystemClock.elapsedRealtime() + 5000L
            while (!movementGate198.confirmed(step)) {
                check(child.isAlive && !cancelled && controlForeground191() && android.os.SystemClock.elapsedRealtime() < ackDeadline) { "Movement 198 release acknowledgement missing" }
                Thread.sleep(10)
            }
        }'''
assert 'PF_ARMED_198_' in serial
s=s[:b]+'\n'+serial+s[b:]
edit('for (step in 0..4) runMovement197(child, socket, step)\n                    }','for (step in 0..4) runMovement197(child, socket, step)\n                    }\n                    if (gameHold) {\n                        for (step in 0..4) runMovement198(child, socket, step)\n                    }')
a=s.index('                control197?.let { parser ->')
b=s.index('                control195?.let',a)
parser=s[a:b].replace('197','198')
parser=parser.replace('movementGate198.markAccepted(fields[1].toInt()-1,fields[2])','''movementGate198.markAccepted(fields[1].toInt()-1,fields[2])
                    } else if (text.startsWith("PF198_DOWN ") || text.startsWith("PF198_UP ") || text.startsWith("PF198_KEY_SENT ")) {
                        val fields = text.split(' ')
                        check(fields.size==3)
                        val step = fields[1].toInt()-1
                        when(fields[0]) {
                            "PF198_DOWN" -> movementGate198.markDown(step,fields[2])
                            "PF198_UP" -> movementGate198.markUp(step,fields[2])
                            else -> movementGate198.markComplete(step,fields[2])
                        }''')
s=s[:b]+parser+s[b:]
edit('+ pollControl197()','+ pollControl197() + pollControl198()')
edit('(response["control197Ready"] as? Int)?.let { session?.maybeShowMovement197(it) }','(response["control197Ready"] as? Int)?.let { session?.maybeShowMovement197(it) }\n                    (response["control198Ready"] as? Int)?.let { session?.maybeShowMovement198(it) }')
edit('session?.dismissMovement197()','session?.dismissMovement197()\n                                        session?.dismissMovement198()')
edit('if (gameChoice && session != null) {\n                                            response.putAll(session.telemetry197())','''if (gameHold && session != null) {
                                            response.putAll(session.telemetry198())
                                            if (session.controlFrames198.size == 6) response["controlFrames198"] = session.controlFrames198
                                        }
                                        if (gameChoice && session != null) {
                                            response.putAll(session.telemetry197())''')
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
def u(a,b):
    global d
    assert d.count(a)==1,(a[:160],d.count(a))
    d=d.replace(a,b)
# Correct spurious 195/196 result on a 197 run, before extending general conditions.
i=d.index("final marker195 =")
j=d.rfind("if (",0,i)
# Find the mode-specific branch (there may be internal conditional expressions).
import re
prefix=d[:i]
matches=list(re.finditer(r"if \(\(?operation == 'testWineGame195'[^{}\n]*\) \{",prefix))
assert matches
m=matches[-1]
d=d[:m.start()]+"if (operation == 'testWineGame195' || operation == 'testWineGame196') {"+d[m.end():]
for var,q in [('operation',"'"),('_x11Operation',"'"),('_x11Operation','"')]:
    a=f"{var} == {q}testWineGame197{q}"
    # Only extend conditions already combining previous modes, not 197-specific result handling.
    d=re.sub(r"([^\n]*\|\| "+re.escape(a)+r")\)",lambda m:m[1]+f" || {var} == {q}testWineGame198{q})",d)
u("onTap: _busy ? null : () => _x11('testWineGame197'),\n          )),","""onTap: _busy ? null : () => _x11('testWineGame197'),
          )),
          Card(child: ListTile(
            title: Text(t('استيراد ملف الضغط والتحرير 198', 'Import reviewed press-release 198 bootstrap')),
            subtitle: const Text('gui198-press-release-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame198'),
          )),
          Card(child: ListTile(
            title: Text(t('اختبار الضغط المطول 198', 'Test Freedoom press-release 198')),
            subtitle: Text(t('اضغط لمدة 0.35 إلى 1.2 ثانية ثم حرر الزر. خمس حركات.', 'Hold for 0.35 to 1.2 seconds, then lift. Five movements.')),
            onTap: _busy ? null : () => _x11('testWineGame198'),
          )),""")
u('  int _movement197Index = -1;','  int _movement197Index = -1;\n  int _movement198Index = -1;')
u('      _movement197Index = -1;','      _movement197Index = -1;\n      _movement198Index = -1;')
a=d.index("                    final image197 = packet['control197Frame'];")
b=d.index("\n                    }",a)+len("\n                    }")
d=d[:b]+'\n'+d[a:b].replace('197','198')+d[b:]
a=d.index("                        if (operation == 'testWineGame197') {")
b=d.index("\n                        }",a)+len("\n                        }")
block=d[a:b].replace('197','198').replace('CHOICE_OK','HOLD_OK').replace('CHOICE_INCOMPLETE','HOLD_INCOMPLETE')
block=block.replace("final choiceOk =","final releases = result['movement198Releases'];\n                          final holds = result['movement198HoldMs'];\n                          final choiceOk = releases is List && releases.length == 5 && releases.every((e) => e == 1) && holds is List && holds.length == 5 && holds.every((e) => e is int && e > 0 && e <= 1800) &&")
assert block.count(r'\nNative requests:')==1
block=block.replace(r'\nNative requests:',r'\nNative releases: $releases\nNative hold ms: $holds\nNative requests:')
d=d[:b]+'\n'+block+d[b:]
a=d.index("          if (_x11Result?['controlFrames197'] is List")
b=d.index("          if (_x11Result != null) _diagnosticReport(),",a)
d=d[:b]+d[a:b].replace('197','198')+d[b:]
assert 'PLAYFORGE_ANDROID_GAME_198_HOLD_OK' in d and 'PLAYFORGE_ANDROID_GAME_197_CHOICE_OK' in d
ui.write_text(d)
print("PLAYFORGE_198_ANDROID_HOLD_SCOPE_OK")
