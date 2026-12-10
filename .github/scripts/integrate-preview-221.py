from pathlib import Path
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
p=root/"MainActivity.kt"
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,(a[:150],s.count(a))
    s=s.replace(a,b)
# Separate import. Preserve all prior files and hash gates.
edit("private val game217Request = 7233","private val game217Request = 7233\n    private val game221Request = 7234")
edit("&& requestCode != game217Request) return","&& requestCode != game217Request && requestCode != game221Request) return")
edit("game217Request -> importGame217(uri)","game217Request -> importGame217(uri)\n                    game221Request -> importGame221(uri)")
edit('"importGame217", "testWineGame217", "ackGame199"','"importGame217", "testWineGame217", "importGame221", "testWineGame221", "ackGame199"')
edit('if (call.method == "importGame217" ||','if (call.method == "importGame221" || call.method == "importGame217" ||')
edit('"importGame217" -> game217Request','"importGame217" -> game217Request\n                            "importGame221" -> game221Request')
a=s.index("    private val game217Bytes =")
b=s.index("    private fun encodeGame189Png(",a)
clone=s[a:b].replace("game217","game221").replace("Game217","Game221").replace("Game 217","Game 221").replace("GAME_217","GAME_221").replace("gui216-preview-before-touch-bootstrap","gui220-variable-controls-bootstrap").replace("23738019L","23738511L").replace("3edea3d5da086301fe48fc34e860b5bbef36d2266cf7f84933ea0d4c3e8c3da6","27be03190f43b063c52be1dbe118e6eb7bfed6e500c4c03f018bc0faeec489d3")
assert "game221Source()" in clone and "23738511L" in clone and "gui220-variable-controls-bootstrap.cpio.gz" in clone
s=s[:b]+clone+s[b:]
# New entry does not activate the legacy fixed-count game decoders.
edit('|| call.method == "testWineGame217") {','|| call.method == "testWineGame217" || call.method == "testWineGame221") {')
edit('val gameInteractive217 = call.method == "testWineGame217"','val game221 = call.method == "testWineGame221"\n                    val gameInteractive217 = call.method == "testWineGame217"')
edit('val game = call.method == "testWineGame189" || gameLive','val game = call.method == "testWineGame189" || gameLive || game221')
edit('.setMessage(if (gameInteractive217)', '.setMessage(if (game221) "Start authorizes exactly one fixed diagnostic click. Then 20 demo frames, a live HD preview, 1–12 user touch movements, and explicit Finish. Offline diagnostic only, stay in the app. / بدء الاختبار يسمح بنقرة تشخيص واحدة ثم تحكم يدوي من حركة إلى 12 حركة وإيقاف صريح. ابق داخل التطبيق." else if (gameInteractive217)')
edit('.setPositiveButton(if (external) "Start automatic test / بدء الاختبار التلقائي"', '.setPositiveButton(if (game221) "Start / بدء جلسة اللعب" else if (external) "Start automatic test / بدء الاختبار التلقائي"')
edit('gameHd202, gameBinary210, gameInteractive217) else null','gameHd202, gameBinary210, gameInteractive217, game221) else null')
edit('val gameInteractive217: Boolean = false) {','val gameInteractive217: Boolean = false, val game221: Boolean = false) {')
edit('        var gameFrames: List<ByteArray> = emptyList()', '''        val native221 = if (game221) GameNativeSession221(this@MainActivity) { !cancelled && controlForeground191() } else null
        fun runNative221(child: Process, dir: File) {
            val session = checkNotNull(native221)
            inputStatus = "waiting_for_guest"
            val start = android.os.SystemClock.elapsedRealtime()
            session.run(child,dir,{ deliveredCount() >= 1 }) {
                inputWaitMs = android.os.SystemClock.elapsedRealtime()-start
                inputReadinessVerified = true
                inputStatus = "confirmed"
            }
            if (session.failureDetail().isNotEmpty()) {
                inputFailureDetail = session.failureDetail()
                inputStatus = "failed:native221"
            }
        }
        var gameFrames: List<ByteArray> = emptyList()''')
edit('init { require(!gameInteractive217 || gameBinary210);','init { require(!game221 || (game && external && pointer && fragment && !gameLive && !gameBinary210)); require(!gameInteractive217 || gameBinary210);')
# Forward normalized complete console lines only, before the old diagnostic parsers.
edit('                line.reset()\n                control197?.let', '                line.reset()\n                native221?.acceptConsole(text)\n                control197?.let')
# Keep the launcher resource checks, reviewed engine, disposable disk, and network isolation.
edit('val gameInteractive217 = live?.gameInteractive217 == true','val game221 = live?.game221 == true\n              val gameInteractive217 = live?.gameInteractive217 == true')
edit('val gameSource = if (gameInteractive217)','val gameSource = if (game221) game221Source().also { verifyGame221Source(it) } else if (gameInteractive217)')
edit('val gameBytes = if (gameInteractive217)','val gameBytes = if (game221) game221Bytes else if (gameInteractive217)')
edit('val gameSha = if (gameInteractive217)','val gameSha = if (game221) game221Sha else if (gameInteractive217)')
edit('val dir = if (live?.gameBinary210 == true) {','val dir = if (live?.gameBinary210 == true || game221) {')
edit('val binarySocket = File(dir, "binary210.sock")\n              if (gameBinary210) {','val binarySocket = File(dir, "binary210.sock")\n              if (gameBinary210 || game221) {')
edit('phases.add("PLAYFORGE_ANDROID_BINARY_210_SELECTED")','phases.add(if (game221) "PLAYFORGE_ANDROID_NATIVE_221_SELECTED" else "PLAYFORGE_ANDROID_BINARY_210_SELECTED")')
edit('*(if (gameBinary210) arrayOf("-serial", "unix:binary210.sock,server=on,wait=off")','*(if (gameBinary210 || game221) arrayOf("-serial", "unix:binary210.sock,server=on,wait=off")')
edit('if (output.size() + n > (if (gameHd202) 16777216','if (output.size() + n > (if (gameHd202 || game221) 16777216')
edit('checkNotNull(live).runFixedInput(child, pointerSocket)','if (game221) checkNotNull(live).runNative221(child,dir) else checkNotNull(live).runFixedInput(child, pointerSocket)')
edit('if (gameHd202) 1000000L else 300000L','if (gameHd202 || game221) 1000000L else 300000L')
edit('val complete = finished && !reader.isAlive && !incomplete.get() && binaryWorker?.isAlive != true','val complete = finished && !reader.isAlive && !incomplete.get() && binaryWorker?.isAlive != true && (!game221 || inputWorker?.isAlive == false)')
edit('val gamePixels = if (game && complete','val gamePixels = if (game && !game221 && complete')
edit('val gameVerified = !game || (if (gameStream199) game199Verified else gamePixels.size == GameFrame189Decoder.COUNT)','''val nativeVerified221 = game221 && live?.native221?.verifyReport(exit,complete,report) == true
    if (game221) {
        phases.add("Native HD 221 frames accepted: " + (live?.native221?.acceptedFrames() ?: 0))
        phases.add("Native HD 221 movements: " + (live?.native221?.movementCount() ?: 0))
        phases.add("Native HD 221 failure: " + (live?.native221?.failureDetail() ?: "missing session"))
    }
    val gameVerified = !game || (if (game221) nativeVerified221 else if (gameStream199) game199Verified else gamePixels.size == GameFrame189Decoder.COUNT)''')
# Retain independently checked fixed GUI regressions; the new panel owns game frames.
edit('if (game) {\n                          check(checkNotNull(live).deliveredCount() == frameCount)','''if (game221) {
                          check(checkNotNull(live).deliveredCount() == frameCount && nativeVerified221)
                          phases.add("PLAYFORGE_ANDROID_GAME_221_NATIVE_TRANSPORT_OK")
                          phases.add("Bounded native HD transport; not independent tic analysis or measured FPS.")
                      } else if (game) {
                          check(checkNotNull(live).deliveredCount() == frameCount)''')
# No new package IDs, permissions, network, or arbitrary executable paths.
assert s.count('unix:binary210.sock,server=on,wait=off')==1
assert '"-nic", "none"' in s and 'game217Source().also { verifyGame217Source(it) }' in s
p.write_text(s)

ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
lines=d.splitlines(keepends=True)
# The new native mode only needs legacy fixed-frame polling and cancellation.
for i,line in enumerate(lines):
    if ("final isWine11Live =" in line or "final wineFrameCount =" in line or
        "'cancelWineGui180Live' : 'cancelFixedVmLiveBoot'" in line or
        ("if (_x11Operation == 'testFixedVmLiveBoot'" in line and "Card(child:" in line) or
        "Text('FRAME ${_liveFrameIndex" in line):
        # Preserve Dart interpolation and legacy conditions; include new mode
        # only in general diagnostic polling and cancellation, never old game ACKs.
        for var,q in [("operation","'"),("_x11Operation","'"),("_x11Operation",'"')]:
            old=f"{var} == {q}testWineGame217{q}"
            if old in line:
                line=line.replace(old,f"({old} || {var} == {q}testWineGame221{q})")
        lines[i]=line
d="".join(lines)
# Separate final status: native acceptance is not the legacy Flutter game index.
anchor="                      if ((operation == 'testWineGame190'"
assert d.count(anchor)==1
d=d.replace(anchor,"""                      if (operation == 'testWineGame221') {
                        final nativeOk = ok && prior.split('\\n').contains('PLAYFORGE_ANDROID_GAME_221_NATIVE_TRANSPORT_OK');
                        result['message'] = "${result['message']}\\n${nativeOk ? 'PLAYFORGE_ANDROID_GAME_221_NATIVE_LIVE_OK' : 'PLAYFORGE_ANDROID_GAME_221_NATIVE_LIVE_INCOMPLETE'}";
                      }
"""+anchor)
anchor="onTap: _busy ? null : () => _x11('testWineGame217'),\n          )),"
assert d.count(anchor)==1
d=d.replace(anchor,anchor+"""
          Card(child: ListTile(
            title: Text(t('استيراد ملف التشغيل 220', 'Import reviewed 220 game bootstrap')),
            subtitle: const Text('gui220-variable-controls-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame221'),
          )),
          Card(child: ListTile(
            title: Text(t('جلسة اللعب HD 221', 'Native HD game session 221')),
            subtitle: Text(t('تشخيص دون شبكة — 1 إلى 12 حركة يدوية وإنهاء صريح.', 'Offline bounded diagnostic — 1 to 12 manual movements and explicit finish.')),
            onTap: _busy ? null : () => _x11('testWineGame221'),
          )),""")
ui.write_text(d)
print("PLAYFORGE_221_NATIVE_LAUNCH_INTEGRATION_OK")
