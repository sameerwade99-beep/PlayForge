from pathlib import Path
import re
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
p=root/"MainActivity.kt"
s=p.read_text()
def edit(a,b,n=1):
    global s
    assert s.count(a)==n,(a[:140],s.count(a))
    s=s.replace(a,b)
edit('private val game199Request = 7230','private val game199Request = 7230\n    private val game202Request = 7231')
edit('&& requestCode != game199Request) return','&& requestCode != game199Request && requestCode != game202Request) return')
edit('game199Request -> importGame199(uri)','game199Request -> importGame199(uri)\n                    game202Request -> importGame202(uri)')
edit('"testWineGame199", "ackGame199"','"testWineGame199", "importGame202", "testWineGame202", "ackGame199"')
edit('if (call.method == "importGame199" ||','if (call.method == "importGame202" || call.method == "importGame199" ||')
edit('"importGame199" -> game199Request','"importGame199" -> game199Request\n                            "importGame202" -> game202Request')
edit('|| call.method == "testWineGame199") {','|| call.method == "testWineGame199" || call.method == "testWineGame202") {')
edit('val gameStream199 = call.method == "testWineGame199"','val gameHd202 = call.method == "testWineGame202"\n                    val gameStream199 = call.method == "testWineGame199" || gameHd202')
edit('gamePanel, gameChoice, gameHold, gameStream199) else null','gamePanel, gameChoice, gameHold, gameStream199, gameHd202) else null')
edit('.setMessage(if (gameStream199)','.setMessage(if (gameHd202) "HD 1280x720: 20 verified frames and five bounded touch holds. Offline only. Stay in app. / اختبار HD: عشرون إطارا وخمس حركات دون شبكة." else if (gameStream199)')
a=s.index('    private val game199Bytes =')
b=s.index('    private fun encodeGame189Png(',a)
clone=s[a:b].replace('game199','game202').replace('Game199','Game202').replace('gui199-bounded-frame-stream-bootstrap','gui202-hd720-bootstrap').replace('GAME_199','GAME_202').replace('Game 199','Game 202').replace('23730392L','23734737L').replace('be69992be7ca17de2146074900c2531d9307ac83d98ed65d2d2ee35c69a0ba49','b05dcb86d7e6c7fc9a3fe61b9173547046ffd821ec38509fad86dbe5e297021b')
assert 'game202Source()' in clone and '23734737L' in clone
s=s[:b]+clone+s[b:]
edit('val gameSource = if (gameStream199) game199Source()','val gameHd202 = live?.gameHd202 == true\n              val gameSource = if (gameHd202) game202Source().also { verifyGame202Source(it) } else if (gameStream199) game199Source()')
edit('val gameBytes = if (gameStream199) game199Bytes','val gameBytes = if (gameHd202) game202Bytes else if (gameStream199) game199Bytes')
edit('val gameSha = if (gameStream199) game199Sha','val gameSha = if (gameHd202) game202Sha else if (gameStream199) game199Sha')
edit('if (gameStream199) 8388608 else 1048576','if (gameHd202) 16777216 else if (gameStream199) 8388608 else 1048576',3)
a=s.index('    private fun testWineRaw170(')
b=s.index('    override fun onActivityResult',a)
boot=s[a:b]
old='val end = android.os.SystemClock.elapsedRealtime() + 300000L'
assert boot.count(old)==1,(old,boot.count(old))
s=s[:a]+boot.replace(old,'val end = android.os.SystemClock.elapsedRealtime() + (if (gameHd202) 1000000L else 300000L)')+s[b:]
edit('val gameStream199: Boolean = false) {','val gameStream199: Boolean = false, val gameHd202: Boolean = false) {')
edit('require(!gameStream199 || gameHold);','require(!gameHd202 || gameStream199); require(!gameStream199 || gameHold);')
edit('private val frame199 = if (gameStream199) GameFrame199Session { encodeGame189Png(it) } else null','private val frame199 = if (gameStream199 && !gameHd202) GameFrame199Session { encodeGame189Png(it) } else null\n        private val frame202 = if (gameHd202) GameFrame202Session { encodeGame189Png(it) } else null')
edit('fun game199Accepted(): Int = frame199?.acceptedCount() ?: 0','fun game199Accepted(): Int = frame202?.acceptedCount() ?: frame199?.acceptedCount() ?: 0')
edit('!cancelled && frame199?.acknowledge(index, true, true) == true','!cancelled && (if (gameHd202) frame202?.acknowledge(index, true, true) == true else frame199?.acknowledge(index, true, true) == true)')
edit('!cancelled && frame199?.finish(exit, complete, report.lineSequence()) == true','!cancelled && (if (gameHd202) frame202?.finish(exit, complete, report.lineSequence()) == true else frame199?.finish(exit, complete, report.lineSequence()) == true)')
edit('val p = frame199?.poll(true, true) ?: return emptyMap()','if (gameHd202) {\n                val p = frame202?.poll(true, true) ?: return emptyMap()\n                return mapOf("game199Frame" to p.bytes, "game199Index" to p.index, "guestRunning" to true)\n            }\n            val p = frame199?.poll(true, true) ?: return emptyMap()')
edit('frame199?.accept(text)','frame202?.accept(text)\n                frame199?.accept(text)')
edit('phases.add("PLAYFORGE_ANDROID_GAME_199_NATIVE_OK")','phases.add("PLAYFORGE_ANDROID_GAME_199_NATIVE_OK")\n                              if (gameHd202) phases.add("PLAYFORGE_ANDROID_GAME_202_NATIVE_OK")')
# Widen only the first 198 control readiness deadline for HD; preserve all release/touch deadlines.
a=s.index('        private fun runMovement198(')
b=s.index('\n        }',a)+len('\n        }')
block=s[a:b]
old='val deadline = android.os.SystemClock.elapsedRealtime() + 100000L'
assert block.count(old)==1,(old,block.count(old))
s=s[:a]+block.replace(old,'val deadline = android.os.SystemClock.elapsedRealtime() + (if (gameHd202 && step == 0) 650000L else 100000L)')+s[b:]
# Exact two permitted geometries, no downscaling or fabricated pixels.
edit('check(pixels.size == GameFrame189Decoder.WIDTH * GameFrame189Decoder.HEIGHT)','val hd = pixels.size == GameFrame202Stream.WIDTH * GameFrame202Stream.HEIGHT\n        check(hd || pixels.size == GameFrame189Decoder.WIDTH * GameFrame189Decoder.HEIGHT)\n        val width = if (hd) GameFrame202Stream.WIDTH else GameFrame189Decoder.WIDTH\n        val height = if (hd) GameFrame202Stream.HEIGHT else GameFrame189Decoder.HEIGHT')
edit('android.graphics.Bitmap.createBitmap(pixels, GameFrame189Decoder.WIDTH, GameFrame189Decoder.HEIGHT, android.graphics.Bitmap.Config.ARGB_8888)','android.graphics.Bitmap.createBitmap(pixels, width, height, android.graphics.Bitmap.Config.ARGB_8888)')
# Delegate HD movement decoding to the independently reviewed implementation, keeping old proof type.
anchor='GameControl198Evidence(movementGate198::requestedDirection, movementGate198::releaseSent, if (gameHd202) 16777216 else if (gameStream199) 8388608 else 1048576)'
edit(anchor,anchor[:-1]+', gameHd202)',2)
q=root/"GameControl198Evidence.kt"
c=q.read_text()
def ce(a,b):
    global c
    assert c.count(a)==1,(a,c.count(a))
    c=c.replace(a,b)
ce('private val reportLimit: Int = 1048576) {','private val reportLimit: Int = 1048576, private val hd202: Boolean = false) {')
ce('init { require(reportLimit == 1048576 || reportLimit == 8388608) }','init { require(if (hd202) reportLimit == 16777216 else reportLimit == 1048576 || reportLimit == 8388608) }\n    private val hdEvidence = if (hd202) GameControl202Evidence(requestedDirection, releaseSent) else null')
ce('fun accept(raw: String) {','fun accept(raw: String) {\n        if (hdEvidence != null) { hdEvidence.accept(raw); return }')
ce('fun finish(exit: Int, complete: Boolean): Proof {','''fun finish(exit: Int, complete: Boolean): Proof {
        if (hdEvidence != null) {
            val p = hdEvidence.finish(exit, complete)
            return Proof(p.totalTics,p.commands.map { Movement(it.direction,it.first,it.last) },p.hashes,p.recordSha256)
        }''')
ce('fun provisionalFrame(index: Int): IntArray {','fun provisionalFrame(index: Int): IntArray {\n        if (hdEvidence != null) return hdEvidence.provisionalFrame(index)')
ce('fun frameAfterFinish(index: Int): IntArray {','fun frameAfterFinish(index: Int): IntArray {\n        if (hdEvidence != null) return hdEvidence.frameAfterFinish(index)')
ce('fun rgbSha256(pixels: IntArray): String {','fun rgbSha256(pixels: IntArray): String {\n        if (hdEvidence != null) return hdEvidence.rgbSha256(pixels)')
q.write_text(c)
# Device 202 proved all live frames but showPanel198 rejected its HD bitmap.
# Scope the geometry check to the native 198 panel; keep 196/197 unchanged.
a=s.index('        private fun showPanel198(')
b=s.index('        fun maybeShowMovement198(',a)
panel=s[a:b]
old='check(bitmap.width == 640 && bitmap.height == 480)'
assert panel.count(old)==1,('198 panel geometry',panel.count(old))
panel=panel.replace(old,'''val expectedWidth = if (gameHd202) GameFrame202Stream.WIDTH else GameFrame189Decoder.WIDTH
            val expectedHeight = if (gameHd202) GameFrame202Stream.HEIGHT else GameFrame189Decoder.HEIGHT
            check(bitmap.width == expectedWidth && bitmap.height == expectedHeight) {
                "Control panel bitmap " + bitmap.width + "x" + bitmap.height + "; expected " + expectedWidth + "x" + expectedHeight
            }''')
s=s[:a]+panel+s[b:]
a=s.index('        fun maybeShowMovement198(')
b=s.index('        fun dismissMovement198()',a)
block=s[a:b]
old='dialogError198 = e.javaClass.simpleName'
assert block.count(old)==1
block=block.replace(old,'dialogError198 = e.javaClass.simpleName + ": " + (e.message ?: "control panel initialization failed")')
s=s[:a]+block+s[b:]
assert 'if (gameHd202) GameFrame202Stream.WIDTH else GameFrame189Decoder.WIDTH' in panel
assert 'if (gameHd202) GameFrame202Stream.HEIGHT else GameFrame189Decoder.HEIGHT' in panel
assert 'check(bitmap.width == 640 && bitmap.height == 480)' not in panel
# HD diagnostic only: honor a user's press/release but guarantee a bounded
# minimum time after the guest confirms key-down before sending key-up.
# Old modes keep literal touch timing. No automatic key-down.
g=root/"GameMovement198Gate.kt"
gate=g.read_text()
old='    @Synchronized fun takeUp(i:Int,running:Boolean):ByteArray? {'
assert gate.count(old)==1
gate=gate.replace(old,'''    @Synchronized fun downObserved(i:Int):Boolean =
        !cancelled && i in steps.indices && steps[i].downObserved
'''+old)
g.write_text(gate)
a=s.index('        private fun runMovement198(')
b=s.index('\n        }',a)+len('\n        }')
serial=s[a:b]
old='val releaseDeadline = android.os.SystemClock.elapsedRealtime() + 5000L'
assert serial.count(old)==1
serial=serial.replace(old,old+'\n            var guestDownAt = -1L')
old='val token = movementGate198.takeUp(step, child.isAlive && !cancelled)'
assert serial.count(old)==1
serial=serial.replace(old,'''val now = android.os.SystemClock.elapsedRealtime()
                    if (gameHd202 && guestDownAt < 0L && movementGate198.downObserved(step)) guestDownAt = now
                    val minimumElapsed = !gameHd202 || (guestDownAt >= 0L && now - guestDownAt >= 700L)
                    val token = if (minimumElapsed) movementGate198.takeUp(step, child.isAlive && !cancelled) else null''')
s=s[:a]+serial+s[b:]
# Surface why report acceptance failed rather than treating parser exceptions
# as an unexplained incomplete read. Keep the existing fail-closed behavior.
a=s.index('    private fun testWineRaw170(')
b=s.index('    override fun onActivityResult',a)
boot=s[a:b]
old='val reader = Thread {'
assert boot.count(old)==1,('raw reader',boot.count(old))
boot=boot.replace(old,'val readerFailure = java.util.concurrent.atomic.AtomicReference<String>("")\n              val reader = Thread {')
old='} catch (_: Exception) { incomplete.set(true); if (live != null) child.destroyForcibly() }'
assert boot.count(old)==1
boot=boot.replace(old,''' } catch (e: Exception) {
                      readerFailure.set(e.javaClass.simpleName + ": " + (e.message ?: "reader or evidence validation failed").take(300))
                      incomplete.set(true); if (live != null) child.destroyForcibly()
                  }''')
old='val complete = finished && !reader.isAlive && !incomplete.get()'
assert boot.count(old)==1
boot=boot.replace(old,old+'\n              if (readerFailure.get().isNotEmpty()) phases.add("HD reader failure detail: " + readerFailure.get())')
s=s[:a]+boot+s[b:]
# Label the new minimum-duration behavior in the explicit diagnostic consent.
edit('HD 1280x720: 20 verified frames and five bounded touch holds. Offline only. Stay in app. / اختبار HD: عشرون إطارا وخمس حركات دون شبكة.','HD 1280x720: 20 verified frames and five bounded touch holds. Short taps are held for at least 700 ms after guest key-down confirmation. Offline only. Stay in app. / اختبار HD: عشرون إطارا وخمس حركات دون شبكة. النقرة القصيرة تستمر 700 مللي ثانية على الأقل بعد تأكيد الضيف للضغط.')
# Add failure labels to the independently reviewed HD record validation only.
q202=root/"GameControl202Evidence.kt"
v=q202.read_text()
for old,new in [
    ('require(choices.size==5 && groups.map { it.direction }==choices)','require(choices.size==5 && groups.map { it.direction }==choices) { "Recorded directions mismatch: expected " + choices + "; observed " + groups.map { it.direction } }'),
    ('require(groups.all { it.last-it.first+1 in 3..90 })','require(groups.all { it.last-it.first+1 in 3..90 }) { "Recorded movement tics outside 3..90: " + groups.map { it.last-it.first+1 } }'),
    ('require(groups.first().first>=3 && groups.zipWithNext().all { (a,b) -> b.first-a.last>=4 } && n-1-groups.last().last>=3)','require(groups.first().first>=3 && groups.zipWithNext().all { (a,b) -> b.first-a.last>=4 } && n-1-groups.last().last>=3) { "Recorded idle separation failed: total=" + n + "; groups=" + groups }'),
    ('require(hashes.zipWithNext().all { (a,b) -> a!=b })','require(hashes.zipWithNext().all { (a,b) -> a!=b }) { "Consecutive control snapshots are identical" }'),
]:
    assert v.count(old)==1,old
    v=v.replace(old,new)
q202.write_text(v)
assert 'now - guestDownAt >= 700L' in serial
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
# Reuse the existing ordered Flutter channel for either mode, never both simultaneously.
for var,quote in [('operation',"'"),('_x11Operation',"'"),('_x11Operation','"')]:
    a=f"{var} == {quote}testWineGame199{quote}"
    count=d.count(a)
    assert count>0,(var,quote)
    d=d.replace(a,f"({a} || {var} == {quote}testWineGame202{quote})")
anchor="onTap: _busy ? null : () => _x11('testWineGame199'),\n          )),"
assert d.count(anchor)==1
d=d.replace(anchor,anchor+"""
          Card(child: ListTile(
            title: Text(t('استيراد ملف HD 202', 'Import reviewed HD 202 bootstrap')),
            subtitle: const Text('gui202-hd720-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame202'),
          )),
          Card(child: ListTile(
            title: Text(t('اختبار HD 720p والتحكم 202', 'Test HD 720p and bounded control 202')),
            subtitle: Text(t('1280 × 720 — خمس حركات؛ النقرة القصيرة لها حد أدنى 700 مللي ثانية.', '1280 × 720 — five holds; short taps have a 700 ms minimum.')),
            onTap: _busy ? null : () => _x11('testWineGame202'),
          )),""")
ui.write_text(d)
assert 'GameFrame202Session' in s and 'GameFrame199Session' in s
assert 'game202Source().also { verifyGame202Source(it) }' in s
assert 'testWineGame202' in d and 'testWineGame199' in d
print("PLAYFORGE_204_ANDROID_HD_MIN_HOLD_DIAGNOSTIC_OK")
