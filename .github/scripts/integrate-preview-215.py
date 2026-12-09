from pathlib import Path
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
p=root/"MainActivity.kt"
s=p.read_text()
def edit(a,b,n=1):
    global s
    assert s.count(a)==n,(a[:140],s.count(a))
    s=s.replace(a,b)
# Preserve 213 as an independent diagnostic. The new mode selects only the pinned 214 guest.
edit('private val game210Request = 7232','private val game210Request = 7232\n    private val game215Request = 7233')
edit('&& requestCode != game210Request) return','&& requestCode != game210Request && requestCode != game215Request) return')
edit('game210Request -> importGame210(uri)','game210Request -> importGame210(uri)\n                    game215Request -> importGame215(uri)')
edit('"testWineGame210", "ackGame199"','"testWineGame210", "importGame215", "testWineGame215", "ackGame199"')
edit('if (call.method == "importGame210" ||','if (call.method == "importGame215" || call.method == "importGame210" ||')
edit('"importGame210" -> game210Request','"importGame210" -> game210Request\n                            "importGame215" -> game215Request')
edit('|| call.method == "testWineGame210") {','|| call.method == "testWineGame210" || call.method == "testWineGame215") {')
edit('val gameBinary210 = call.method == "testWineGame210"','val gameInteractive215 = call.method == "testWineGame215"\n                    val gameBinary210 = call.method == "testWineGame210" || gameInteractive215')
edit('gameHd202, gameBinary210) else null','gameHd202, gameBinary210, gameInteractive215) else null')
edit('.setMessage(if (gameBinary210)', '.setMessage(if (gameInteractive215) "Offline interactive HD test: 20 demo frames, then 8 live frames during five bounded direction presses. Tap and release each direction when enabled. Stay in the app. / اختبار تفاعلي محدود: 28 إطارا وخمس حركات. اضغط ثم حرر عند تفعيل الأزرار." else if (gameBinary210)')
a=s.index('    private val game210Bytes =')
b=s.index('    private fun encodeGame189Png(',a)
clone=s[a:b].replace('game210','game215').replace('Game210','Game215').replace('GAME_210','GAME_215').replace('Game 210','Game 215').replace('gui212-control-grace-bootstrap','gui214-interactive-stream-bootstrap').replace('23737223L','23737807L').replace('0d614baa95e6d75f6d4515d0c7eed0426cded3fcb46ce2ed3f2c111388b01ce6','0c6d7002454039542004b6e34187893f67424390e3ff715cfb5960114cd4cfb8')
assert 'game215Source()' in clone and '23737807L' in clone
s=s[:b]+clone+s[b:]
edit('val gameBinary210 = live?.gameBinary210 == true','val gameBinary210 = live?.gameBinary210 == true\n              val gameInteractive215 = live?.gameInteractive215 == true')
edit('val gameSource = if (gameBinary210) game210Source()','val gameSource = if (gameInteractive215) game215Source().also { verifyGame215Source(it) } else if (gameBinary210) game210Source()')
edit('val gameBytes = if (gameBinary210) game210Bytes','val gameBytes = if (gameInteractive215) game215Bytes else if (gameBinary210) game210Bytes')
edit('val gameSha = if (gameBinary210) game210Sha','val gameSha = if (gameInteractive215) game215Sha else if (gameBinary210) game210Sha')
edit('val gameBinary210: Boolean = false) {','val gameBinary210: Boolean = false, val gameInteractive215: Boolean = false) {')
edit('require(!gameBinary210 || gameHd202);','require(!gameInteractive215 || gameBinary210); require(!gameBinary210 || gameHd202);')
edit('BinaryHd210Bridge { encodeGame189Png(it) }','BinaryHd210Bridge(gameInteractive215) { encodeGame189Png(it) }')
edit('phases.add("Binary HD acknowledged frames: " + (live?.game199Accepted() ?: 0) + "/20")','phases.add("Binary HD acknowledged frames: " + (live?.game199Accepted() ?: 0) + (if (gameInteractive215) "/28" else "/20"))')
edit('phases.add("Game 199 acknowledged frames: " + checkNotNull(live).game199Accepted() + "/20")','phases.add("Game 199 acknowledged frames: " + checkNotNull(live).game199Accepted() + (if (gameInteractive215) "/28" else "/20"))')
edit('if (gameBinary210) phases.add("PLAYFORGE_ANDROID_GAME_210_BINARY_NATIVE_OK")','if (gameBinary210 && !gameInteractive215) phases.add("PLAYFORGE_ANDROID_GAME_210_BINARY_NATIVE_OK")\n                              if (gameInteractive215) phases.add("PLAYFORGE_ANDROID_GAME_215_INTERACTIVE_NATIVE_OK")')
# Update actual native control-panel image, not just the Flutter screen beneath its dialog.
edit('val p = binary210?.poll() ?: return emptyMap()','''val p = binary210?.poll() ?: return emptyMap()
                if (gameInteractive215 && p.index >= 20) {
                    check(android.os.Looper.myLooper() == android.os.Looper.getMainLooper())
                    val image = checkNotNull(panel198Image) { "Interactive native panel not ready" }
                    val bitmap = checkNotNull(android.graphics.BitmapFactory.decodeByteArray(p.bytes,0,p.bytes.size))
                    check(bitmap.width == 1280 && bitmap.height == 720)
                    image.setImageBitmap(bitmap)
                    interactivePanelFrames215++
                }''')
edit('private val binary210 = if (gameBinary210)','private var interactivePanelFrames215 = 0\n        private val binary210 = if (gameBinary210)')
edit('"movement198Releases" to releases198.toList(),','"movement198Releases" to releases198.toList(),\n            "interactivePanelFrames215" to interactivePanelFrames215,')
# Avoid overwriting a live interactive image with the older per-step snapshot.
a=s.index('        private fun showPanel198(')
b=s.index('        fun maybeShowMovement198(',a)
panel=s[a:b]
old='panel198Image?.setImageBitmap(bitmap)'
assert panel.count(old)==1
panel=panel.replace(old,'if (!gameInteractive215 || interactivePanelFrames215 == 0) panel198Image?.setImageBitmap(bitmap) else bitmap.recycle()')
s=s[:a]+panel+s[b:]
# Minimum holds after real key-down, based on successful 214 calibration.
edit('now - guestDownAt >= 700L','now - guestDownAt >= (if (gameInteractive215) 900L else 700L)')
# Preserve short-tap safety and native motion timeout; no new automatic presses.
p.write_text(s)
q=root/"BinaryHd209.kt"
c=q.read_text()
def patch(t,a,b,n=1):
    assert t.count(a)==n,(a[:100],t.count(a))
    return t.replace(a,b)
c=patch(c,'internal class BinaryHd209 {','internal class BinaryHd209(private val interactive: Boolean = false) {\n    private val count = if (interactive) 28 else COUNT\n    private val interactiveHashes = HashSet<String>()')
c=patch(c,'next<COUNT','next<count')
c=patch(c,'require(hashes.add(key)) { "Duplicate frame" }','if (index < COUNT) require(hashes.add(key)) { "Duplicate demo frame" }\n            else interactiveHashes.add(key)')
c=patch(c,'next==COUNT && pending==null && hashes.size==COUNT','next==count && pending==null && hashes.size==COUNT && (!interactive || interactiveHashes.size>=2)')
q.write_text(c)
q=root/"BinaryHd210Bridge.kt"
c=q.read_text()
c=patch(c,'internal class BinaryHd210Bridge(private val encode:', 'internal class BinaryHd210Bridge(private val interactive: Boolean = false, private val encode:')
c=patch(c,'data class Packet(val index:', 'private val count = if (interactive) 28 else BinaryHd209.COUNT\n    data class Packet(val index:')
c=patch(c,'val decoder = BinaryHd209()','val decoder = BinaryHd209(interactive)')
c=patch(c,'for (i in 0 until BinaryHd209.COUNT) {\n                deadline','for (i in 0 until count) {\n                deadline')
c=patch(c,'if (i == 0) 650000L else 45000L','if (i == 0 || (interactive && i == 20)) 650000L else 45000L')
c=patch(c,'accepted == BinaryHd209.COUNT && pending == null','accepted == count && pending == null')
c=patch(c,'accepted != BinaryHd209.COUNT','accepted != count')
c=patch(c,'return actual == expected && lines.none {','''if (interactive) {
            val completeMarker = "PF214_INTERACTIVE_STREAM_COMPLETE"
            if (lines.count { it == completeMarker } != 1 ||
                lines.indexOf("PF198_READY 1") < 0 ||
                lines.indexOf("PF198_READY 1") >= lines.indexOf(completeMarker) ||
                lines.indexOf(completeMarker) >= lines.indexOf("PF191_RECORD_QUIT_KEY_SENT")) return false
        }
        return actual == expected && lines.none {''')
c=patch(c,'it.startsWith("PF190_") ||','it.startsWith("PF214_STREAM_FAILED") || it.startsWith("PF190_") ||')
q.write_text(c)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
for var,quote in [('operation',"'"),('_x11Operation',"'"),('_x11Operation','"')]:
    a=f"{var} == {quote}testWineGame210{quote}"
    assert d.count(a)>0,(var,quote)
    # Keep the existing 210-specific final marker branch separate below.
    d=d.replace(a,f"({a} || {var} == {quote}testWineGame215{quote})")
old="game199Index < 20"
assert d.count(old)==1
d=d.replace(old,"game199Index < (operation == 'testWineGame215' ? 28 : 20)")
old="_game199Index == 19"
assert d.count(old)==1
d=d.replace(old,"_game199Index == (operation == 'testWineGame215' ? 27 : 19)")
old="final gameMarker = "
assert d.count(old)==1
d=d.replace(old,old+"operation == 'testWineGame215' ? ((gameOk && prior.split('\\n').contains('PLAYFORGE_ANDROID_GAME_215_INTERACTIVE_NATIVE_OK') && result['interactivePanelFrames215'] == 8) ? 'PLAYFORGE_ANDROID_GAME_215_INTERACTIVE_LIVE_OK' : 'PLAYFORGE_ANDROID_GAME_215_INTERACTIVE_LIVE_INCOMPLETE') : ")
# 28-frame mode uses same ordered consumer channel, but separate success marker and panel proof.
old="GAME ${_game199Index + 1} / 20"
assert d.count(old)==1
d=d.replace(old,"GAME ${_game199Index + 1} / ${_x11Operation == 'testWineGame215' ? 28 : 20}")
old="? 20 : 5}"
assert d.count(old)==1
d=d.replace(old,"? (operation == 'testWineGame215' ? 28 : 20) : 5}")
anchor="onTap: _busy ? null : () => _x11('testWineGame210'),\n          )),"
assert d.count(anchor)==1
d=d.replace(anchor,anchor+"""
          Card(child: ListTile(
            title: Text(t('استيراد ملف اللعب التفاعلي 214', 'Import reviewed interactive HD 214 bootstrap')),
            subtitle: const Text('gui214-interactive-stream-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame215'),
          )),
          Card(child: ListTile(
            title: Text(t('اختبار اللعب التفاعلي HD 215', 'Test interactive HD 215')),
            subtitle: Text(t('28 إطارا وخمس حركات — عرض أثناء التحكم.', '28 frames and five movements — display during control.')),
            onTap: _busy ? null : () => _x11('testWineGame215'),
          )),""")
ui.write_text(d)
assert 'verifyGame210Source(it)' in s and 'verifyGame215Source(it)' in s
print("PLAYFORGE_215_ANDROID_INTERACTIVE_SCOPE_OK")
