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
edit('private val game195Request = 7227','private val game195Request = 7227\n    private val game197Request = 7228')
edit('&& requestCode != game195Request) return','&& requestCode != game195Request && requestCode != game197Request) return')
edit('game195Request -> importGame195(uri)','game195Request -> importGame195(uri)\n                    game197Request -> importGame197(uri)')
edit('"testWineGame196", "sendGameForward191"','"testWineGame196", "importGame197", "testWineGame197", "sendGameForward191"')
edit('if (call.method == "importGame195" ||','if (call.method == "importGame197" || call.method == "importGame195" ||')
edit('"importGame195" -> game195Request','"importGame195" -> game195Request\n                            "importGame197" -> game197Request')
edit('|| call.method == "testWineGame196") {','|| call.method == "testWineGame196" || call.method == "testWineGame197") {')
edit('val gamePanel = call.method == "testWineGame196"','val gameChoice = call.method == "testWineGame197"\n                    val gamePanel = call.method == "testWineGame196"')
edit('|| gameTwo || gameFour','|| gameTwo || gameFour || gameChoice')
edit('.setMessage(if (gamePanel) "Four bounded offline movements','.setMessage(if (gameChoice) "Choose any of four directions five times on one native screen. Each press requests one bounded movement. Repeat any direction if desired. Stay in app. / اختر أي اتجاه خمس مرات. يمكنك تكراره. اضغط فور الجاهزية. هذا اختبار محدود وليس لعبا مستمرا." else if (gamePanel) "Four bounded offline movements')
edit('gameTwo, gameFour, gamePanel) else null','gameTwo, gameFour, gamePanel, gameChoice) else null')
clone('    private val game195Bytes =','    private fun encodeGame189Png(',lambda x:x.replace('game195','game197').replace('Game195','Game197').replace('gui195-four-movements-bootstrap','gui197-choice-control-bootstrap').replace('GAME_195','GAME_197').replace('Game 195','Game 197').replace('23726513L','23726291L').replace('806e6656af7cf620e38ab42500f9f9f86684a2a5a17aec36b2761b6f4cfe5078','098251f78d9ddacddfe932b904153b9fca71514dd5e663070135376040136727'))
edit('val gameSource = if (gameFour) game195Source()', 'val gameChoice = live?.gameChoice == true\n              val gameSource = if (gameChoice) game197Source().also { verifyGame197Source(it) } else if (gameFour) game195Source()')
edit('val gameBytes = if (gameFour) game195Bytes','val gameBytes = if (gameChoice) game197Bytes else if (gameFour) game195Bytes')
edit('val gameSha = if (gameFour) game195Sha','val gameSha = if (gameChoice) game197Sha else if (gameFour) game195Sha')
edit('check(checkNotNull(live).finishGame190(exit, complete, frames))','''check(checkNotNull(live).finishGame190(exit, complete, frames))
                          if (gameChoice) {
                              val proof = checkNotNull(live).finishControl197(exit, complete, report)
                              phases.add("PLAYFORGE_ANDROID_GAME_197_MOVEMENT_OK")
                              phases.add("Total game tics: " + proof.totalTics)
                              proof.commands.forEachIndexed { i, command ->
                                  phases.add("Choice " + (i+1) + ": " + command.direction + " tics=" + (command.last-command.first+1))
                              }
                              proof.hashes.forEachIndexed { i, hash -> phases.add("Choice frame " + i + " RGB SHA256: " + hash) }
                              phases.add("Record SHA256: " + proof.recordSha256)
                          }''')
edit('val gamePanel: Boolean = false) {','val gamePanel: Boolean = false, val gameChoice: Boolean = false) {')
edit('require(!gamePanel || gameFour);','require(!gameChoice || (gameLive && !gameFour && !gameTwo && !gameControl && !gamePanel)); require(!gamePanel || gameFour);')
# Clone the proven session implementation, excluding the old dialog function.
a=s.index('        private val control195 =')
b=s.index('        private val forwardGate191 =',a)
block=s[a:b]
start=block.index('        fun maybeShowMovement195(step: Int) {')
end=block.index('        fun dismissMovement195()',start)
block=block[:start]+'''        fun maybeShowMovement197(step: Int) {
            if (!gameChoice || step !in 0..4 || shown197[step] || dialogError197.isNotEmpty()) return
            val ready = synchronized(linuxBootLock) {
                wine11Live180Session === this && linuxBootForeground &&
                    linuxBootProcess?.isAlive == true && !cancelled &&
                    movementGate197.canRequest(step,true,true)
            }
            if (!ready) return
            try {
                showPanel197(step)
            } catch (e: Exception) {
                dialogError197 = e.javaClass.simpleName
                dismissMovement197()
            }
        }
'''+block[end:]
block=block.replace('196','197').replace('195','197').replace('gameFour','gameChoice')
block=block.replace('private val control197 = if (gameChoice) GameControl197Evidence() else null\n        private val movementGate197 = GameMovement197Gate()', 'private val movementGate197 = GameMovement197Gate()\n        private val control197 = if (gameChoice) GameControl197Evidence(movementGate197::requestedDirection) else null')
block=block.replace('arrayOfNulls<ByteArray>(4)','arrayOfNulls<ByteArray>(5)').replace('BooleanArray(4)','BooleanArray(5)').replace('IntArray(4)','IntArray(5)').replace('0..4).map { encodeGame189Png','0..5).map { encodeGame189Png').replace('check((0..4).all { pngs','check((0..5).all { pngs').replace('0..3','0..4')
block=block.replace('val replay = GameControl197Evidence()','val replay = GameControl197Evidence(movementGate197::requestedDirection)')
block=block.replace('if (panel197Ready == index && isEnabled) {\n                                taps197[index]++\n                                accepted197[index] = synchronized(linuxBootLock) {','if (panel197Ready in 0..4 && isEnabled) {\n                                val chosenStep = panel197Ready\n                                taps197[chosenStep]++\n                                accepted197[chosenStep] = synchronized(linuxBootLock) {')
block=block.replace('movementGate197.request(index,true,true)','movementGate197.request(chosenStep,listOf("FORWARD","BACKWARD","LEFT","RIGHT")[index],true,true)').replace('if (accepted197[index])','if (accepted197[chosenStep])')
block=block.replace('"/4 — " + labels[step]','"/5 — اختر أي اتجاه / Choose any direction"').replace('panel197Buttons[step].isEnabled = true','panel197Buttons.forEach { it.isEnabled = true }')
block=block.replace('// All four buttons are present; only the currently authorized step is enabled.','// All four directions are available at each authorized step.')
assert 'movementGate197.request(chosenStep,' in block and 'GameControl197Evidence()' not in block and '0..5).map' in block
s=s[:b]+block+s[b:]
a=s.index('        private fun runMovement195('); b=s.index('\n        }',a)+len('\n        }')
serial=s[a:b].replace('195','197')
old=r'(when(step) { 0 -> "PF_ARMED_GAME_191\n"; 1 -> "PF_ARMED_SECOND_194\n"; 2 -> "PF_ARMED_LEFT_197\n"; 3 -> "PF_ARMED_RIGHT_197\n"; else -> error("Invalid direction") })'
new=r'("PF_ARMED_197_" + (step+1) + "\n")'
assert serial.count(old)==1
serial=serial.replace(old,new)
s=s[:b]+'\n'+serial+s[b:]
edit('for (step in 0..3) runMovement195(child, socket, step)\n                    }','for (step in 0..3) runMovement195(child, socket, step)\n                    }\n                    if (gameChoice) {\n                        for (step in 0..4) runMovement197(child, socket, step)\n                    }')
edit('line.reset()\n                control195?.let','''line.reset()
                control197?.let { parser ->
                    parser.accept(text)
                    if (text.startsWith("PF191_EVIDENCE_FRAME_END frame")) {
                        val step = text.substringAfterLast("frame").toInt()
                        if (step in 0..4) synchronized(this) {
                            check(!cancelled && images197[step] == null)
                            images197[step] = encodeGame189Png(parser.provisionalFrame(step))
                        }
                    } else if (text.startsWith("PF197_READY ")) {
                        movementGate197.markGuestReady(text.substringAfterLast(' ').toInt()-1)
                    } else if (text.startsWith("PF197_ACCEPTED ")) {
                        val fields = text.split(' ')
                        check(fields.size==3)
                        movementGate197.markAccepted(fields[1].toInt()-1,fields[2])
                    }
                }
                control195?.let''')
edit('+ pollControl195()','+ pollControl195() + pollControl197()')
edit('(response["control195Ready"] as? Int)?.let { session?.maybeShowMovement195(it) }','(response["control195Ready"] as? Int)?.let { session?.maybeShowMovement195(it) }\n                    (response["control197Ready"] as? Int)?.let { session?.maybeShowMovement197(it) }')
edit('session?.dismissMovement195()','session?.dismissMovement195()\n                                        session?.dismissMovement197()')
edit('if (gameFour && session != null) {\n                                            response.putAll(session.telemetry195())','''if (gameChoice && session != null) {
                                            response.putAll(session.telemetry197())
                                            if (session.controlFrames197.size == 6) response["controlFrames197"] = session.controlFrames197
                                        }
                                        if (gameFour && session != null) {
                                            response.putAll(session.telemetry195())''')
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
def u(a,b):
    global d
    assert d.count(a)==1,(a[:160],d.count(a))
    d=d.replace(a,b)
for var,q in [('operation',"'"),('_x11Operation',"'"),('_x11Operation','"')]:
    a=f"{var} == {q}testWineGame196{q}"
    assert a in d,a
    # Only extend the parenthesized combined conditions, not mode-196 telemetry.
    d=d.replace(a+")",a+f" || {var} == {q}testWineGame197{q})")
u("onTap: _busy ? null : () => _x11('testWineGame196'),\n          )),","""onTap: _busy ? null : () => _x11('testWineGame196'),
          )),
          Card(child: ListTile(
            title: Text(t('استيراد ملف اختيار الاتجاه 197', 'Import reviewed direction-choice 197 bootstrap')),
            subtitle: const Text('gui197-choice-control-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame197'),
          )),
          Card(child: ListTile(
            title: Text(t('اختبار اختيار الاتجاه 197', 'Test Freedoom direction choice 197')),
            subtitle: Text(t('اختر أي اتجاه خمس مرات. يمكن التكرار.', 'Choose any direction five times. Repeats allowed.')),
            onTap: _busy ? null : () => _x11('testWineGame197'),
          )),""")
u('  int _movement195Index = -1;','  int _movement195Index = -1;\n  int _movement197Index = -1;')
u('      _movement195Index = -1;','      _movement195Index = -1;\n      _movement197Index = -1;')
# A native panel renders the live staged snapshots; Flutter accounts for each handoff.
a=d.index("                    final image195 = packet['control195Frame'];")
b=d.index("\n                    }",a)+len("\n                    }")
block=d[a:b].replace('195','197').replace("(operation == 'testWineGame197' || operation == 'testWineGame196' || operation == 'testWineGame197')","operation == 'testWineGame197'").replace("(operation == 'testWineGame197' || operation == 'testWineGame196')","operation == 'testWineGame197'").replace('index197 < 4','index197 < 5').replace('                        _movement197Frame = image197;\n','')
assert '_movement197Frame' not in block
d=d[:b]+'\n'+block+d[b:]
a=d.index("final gameMarker = gameOk ?")
b=d.index("\n",a)
d=d[:b]+"""
                        if (operation == 'testWineGame197') {
                          final shown = result['movement197Shown'];
                          final taps = result['movement197Taps'];
                          final accepted = result['movement197Accepted'];
                          final choiceOk = gameOk && _movement197Index == 4 &&
                              shown is List && shown.length == 5 && shown.every((e) => e == true) &&
                              taps is List && taps.length == 5 && taps.every((e) => e == 1) &&
                              accepted is List && accepted.length == 5 && accepted.every((e) => e == true) &&
                              result['movement197PanelCount'] == 1 &&
                              result['movement197PanelUpdates'] == 5 &&
                              prior.split('\\n').contains('PLAYFORGE_ANDROID_GAME_197_MOVEMENT_OK');
                          final marker197 = choiceOk ? 'PLAYFORGE_ANDROID_GAME_197_CHOICE_OK' : 'PLAYFORGE_ANDROID_GAME_197_CHOICE_INCOMPLETE';
                          result['message'] = "${result['message']}\\nMovement 197 images accepted: ${_movement197Index + 1}/5\\nNative control screens: ${result['movement197PanelCount']}\\nPanel scene updates: ${result['movement197PanelUpdates']}/5\\nNative taps: $taps\\nNative requests: $accepted\\nNative dialog error: ${result['movement197Error'] ?? ''}\\n$marker197";
                        }"""+d[b:]
u("if (_x11Result != null) _diagnosticReport(),","""if (_x11Result?['controlFrames197'] is List &&
              (_x11Result!['controlFrames197'] as List).length == 6)
            Card(child: Column(children: [
              Text(t('صور الحركة الست المثبتة', 'Six verified movement images')),
              for (final frame in (_x11Result!['controlFrames197'] as List))
                if (frame is Uint8List && frame.isNotEmpty && frame.length <= 1048576)
                  Image.memory(frame, fit: BoxFit.contain),
            ])),
          if (_x11Result != null) _diagnosticReport(),""")
assert 'PLAYFORGE_ANDROID_GAME_196_PANEL_OK' in d
ui.write_text(d)
print("PLAYFORGE_197_ANDROID_CHOICE_SCOPE_OK")
