from pathlib import Path
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
p=root/"MainActivity.kt"
s=p.read_text()
def edit(a,b,n=1):
    global s
    assert s.count(a)==n,(a[:160],s.count(a))
    s=s.replace(a,b)
edit('private val game202Request = 7231','private val game202Request = 7231\n    private val game210Request = 7232')
edit('&& requestCode != game202Request) return','&& requestCode != game202Request && requestCode != game210Request) return')
edit('game202Request -> importGame202(uri)','game202Request -> importGame202(uri)\n                    game210Request -> importGame210(uri)')
edit('"testWineGame202", "ackGame199"','"testWineGame202", "importGame210", "testWineGame210", "ackGame199"')
edit('if (call.method == "importGame202" ||','if (call.method == "importGame210" || call.method == "importGame202" ||')
edit('"importGame202" -> game202Request','"importGame202" -> game202Request\n                            "importGame210" -> game210Request')
edit('|| call.method == "testWineGame202") {','|| call.method == "testWineGame202" || call.method == "testWineGame210") {')
edit('val gameHd202 = call.method == "testWineGame202"','val gameBinary210 = call.method == "testWineGame210"\n                    val gameHd202 = call.method == "testWineGame202" || gameBinary210')
edit('gamePanel, gameChoice, gameHold, gameStream199, gameHd202) else null','gamePanel, gameChoice, gameHold, gameStream199, gameHd202, gameBinary210) else null')
edit('.setMessage(if (gameHd202)', '.setMessage(if (gameBinary210) "Offline binary HD 1280x720: 20 frames then five bounded holds. Short taps have a 700 ms minimum after guest key-down. Stay in app. / اختبار النقل الثنائي HD: عشرون إطارا وخمس حركات دون شبكة. ابق داخل التطبيق." else if (gameHd202)')
a=s.index('    private val game202Bytes =')
b=s.index('    private fun encodeGame189Png(',a)
clone=s[a:b].replace('game202','game210').replace('Game202','Game210').replace('gui202-hd720-bootstrap','gui212-control-grace-bootstrap').replace('GAME_202','GAME_210').replace('Game 202','Game 210').replace('23734737L','23737223L').replace('b05dcb86d7e6c7fc9a3fe61b9173547046ffd821ec38509fad86dbe5e297021b','0d614baa95e6d75f6d4515d0c7eed0426cded3fcb46ce2ed3f2c111388b01ce6')
assert 'game210Source()' in clone and '23737223L' in clone and 'gui212-control-grace-bootstrap' in clone
s=s[:b]+clone+s[b:]
edit('val gameHd202 = live?.gameHd202 == true','val gameHd202 = live?.gameHd202 == true\n              val gameBinary210 = live?.gameBinary210 == true')
edit('val gameSource = if (gameHd202) game202Source()', 'val gameSource = if (gameBinary210) game210Source().also { verifyGame210Source(it) } else if (gameHd202) game202Source()')
edit('val gameBytes = if (gameHd202) game202Bytes','val gameBytes = if (gameBinary210) game210Bytes else if (gameHd202) game202Bytes')
edit('val gameSha = if (gameHd202) game202Sha','val gameSha = if (gameBinary210) game210Sha else if (gameHd202) game202Sha')
# Preserve all process and storage gates from the reviewed 204 recipe.
# Only binary mode uses a short canonical private workspace. Resolve Android's
# /data/data versus /data/user/0 alias before starting QEMU or either socket worker.
a=s.index('    private fun testWineRaw170(')
b=s.index('    override fun onActivityResult',a)
boot=s[a:b]
old='val dir = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "qemu-wine11-170-").toFile()'
assert boot.count(old)==1,('private workspace',boot.count(old))
boot=boot.replace(old,'''val dir = if (live?.gameBinary210 == true) {
                          val base = cacheDir.canonicalFile
                          check(base.isDirectory) { "Binary cache root unavailable" }
                          java.nio.file.Files.createTempDirectory(base.toPath(), "pf210-").toFile().canonicalFile.also {
                              check(it.parentFile == base && it.absolutePath == it.canonicalPath) { "Binary workspace is not private/canonical" }
                          }
                      } else java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "qemu-wine11-170-").toFile()''')
s=s[:a]+boot+s[b:]
edit('val pointerSocket = File(dir, "input185.sock")','val binarySocket = File(dir, "binary210.sock")\n              if (gameBinary210) {\n                  check(pointer) { "Binary transport requires fixed pointer channel" }\n                  check(!binarySocket.exists()) { "Private binary socket already exists" }\n                  check(binarySocket.absolutePath == binarySocket.canonicalPath) { "Private binary socket path not canonical before launch" }\n                  check(binarySocket.absolutePath.toByteArray(Charsets.UTF_8).size <= 103) { "Private binary socket path exceeds 103 UTF-8 bytes" }\n                  phases.add("Binary HD canonical workspace verified before launch")\n                  phases.add("PLAYFORGE_ANDROID_BINARY_210_SELECTED")\n              }\n              val pointerSocket = File(dir, "input185.sock")')
edit('*(if (pointer) arrayOf("-serial", "unix:input185.sock,server=on,wait=off") else emptyArray<String>()),','*(if (pointer) arrayOf("-serial", "unix:input185.sock,server=on,wait=off") else emptyArray<String>()),\n                  *(if (gameBinary210) arrayOf("-serial", "unix:binary210.sock,server=on,wait=off") else emptyArray<String>()),')
edit('val inputWorker = if (pointer) Thread {','val binaryWorker = if (gameBinary210) Thread {\n                  val session = checkNotNull(live)\n                  session.runBinary210(child, binarySocket) { foreground() && !session.cancelled }\n              }.apply { isDaemon = true; start() } else null\n              val inputWorker = if (pointer) Thread {')
edit('inputWorker?.join(3000)','inputWorker?.join(3000)\n              binaryWorker?.join(3000)\n              if (gameBinary210) {\n                  phases.add("Binary HD acknowledged frames: " + (live?.game199Accepted() ?: 0) + "/20")\n                  phases.add("Binary HD failure detail: " + (live?.binary210Failure() ?: "missing session"))\n              }')
a=s.index('    private fun testWineRaw170(')
b=s.index('    override fun onActivityResult',a)
boot=s[a:b]
old='val complete = finished && !reader.isAlive && !incomplete.get()'
assert boot.count(old)==1,('Wine RAW completion gate',boot.count(old))
assert 'val binaryWorker = if (gameBinary210)' in boot
assert 'binaryWorker?.join(3000)' in boot
updated=boot.replace(old,old+' && binaryWorker?.isAlive != true')
assert updated.count('binaryWorker?.isAlive != true')==1
s=s[:a]+updated+s[b:]
# Match the actual cleanup block, retaining its indentation instead of assuming it.
a=s.index('    private fun testWineRaw170(')
b=s.index('    override fun onActivityResult',a)
boot=s[a:b]
import re
pattern=r'(?m)^([ \t]*)val socket = File\(dir, "input185\.sock"\)\n([ \t]*)if \(socket\.canonicalPath == socket\.absolutePath\) socket\.delete\(\)'
def cleanup(m):
    return m.group(0)+'\n'+m.group(1)+'val binary = File(dir, "binary210.sock")\n'+m.group(2)+'if (binary.canonicalPath == binary.absolutePath) binary.delete()'
boot,n=re.subn(pattern,cleanup,boot)
assert n==1,('Wine RAW socket cleanup matches',n)
s=s[:a]+boot+s[b:]
edit('val gameHd202: Boolean = false) {','val gameHd202: Boolean = false, val gameBinary210: Boolean = false) {')
edit('require(!gameHd202 || gameStream199);','require(!gameBinary210 || gameHd202); require(!gameHd202 || gameStream199);')
edit('private val frame202 = if (gameHd202) GameFrame202Session { encodeGame189Png(it) } else null','private val frame202 = if (gameHd202 && !gameBinary210) GameFrame202Session { encodeGame189Png(it) } else null\n        private val binary210 = if (gameBinary210) BinaryHd210Bridge { encodeGame189Png(it) } else null\n        fun runBinary210(child: Process, path: File, active: () -> Boolean) = checkNotNull(binary210).run(child, path, active)\n        fun binary210Failure(): String = binary210?.failureDetail() ?: ""')
edit('fun game199Accepted(): Int = frame202?.acceptedCount() ?: frame199?.acceptedCount() ?: 0','fun game199Accepted(): Int = binary210?.acceptedCount() ?: frame202?.acceptedCount() ?: frame199?.acceptedCount() ?: 0')
edit('!cancelled && (if (gameHd202) frame202?.acknowledge(index, true, true) == true else frame199?.acknowledge(index, true, true) == true)','!cancelled && (if (gameBinary210) binary210?.acknowledge(index) == true else if (gameHd202) frame202?.acknowledge(index, true, true) == true else frame199?.acknowledge(index, true, true) == true)')
edit('!cancelled && (if (gameHd202) frame202?.finish(exit, complete, report.lineSequence()) == true else frame199?.finish(exit, complete, report.lineSequence()) == true)','!cancelled && (if (gameBinary210) binary210?.finish(exit, complete, report) == true else if (gameHd202) frame202?.finish(exit, complete, report.lineSequence()) == true else frame199?.finish(exit, complete, report.lineSequence()) == true)')
edit('if (gameHd202) {\n                val p = frame202?.poll(true, true) ?: return emptyMap()','if (gameBinary210) {\n                val p = binary210?.poll() ?: return emptyMap()\n                return mapOf("game199Frame" to p.bytes, "game199Index" to p.index, "guestRunning" to true)\n            }\n            if (gameHd202) {\n                val p = frame202?.poll(true, true) ?: return emptyMap()')
edit('if (gameHd202) phases.add("PLAYFORGE_ANDROID_GAME_202_NATIVE_OK")','if (gameHd202 && !gameBinary210) phases.add("PLAYFORGE_ANDROID_GAME_202_NATIVE_OK")\n                              if (gameBinary210) phases.add("PLAYFORGE_ANDROID_GAME_210_BINARY_NATIVE_OK")')
assert 'frame202?.accept(text)' in s and 'if (gameHd202 && !gameBinary210) GameFrame202Session' in s
assert 'game210Source().also { verifyGame210Source(it) }' in s and 'game202Source().also { verifyGame202Source(it) }' in s
assert s.count('unix:binary210.sock,server=on,wait=off')==1
# Only the new binary diagnostic receives an expanded first touch budget.
a=s.index('        private fun runMovement198(')
b=s.index('\n        }',a)+len('\n        }')
block=s[a:b]
old='val tapDeadline = android.os.SystemClock.elapsedRealtime() + 17000L'
assert block.count(old)==1,('first touch deadline',block.count(old))
block=block.replace(old,'val tapDeadline = android.os.SystemClock.elapsedRealtime() + (if (gameBinary210 && step == 0) 30000L else 17000L)')
s=s[:a]+block+s[b:]
# Keep the previous raw-reader guard but add the latest bounded protocol phase
# to the exception detail. Never include raw image or record payloads.
old='readerFailure.set(e.javaClass.simpleName + ": " + (e.message ?: "reader or evidence validation failed").take(300))'
assert s.count(old)==1
s=s.replace(old,'readerFailure.set(e.javaClass.simpleName + ": " + (e.message ?: "reader or evidence validation failed").take(300) + " | stack=" + e.stackTrace.take(4).joinToString(" <- ") { it.className.substringAfterLast(\'.\') + "." + it.methodName + ":" + it.lineNumber })')
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
for var,quote in [('operation',"'"),('_x11Operation',"'"),('_x11Operation','"')]:
    a=f"{var} == {quote}testWineGame202{quote}"
    assert d.count(a)>0,(var,quote)
    d=d.replace(a,f"({a} || {var} == {quote}testWineGame210{quote})")
anchor="onTap: _busy ? null : () => _x11('testWineGame202'),\n          )),"
assert d.count(anchor)==1
d=d.replace(anchor,anchor+"""
          Card(child: ListTile(
            title: Text(t('استيراد ملف التحكم الثنائي HD 212', 'Import reviewed binary HD 212 bootstrap')),
            subtitle: const Text('gui212-control-grace-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame210'),
          )),
          Card(child: ListTile(
            title: Text(t('اختبار النقل الثنائي HD 212', 'Test binary HD 212 and bounded control')),
            subtitle: Text(t('1280 × 720 — عشرون إطارا وخمس حركات دون شبكة.', '1280 × 720 — 20 frames and five holds offline.')),
            onTap: _busy ? null : () => _x11('testWineGame210'),
          )),""")
anchor="final gameMarker = "
assert d.count(anchor)==1
d=d.replace(anchor,anchor+"operation == 'testWineGame210' ? (gameOk ? 'PLAYFORGE_ANDROID_GAME_210_BINARY_LIVE_OK' : 'PLAYFORGE_ANDROID_GAME_210_BINARY_LIVE_INCOMPLETE') : ")
# The existing 199 success gate is retained for legacy modes; the binary
# mode must additionally prove its own native completion.
a="final gameOk = "
assert d.count(a)==1
# Insert a separate requirement at the binary marker, without changing legacy success logic.
old="operation == 'testWineGame210' ? (gameOk ? 'PLAYFORGE_ANDROID_GAME_210_BINARY_LIVE_OK'"
new="operation == 'testWineGame210' ? ((gameOk && prior.split('\\n').contains('PLAYFORGE_ANDROID_GAME_210_BINARY_NATIVE_OK')) ? 'PLAYFORGE_ANDROID_GAME_210_BINARY_LIVE_OK'"
assert d.count(old)==1
d=d.replace(old,new)
ui.write_text(d)
assert 'testWineGame202' in d and 'testWineGame210' in d
print("PLAYFORGE_213_ANDROID_BINARY_CONTROL_GRACE_SCOPE_OK")
