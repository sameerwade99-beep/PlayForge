from pathlib import Path
native=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=native.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,(a[:160],s.count(a))
    s=s.replace(a,b)
# Use a real Android dialog, independent of Flutter gesture recognition.
# Only the existing one-shot gate can authorize the fixed token.
edit('private val forwardGate191 = GameForward191Gate()','''private val forwardGate191 = GameForward191Gate()
        private var forward193Dialog: android.app.AlertDialog? = null
        var forward193Shown = false
            private set
        var forward193NativeTaps = 0
            private set
        var forward193NativeAccepted = false
            private set
        var forward193DialogError = ""
            private set

        // Main thread only. Both serial readiness and image handoff were
        // verified by the poll before this native window is presented.
        fun maybeShowForward193() {
            if (!gameControl || forward193Shown || forward193DialogError.isNotEmpty()) return
            val ready = synchronized(linuxBootLock) {
                wine11Live180Session === this && linuxBootForeground &&
                    linuxBootProcess?.isAlive == true && !cancelled &&
                    forwardGate191.canRequest(true,true)
            }
            if (!ready) return
            try {
                val dialog = android.app.AlertDialog.Builder(this@MainActivity)
                    .setTitle("اللعبة جاهزة للحركة / Game ready")
                    .setMessage("اضغط تقدم الآن لتنفيذ حركة أمامية واحدة داخل اللعبة. / Tap Forward now to request one actual game movement.")
                    .setPositiveButton("تقدم ↑ / Forward") { _, _ ->
                        forward193NativeTaps++
                        forward193NativeAccepted = synchronized(linuxBootLock) {
                            wine11Live180Session === this && linuxBootForeground &&
                                linuxBootProcess?.isAlive == true && requestGameForward191()
                        }
                    }
                    .setNegativeButton("إلغاء الاختبار / Cancel") { _, _ ->
                        synchronized(linuxBootLock) {
                            if (wine11Live180Session === this) {
                                cancelled = true
                                forwardGate191.cancel()
                                linuxBootProcess?.destroyForcibly()
                            }
                        }
                    }
                    .setCancelable(false)
                    .create()
                dialog.setCanceledOnTouchOutside(false)
                forward193Dialog = dialog
                dialog.show()
                forward193Shown = true
            } catch (e: Exception) {
                forward193DialogError = e.javaClass.simpleName
                dismissForward193()
            }
        }
        fun dismissForward193() {
            forward193Dialog?.dismiss()
            forward193Dialog = null
        }''')
# Show only from the foreground poll handler, not the reader thread.
edit('result.success(response)\n                    return@setMethodCallHandler\n                }\n                if (call.method == "cancelWineGui180Live") {','''if (response["controlForwardReady"] == true) session?.maybeShowForward193()
                    result.success(response)
                    return@setMethodCallHandler
                }
                if (call.method == "cancelWineGui180Live") {''')
# Dismiss before clearing the active session; attach exact native UI facts.
edit('wine11Live180Session = null\n                                        wineCandidateBusy.set(false)','''session?.dismissForward193()
                                        wine11Live180Session = null
                                        wineCandidateBusy.set(false)''')
# Add native UI telemetry even on failure, outside the success-only image branch.
edit('result.success(response)\n                                    }\n                                }.start()','''if (gameControl && session != null) {
                                            response["forward193DialogShown"] = session.forward193Shown
                                            response["forward193NativeTaps"] = session.forward193NativeTaps
                                            response["forward193NativeAccepted"] = session.forward193NativeAccepted
                                            response["forward193DialogError"] = session.forward193DialogError
                                        }
                                        result.success(response)
                                    }
                                }.start()''')
# The final callback can arrive after a successful native tap; the same gate
# and actual movement recording still decide whether the diagnostic succeeded.
native.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
def u(a,b):
    global d
    assert d.count(a)==1,(a[:160],d.count(a))
    d=d.replace(a,b)
u("final result = await RuntimeBridge.x11(operation);","""final result = await RuntimeBridge.x11(operation);
      if (mounted && operation == 'testWineGame191' && result['forward193NativeAccepted'] == true) {
        _forward191Sent = true;
        _forward191Ready = false;
      }""")
u("Forward request accepted: $_forward191Sent';","""Forward request accepted: $_forward191Sent\\nNative forward dialog shown: ${result['forward193DialogShown'] == true}\\nNative forward button taps: ${result['forward193NativeTaps'] ?? 0}\\nNative forward request accepted: ${result['forward193NativeAccepted'] == true}\\nNative forward dialog error: ${result['forward193DialogError'] ?? ''}';""")
ui.write_text(d)
assert 'forwardGate191.takeToken' in s and 'forwardGate191.confirmed()' in s
assert s.count('forward193NativeAccepted = synchronized(linuxBootLock)')==1
assert 'PLAYFORGE_ANDROID_GAME_191_TOUCH_OK' in d
print("PLAYFORGE_193_NATIVE_FORWARD_DIALOG_SCOPE_OK")
