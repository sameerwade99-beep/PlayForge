from pathlib import Path
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
def change(path, pairs):
    s=path.read_text()
    for a,b in pairs:
        assert s.count(a)==1,(str(path),a,s.count(a))
        s=s.replace(a,b)
    path.write_text(s)
change(root/"GameSessionPolicy221.kt",[
("internal class GameSessionPolicy221 {", """internal enum class GameLimits221(val moves: Int, val lastFrame: Int, val minSpanMs: Long) {
    SHORT(12,63,15000L), EXTENDED(24,159,90000L)
}
internal class GameSessionPolicy221(private val limits: GameLimits221 = GameLimits221.SHORT) {"""),
("completed < 12","completed < limits.moves"),
("completed in 1..12","completed in 1..limits.moves"),
("step in 1..13","step in 1..(limits.moves+1)"),
("index in 0..63","index in 0..limits.lastFrame"),
("index in 31..63","index in 31..limits.lastFrame"),
("nowMs - start >= 15000L","nowMs - start >= limits.minSpanMs"),
("index != 63","index != limits.lastFrame")
])
change(root/"GameFrameWire221.kt",[
("fun read(input: InputStream, expectedIndex: Int): Frame {","fun read(input: InputStream, expectedIndex: Int, limits: GameLimits221 = GameLimits221.SHORT): Frame {"),
("expectedIndex in 0..63","expectedIndex in 0..limits.lastFrame")
])
change(root/"GameTransport221.kt",[
("private val abortVm: () -> Unit\n","private val abortVm: () -> Unit,\n    private val limits: GameLimits221 = GameLimits221.SHORT\n"),
("GameSessionPolicy221()","GameSessionPolicy221(limits)"),
("index in 0..63","index in 0..limits.lastFrame"),
("GameFrameWire221.read(input, expected)","GameFrameWire221.read(input, expected, limits)")
])
change(root/"GameLocalSockets221.kt",[
("private val foreground: () -> Boolean\n","private val foreground: () -> Boolean,\n    private val limits: GameLimits221\n"),
("{ SystemClock.elapsedRealtime() }, { abort() })","{ SystemClock.elapsedRealtime() }, { abort() }, limits)"),
("step in 1..13","step in 1..(limits.moves+1)"),
("foreground: () -> Boolean): GameLocalSockets221","foreground: () -> Boolean, limits: GameLimits221 = GameLimits221.SHORT): GameLocalSockets221"),
("GameLocalSockets221(child,control,frames,foreground)","GameLocalSockets221(child,control,frames,foreground,limits)")
])
change(root/"GameNativeSession221.kt",[
("private val activity: Activity,","private val activity: Activity,\n    private val limits: GameLimits221 = GameLimits221.SHORT,"),
('private val actions = ArrayBlockingQueue<Action>(2)','private val actions = ArrayBlockingQueue<Action>(2)\n    @Volatile private var firstLiveAckMs = -1L\n    @Volatile private var finalLiveAckMs = -1L\n    fun deliverySpanMs(): Long = if(firstLiveAckMs >= 0 && finalLiveAckMs >= firstLiveAckMs) finalLiveAckMs-firstLiveAckMs else 0L'),
('check(actions.isEmpty() && held == null && step in 1..13)','check(actions.isEmpty() && held == null && step in 1..(limits.moves+1))'),
('step <= 12','step <= limits.moves'),
('if(step==13) "بلغت حد 12 حركة — أنه الجلسة"','if(step==limits.moves+1) "بلغت حد ${limits.moves} حركة — أنه الجلسة"'),
('GameLocalSockets221.connect(process,workspace,::active)','GameLocalSockets221.connect(process,workspace,::active,limits)'),
('for(i in 0..63)','for(i in 0..limits.lastFrame)'),
('link.acknowledgeDisplayed(f)\n                        frames=i+1','link.acknowledgeDisplayed(f)\n                        val ackTime=SystemClock.elapsedRealtime()\n                        if(i==20) firstLiveAckMs=ackTime\n                        if(i>=20) finalLiveAckMs=ackTime\n                        frames=i+1'),
('for(step in 1..13)','for(step in 1..(limits.moves+1))'),
('if(step==13) link.canStopControls','if(step==limits.moves+1) link.canStopControls'),
('check(step<=12 && a.edge==Edge.DOWN)','check(step<=limits.moves && a.edge==Edge.DOWN)'),
('movements in 1..12','movements in 1..limits.moves'),
('frames !in 32..64','frames !in 32..(limits.lastFrame+1)'),
('movements !in 1..12','movements !in 1..limits.moves')
])
# Keep both guest imports, fixed hashes, and all existing launcher checks.
p=root/"MainActivity.kt"
s=p.read_text()
a=s.index("    private val game221Bytes =")
b=s.index("    private fun encodeGame189Png(",a)
clone=s[a:b].replace("game221","game222").replace("Game221","Game222").replace("Game 221","Game 222").replace("GAME_221","GAME_222").replace("gui220-variable-controls-bootstrap","gui222-extended-session-bootstrap").replace("23738511L","23738527L").replace("27be03190f43b063c52be1dbe118e6eb7bfed6e500c4c03f018bc0faeec489d3","fb4bde5faaa81a86759c2b25223bc000665072a5735453a199388b7a7e452290")
assert "game222Source()" in clone and "23738527L" in clone and "gui222-extended-session-bootstrap.cpio.gz" in clone
p.write_text(s[:b]+clone+s[b:])
change(p,[
("private val game221Request = 7234","private val game221Request = 7234\n    private val game222Request = 7235"),
("&& requestCode != game221Request) return","&& requestCode != game221Request && requestCode != game222Request) return"),
("game221Request -> importGame221(uri)","game221Request -> importGame221(uri)\n                    game222Request -> importGame222(uri)"),
('"importGame221", "testWineGame221", "ackGame199"','"importGame221", "testWineGame221", "importGame222", "testWineGame222", "ackGame199"'),
('if (call.method == "importGame221" ||','if (call.method == "importGame222" || call.method == "importGame221" ||'),
('"importGame221" -> game221Request','"importGame221" -> game221Request\n                            "importGame222" -> game222Request'),
('|| call.method == "testWineGame221") {','|| call.method == "testWineGame221" || call.method == "testWineGame222") {'),
('val game221 = call.method == "testWineGame221"','val extended222 = call.method == "testWineGame222"\n                    val game221 = call.method == "testWineGame221" || extended222'),
('.setMessage(if (game221)', '.setMessage(if (extended222) "Offline extended diagnostic: one authorized startup click, 1–24 manual movements, explicit Finish and at least 90 seconds of interactive HD delivery. Finish may wait for the remaining delivery interval. / جلسة ممتدة: من حركة إلى 24 حركة، وإنهاء صريح، وعرض تفاعلي لمدة 90 ثانية على الأقل." else if (game221)'),
('gameInteractive217, game221) else null','gameInteractive217, game221, extended222) else null'),
('val game221: Boolean = false) {','val game221: Boolean = false, val extended222: Boolean = false) {'),
('GameNativeSession221(this@MainActivity) {','GameNativeSession221(this@MainActivity, if (extended222) GameLimits221.EXTENDED else GameLimits221.SHORT) {'),
('val game221 = live?.game221 == true','val game221 = live?.game221 == true\n              val extended222 = live?.extended222 == true'),
('val gameSource = if (game221)','val gameSource = if (extended222) game222Source().also { verifyGame222Source(it) } else if (game221)'),
('val gameBytes = if (game221)','val gameBytes = if (extended222) game222Bytes else if (game221)'),
('val gameSha = if (game221)','val gameSha = if (extended222) game222Sha else if (game221)'),
('phases.add("Native HD 221 frames accepted: "','phases.add("Native session mode: " + (if (extended222) "extended222" else "short221"))\n        phases.add("Native HD delivery span ms: " + (live?.native221?.deliverySpanMs() ?: 0L))\n        phases.add("Native HD 221 frames accepted: "'),
('phases.add("PLAYFORGE_ANDROID_GAME_221_NATIVE_TRANSPORT_OK")','phases.add(if (extended222) "PLAYFORGE_ANDROID_GAME_222_EXTENDED_TRANSPORT_OK" else "PLAYFORGE_ANDROID_GAME_221_NATIVE_TRANSPORT_OK")')
])
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
lines=d.splitlines(keepends=True)
for i,line in enumerate(lines):
    if ("final isWine11Live =" in line or "final wineFrameCount =" in line or
        "'cancelWineGui180Live' : 'cancelFixedVmLiveBoot'" in line or
        ("if (_x11Operation == 'testFixedVmLiveBoot'" in line and "Card(child:" in line) or
        "Text('FRAME ${_liveFrameIndex" in line):
        for var in ("operation","_x11Operation"):
            old=f"{var} == 'testWineGame221'"
            line=line.replace(old,old+f" || {var} == 'testWineGame222'")
        lines[i]=line
d="".join(lines)
anchor="                      if (operation == 'testWineGame221') {"
assert d.count(anchor)==1
d=d.replace(anchor,"""                      if (operation == 'testWineGame222') {
                        final extendedOk = ok && prior.split('\\n').contains('PLAYFORGE_ANDROID_GAME_222_EXTENDED_TRANSPORT_OK');
                        result['message'] = "${result['message']}\\n${extendedOk ? 'PLAYFORGE_ANDROID_GAME_222_EXTENDED_LIVE_OK' : 'PLAYFORGE_ANDROID_GAME_222_EXTENDED_LIVE_INCOMPLETE'}";
                      }
"""+anchor)
anchor="onTap: _busy ? null : () => _x11('testWineGame221'),\n          )),"
assert d.count(anchor)==1
d=d.replace(anchor,anchor+"""
          Card(child: ListTile(
            title: Text(t('استيراد ملف اللعب الممتد 222', 'Import extended 222 bootstrap')),
            subtitle: const Text('gui222-extended-session-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame222'),
          )),
          Card(child: ListTile(
            title: Text(t('جلسة اللعب الممتد HD 222', 'Extended HD game session 222')),
            subtitle: Text(t('حتى 24 حركة وعرض تفاعلي لا يقل عن 90 ثانية.', 'Up to 24 movements and at least 90 seconds of interactive delivery.')),
            onTap: _busy ? null : () => _x11('testWineGame222'),
          )),""")
ui.write_text(d)
print("PLAYFORGE_222_DUAL_MODE_SOURCE_INTEGRATION_OK")
