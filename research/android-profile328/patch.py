from pathlib import Path
import hashlib,sys
e,old=map(Path,sys.argv[1:])
base=Path("android/app/src/main")
prior=(base/"assets/library325/trusted.bin").read_bytes()
assert len(prior)==23076999 and hashlib.sha256(prior).hexdigest()=="02ed91a4156cb2c9c2375e7e68ff4b625763caa6f21f763d899c17f737665257"
suffix=(old/"trusted.cpio.gz").read_bytes()
assert suffix and prior.endswith(suffix)
prefix=prior[:-len(suffix)]
assert hashlib.sha256(prefix).hexdigest()=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
reviewed=(e/"trusted.cpio.gz").read_bytes()
assert hashlib.sha256(reviewed).hexdigest()=="b36dfa2ed8bb7f9a4e1a9402b9a597d693d63ec3735989a5f5a74fbdab241824"
payload=prefix+reviewed
pin=hashlib.sha256(payload).hexdigest()
assets=base/"assets/library328"
assets.mkdir(exist_ok=False)
(assets/"trusted.bin").write_bytes(payload)
lic=base/"assets/licenses/pf326b"
lic.mkdir(parents=True,exist_ok=False)
(lic/"libxtst6-copyright.txt").write_bytes((e/"pf326b-xtst-copyright.txt").read_bytes())
f=base/"kotlin/com/playforge/playforge/FixedSession315.kt"
s=f.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
prior_pin=f'private val trustedPin = if (imported == null) session.trusted else FixedProfile309.Pin({len(prior)}L, "{hashlib.sha256(prior).hexdigest()}")'
new_pin=f'private val trustedPin = if (imported == null) session.trusted else FixedProfile309.Pin({len(payload)}L, "{pin}")'
edit(prior_pin,new_pin)
edit('else "library325/trusted.bin"','else "library328/trusted.bin"')
edit('var child: Process? = null','var child: Process? = null\n        var live: LibraryLive328? = null')
edit('            process.outputStream.close()','''            val bridge = if (imported == null) null else LibraryLive328.attach()
            live = bridge
            if (bridge == null) process.outputStream.close()''')
edit('''                            check(n > 0 && output.size() + n <= (if (imported == null) MAX_OUTPUT else 4 * MAX_OUTPUT)) { "Guest output budget exceeded" }
                            output.write(buf, 0, n)''','''                            check(n > 0)
                            if (bridge == null) {
                                check(output.size() + n <= MAX_OUTPUT) { "Guest output budget exceeded" }
                                output.write(buf, 0, n)
                            } else bridge.filter(buf,n) { bytes,count ->
                                check(output.size() + count <= 4 * MAX_OUTPUT) { "Guest output budget exceeded" }
                                output.write(bytes,0,count)
                            }''')
edit('''                        }
                    }
                } catch (_: Exception) {
                    failedRead.set(true)''','''                        }
                        bridge?.finish { bytes,count ->
                            check(output.size() + count <= 4 * MAX_OUTPUT)
                            output.write(bytes,0,count)
                        }
                    }
                } catch (_: Exception) {
                    failedRead.set(true)''')
edit('''                checkDeadline(bootDeadline)
                check(!failedRead.get())''','''                checkDeadline(bootDeadline)
                check(!failedRead.get())
                check(bridge?.stopRequested != true) { "Session stopped by user" }
                bridge?.command(SystemClock.elapsedRealtime())?.let { command ->
                    process.outputStream.write(command.toByteArray(Charsets.US_ASCII))
                    process.outputStream.flush()
                }''')
edit('''            reader?.join(1000)
            if (child?.isAlive != true) workspace?.deleteRecursively()''','''            reader?.join(1000)
            LibraryLive328.detach(live)
            live?.let { phases.add(it.summary()) }
            if (child?.isAlive != true) workspace?.deleteRecursively()''')
assert 'private val cpu = 8' in s and 'private val ram = 3072' in s
assert 'LibraryCpu321.model(imported != null)' in s and 'if (imported) "Nehalem,-vmx" else "max"' in s
f.write_text(s)
f=base/"kotlin/com/playforge/playforge/GameLibrary301.kt"
s=f.read_text()
edit('''        if (busy || reply != null) {''','''        // Only narrow typed control methods may bypass the library's busy guard.
        if (call.method in setOf("libraryLive328Poll","libraryLive328Tap","libraryLive328Stop")) {
            try {
                val session = LibraryLive328.active()
                val now = android.os.SystemClock.elapsedRealtime()
                when (call.method) {
                    "libraryLive328Poll" -> {
                        val map = session?.poll(now,call.argument<Int>("after") ?: 0)?.toMutableMap()
                        val frame = map?.remove("frame") as? LibraryLive328.Frame
                        if (frame != null && map != null) {
                            val bitmap = android.graphics.Bitmap.createBitmap(frame.argb(),256,144,android.graphics.Bitmap.Config.ARGB_8888)
                            try {
                                val png = java.io.ByteArrayOutputStream()
                                check(bitmap.compress(android.graphics.Bitmap.CompressFormat.PNG,100,png))
                                val bytes = png.toByteArray()
                                check(bytes.size in 1..200000)
                                map["png"] = bytes
                            } finally { bitmap.recycle() }
                        }
                        result.success(map)
                    }
                    "libraryLive328Tap" -> {
                        val token = call.argument<Number>("token")?.toLong() ?: -1L
                        result.success(session?.tap(token,call.argument<Int>("sequence") ?: -1,
                            call.argument<Int>("x") ?: -1,call.argument<Int>("y") ?: -1,now) == true)
                    }
                    "libraryLive328Stop" -> result.success(session?.stop(call.argument<Number>("token")?.toLong() ?: -1L) == true)
                }
            } catch (e: Exception) {
                result.error("LIVE_PREVIEW_ERROR",e.message ?: e.javaClass.simpleName,null)
            }
            return
        }
        if (busy || reply != null) {''')
edit('No live display, input, network or persistent saves. Godot diagnostics may run for 40 minutes after launch (VM boot limit 60 minutes), plus preparation and verification. Optional small root snapshots appear after completion. Leaving the app stops the session.',
     'Offline disposable Wine VM. Selected Godot sessions can request bounded root previews and single XTEST clicks; not video, validated game controls, sound or persistent saves. VM boot limit 60 minutes. Leaving the app stops the session.')
f.write_text(s)
f=Path("lib/features/library/presentation/game_library_screen.dart")
s=f.read_text()
s="import 'library_live_328.dart';\n"+s
# The previous script formats the original source before this patch; match method invocation across whitespace.
import re
pattern=r"    final report = await _channel\.invokeMapMethod<String, dynamic>\(\s*'launchPreparedGame317',\s*\{'id': game\['id'\]\},?\s*\);"
s,n=re.subn(pattern,"""    final completion = _channel.invokeMapMethod<String, dynamic>(
        'launchPreparedGame317', {'id': game['id']});
    await showDialog<void>(
        context: context, barrierDismissible: false,
        builder: (_) => LibraryLive328Dialog(channel: _channel, completion: completion, translate: t));
    final report = await completion;""",s)
assert n==1,n
s=s.replace('Experimental headless session. Exit code','Experimental Wine session. Exit code')
s=s.replace('تشغيل تجريبي دون عرض أو تحكم. رمز الخروج','جلسة Wine تجريبية. رمز الخروج')
f.write_text(s)
# Keep the existing exit-code and no-gameplay contract, using the new accurate label.
f=Path("test/game_library301_test.dart")
s=f.read_text()
edit("expect(find.textContaining('Experimental headless session. Exit code: 23'), findsOneWidget);", """expect(find.textContaining('Experimental Wine session. Exit code: 23'), findsOneWidget);
    expect(find.textContaining('PF317_ANDROID_LIBRARY_PROCESS_COMPLETE exit=23'), findsOneWidget);""")
f.write_text(s)
print("PF328_REVIEWED_SERIAL_LIVE_BOOT_STAGED",len(payload),pin)
