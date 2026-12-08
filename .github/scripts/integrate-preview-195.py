from pathlib import Path
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,(a[:160],s.count(a))
    s=s.replace(a,b)
def addclone(a,b,transform):
    global s
    start=s.index(a)
    end=s.index(b,start)
    s=s[:end]+transform(s[start:end])+s[end:]
edit('private val game194Request = 7226','private val game194Request = 7226\n    private val game195Request = 7227')
edit('&& requestCode != game194Request) return','&& requestCode != game194Request && requestCode != game195Request) return')
edit('game194Request -> importGame194(uri)','game194Request -> importGame194(uri)\n                    game195Request -> importGame195(uri)')
edit('"importGame194", "testWineGame194", "sendGameForward191"','"importGame194", "testWineGame194", "importGame195", "testWineGame195", "sendGameForward191"')
edit('if (call.method == "importGame194" ||','if (call.method == "importGame195" || call.method == "importGame194" ||')
edit('"importGame194" -> game194Request','"importGame194" -> game194Request\n                            "importGame195" -> game195Request')
edit('|| call.method == "testWineGame194") {','|| call.method == "testWineGame194" || call.method == "testWineGame195") {')
edit('val gameTwo = call.method == "testWineGame194"','val gameFour = call.method == "testWineGame195"\n                    val gameTwo = call.method == "testWineGame194"')
edit('val gameLive = call.method == "testWineGame190" || gameControl || gameTwo','val gameLive = call.method == "testWineGame190" || gameControl || gameTwo || gameFour')
edit('.setMessage(if (gameTwo) "Two bounded offline movements', '.setMessage(if (gameFour) "Four bounded offline movements in one recording. Tap Forward, Backward, Left, Right when each Android prompt appears. / اضغط تقدم ثم تراجع ثم التفات يسارا ثم يمينا عند ظهور النوافذ. لا تغادر التطبيق." else if (gameTwo) "Two bounded offline movements')
edit('fragment, pointer, external, game, gameLive, gameControl, gameTwo) else null','fragment, pointer, external, game, gameLive, gameControl, gameTwo, gameFour) else null')
addclone('    private val game194Bytes =','    private fun encodeGame189Png(',lambda x:x.replace('game194','game195').replace('Game194','Game195').replace('gui194-two-movements-bootstrap','gui195-four-movements-bootstrap').replace('GAME_194','GAME_195').replace('Game 194','Game 195').replace('23726252L','23726513L').replace('6ae0eac9f00d03d63692a08d436a79697660493db47cdcc663eb57b43a766a85','806e6656af7cf620e38ab42500f9f9f86684a2a5a17aec36b2761b6f4cfe5078'))
edit('val gameSource = if (gameTwo) game194Source()', 'val gameFour = live?.gameFour == true\n              val gameSource = if (gameFour) game195Source().also { verifyGame195Source(it) } else if (gameTwo) game194Source()')
edit('val gameBytes = if (gameTwo) game194Bytes','val gameBytes = if (gameFour) game195Bytes else if (gameTwo) game194Bytes')
edit('val gameSha = if (gameTwo) game194Sha','val gameSha = if (gameFour) game195Sha else if (gameTwo) game194Sha')
edit('check(checkNotNull(live).finishGame190(exit, complete, frames))','''check(checkNotNull(live).finishGame190(exit, complete, frames))
                          if (gameFour) {
                              val proof = checkNotNull(live).finishControl195(exit, complete, report)
                              phases.add("PLAYFORGE_ANDROID_GAME_195_MOVEMENT_OK")
                              phases.add("Forward tics: " + proof.forwardTics + "/" + proof.totalTics)
                              phases.add("Backward tics: " + proof.backwardTics + "/" + proof.totalTics)
                              phases.add("Left tics: " + proof.leftTics + "/" + proof.totalTics)
                              phases.add("Right tics: " + proof.rightTics + "/" + proof.totalTics)
                              phases.add("Before RGB SHA256: " + proof.before)
                              phases.add("Middle RGB SHA256: " + proof.middle)
                              phases.add("After backward RGB SHA256: " + proof.after)
                              phases.add("After left RGB SHA256: " + proof.left)
                              phases.add("After right RGB SHA256: " + proof.right)
                              phases.add("Record SHA256: " + proof.recordSha256)
                          }''')
edit('val gameTwo: Boolean = false) {','val gameTwo: Boolean = false, val gameFour: Boolean = false) {')
edit('require(!gameTwo || (gameLive && !gameControl));','require(!gameFour || (gameLive && !gameControl && !gameTwo)); require(!gameTwo || (gameLive && !gameControl));')
def session(x):
    x=x.replace('194','195').replace('gameTwo','gameFour').replace('confirmedBoth()','confirmedAll()')
    x=x.replace('arrayOfNulls<ByteArray>(2)','arrayOfNulls<ByteArray>(4)').replace('BooleanArray(2)','BooleanArray(4)').replace('IntArray(2)','IntArray(4)').replace('0..1','0..3').replace('0..2','0..4')
    a='''                val forward = step == 0
                val label = if (forward) "تقدم ↑ / Forward" else "تراجع ↓ / Backward"'''
    b='''                val label = listOf("تقدم ↑ / Forward", "تراجع ↓ / Backward", "التفات يسارا ← / Left", "التفات يمينا → / Right")[step]'''
    assert x.count(a)==1
    x=x.replace(a,b).replace('.setTitle(if (forward) "1/2 — تقدم / Forward" else "2/2 — تراجع / Backward")','.setTitle((step+1).toString() + "/4 — " + label)')
    return x
addclone('        private val control194 =','        private val forwardGate191 =',session)
a=s.index('        private fun runMovement194(')
b=s.index('\n        }',a)+len('\n        }')
serial=s[a:b].replace('runMovement194','runMovement195').replace('movementGate194','movementGate195').replace('Movement 194','Movement 195')
old=r'(if (step == 0) "PF_ARMED_GAME_191\n" else "PF_ARMED_SECOND_194\n")'
new=r'(when(step) { 0 -> "PF_ARMED_GAME_191\n"; 1 -> "PF_ARMED_SECOND_194\n"; 2 -> "PF_ARMED_LEFT_195\n"; 3 -> "PF_ARMED_RIGHT_195\n"; else -> error("Invalid direction") })'
assert serial.count(old)==1
serial=serial.replace(old,new)
s=s[:b]+'\n'+serial+s[b:]
edit('runMovement194(child, socket, 1)\n                    }','runMovement194(child, socket, 1)\n                    }\n                    if (gameFour) {\n                        for (step in 0..3) runMovement195(child, socket, step)\n                    }')
edit('line.reset()\n                control194?.let','''line.reset()
                control195?.let { parser ->
                    parser.accept(text)
                    when (text) {
                        "PF191_EVIDENCE_FRAME_END before", "PF191_EVIDENCE_FRAME_END middle",
                        "PF191_EVIDENCE_FRAME_END after", "PF191_EVIDENCE_FRAME_END left" -> synchronized(this) {
                            val step = when(text.substringAfterLast(' ')) { "before" -> 0; "middle" -> 1; "after" -> 2; else -> 3 }
                            check(!cancelled && images195[step] == null)
                            images195[step] = encodeGame189Png(parser.provisionalFrame(step))
                        }
                        "PF191_HOST_INPUT_READY" -> movementGate195.markGuestReady(0)
                        "PF194_SECOND_INPUT_READY" -> movementGate195.markGuestReady(1)
                        "PF195_LEFT_INPUT_READY" -> movementGate195.markGuestReady(2)
                        "PF195_RIGHT_INPUT_READY" -> movementGate195.markGuestReady(3)
                        "PF191_HOST_FORWARD_TOKEN_ACCEPTED" -> movementGate195.markAccepted(0)
                        "PF194_BACKWARD_TOKEN_ACCEPTED" -> movementGate195.markAccepted(1)
                        "PF195_LEFT_TOKEN_ACCEPTED" -> movementGate195.markAccepted(2)
                        "PF195_RIGHT_TOKEN_ACCEPTED" -> movementGate195.markAccepted(3)
                    }
                }
                control194?.let''')
edit('+ pollControl194()','+ pollControl194() + pollControl195()')
edit('(response["control194Ready"] as? Int)?.let { session?.maybeShowMovement194(it) }','(response["control194Ready"] as? Int)?.let { session?.maybeShowMovement194(it) }\n                    (response["control195Ready"] as? Int)?.let { session?.maybeShowMovement195(it) }')
edit('session?.dismissMovement194()','session?.dismissMovement194()\n                                        session?.dismissMovement195()')
edit('if (gameTwo && session != null) {\n                                            response.putAll(session.telemetry194())','''if (gameFour && session != null) {
                                            response.putAll(session.telemetry195())
                                            if (session.controlFrames195.size == 5) response["controlFrames195"] = session.controlFrames195
                                        }
                                        if (gameTwo && session != null) {
                                            response.putAll(session.telemetry194())''')
assert '23726513L' in s and 'PLAYFORGE_ANDROID_GAME_194_MOVEMENT_OK' in s
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
def u(a,b):
    global d
    assert d.count(a)==1,(a[:160],d.count(a))
    d=d.replace(a,b)
for var,q in [('operation',"'"),('_x11Operation',"'"),('_x11Operation','"')]:
    a=f"({var} == {q}testWineGame190{q} || {var} == {q}testWineGame191{q} || {var} == {q}testWineGame194{q})"
    b=a[:-1]+f" || {var} == {q}testWineGame195{q})"
    assert a in d,a
    d=d.replace(a,b)
u("onTap: _busy ? null : () => _x11('testWineGame194'),\n          )),","""onTap: _busy ? null : () => _x11('testWineGame194'),
          )),
          Card(child: ListTile(
            title: Text(t('استيراد ملف الاتجاهات الأربعة 195', 'Import reviewed four-direction 195 bootstrap')),
            subtitle: const Text('gui195-four-movements-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame195'),
          )),
          Card(child: ListTile(
            title: Text(t('اختبار الاتجاهات الأربعة 195', 'Test Freedoom four directions 195')),
            subtitle: Text(t('اضغط تقدم ثم تراجع ثم يسارا ثم يمينا عند ظهور النوافذ.', 'Tap Forward, Backward, Left, Right in separate Android prompts.')),
            onTap: _busy ? null : () => _x11('testWineGame195'),
          )),""")
u('  int _movement194Index = -1;','  int _movement194Index = -1;\n  Uint8List? _movement195Frame;\n  int _movement195Index = -1;')
u('      _movement194Index = -1;','      _movement194Index = -1;\n      _movement195Frame = null;\n      _movement195Index = -1;')
a=d.index("                    final image194 = packet['control194Frame'];")
b=d.index("\n                    }",a)+len("\n                    }")
clone=d[a:b].replace('194','195').replace('index195 < 2','index195 < 4')
d=d[:b]+'\n'+clone+d[b:]
a=d.index("                        if (operation == 'testWineGame194') {")
b=d.index("\n                        }",a)+len("\n                        }")
clone=d[a:b].replace('194','195').replace('_movement195Index == 1','_movement195Index == 3').replace('length == 2','length == 4').replace('}/2','}/4').replace('final both =','final all =').replace('= both ?','= all ?')
d=d[:b]+'\n'+clone+d[b:]
u("if (_x11Result != null) _diagnosticReport(),","""if (_x11Operation == 'testWineGame195' && _movement195Frame != null)
            Card(child: Column(children: [
              Text([t('قبل التقدم', 'Before forward'), t('قبل التراجع', 'Before backward'),
                t('قبل الالتفات يسارا', 'Before left'), t('قبل الالتفات يمينا', 'Before right')][_movement195Index]),
              Image.memory(_movement195Frame!, fit: BoxFit.contain, gaplessPlayback: true),
            ])),
          if (_x11Result?['controlFrames195'] is List &&
              (_x11Result!['controlFrames195'] as List).length == 5)
            Card(child: Column(children: [
              Text(t('صور الحركة الخمس المثبتة', 'Five verified movement images')),
              for (final frame in (_x11Result!['controlFrames195'] as List))
                if (frame is Uint8List && frame.isNotEmpty && frame.length <= 1048576)
                  Image.memory(frame, fit: BoxFit.contain),
            ])),
          if (_x11Result != null) _diagnosticReport(),""")
assert 'PLAYFORGE_ANDROID_GAME_195_TOUCH_OK' in d and 'PLAYFORGE_ANDROID_GAME_194_TOUCH_OK' in d
ui.write_text(d)
print("PLAYFORGE_195_ANDROID_FOUR_MOVEMENT_SCOPE_OK")
