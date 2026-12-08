from pathlib import Path
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,(a[:160],s.count(a))
    s=s.replace(a,b)
edit('"importGame195", "testWineGame195", "sendGameForward191"','"importGame195", "testWineGame195", "testWineGame196", "sendGameForward191"')
edit('|| call.method == "testWineGame195") {','|| call.method == "testWineGame195" || call.method == "testWineGame196") {')
edit('val gameFour = call.method == "testWineGame195"','val gamePanel = call.method == "testWineGame196"\n                    val gameFour = call.method == "testWineGame195" || gamePanel')
edit('.setMessage(if (gameFour) "Four bounded offline movements', '.setMessage(if (gamePanel) "Four bounded offline movements on a single native control screen. Only the requested direction is enabled at each stage; the scene updates at each stage, not continuous video. / لوحة واحدة بأربع حركات محددة. اضغط الاتجاه المفعّل عند كل مرحلة." else if (gameFour) "Four bounded offline movements')
edit('fragment, pointer, external, game, gameLive, gameControl, gameTwo, gameFour) else null','fragment, pointer, external, game, gameLive, gameControl, gameTwo, gameFour, gamePanel) else null')
edit('val gameFour: Boolean = false) {','val gameFour: Boolean = false, val gamePanel: Boolean = false) {')
edit('require(!gameFour || (gameLive && !gameControl && !gameTwo));','require(!gamePanel || gameFour); require(!gameFour || (gameLive && !gameControl && !gameTwo));')
edit('        fun maybeShowMovement195(step: Int) {','''        // One persistent native screen, same previously reviewed 195 input gate.
        // All four buttons are present; only the currently authorized step is enabled.
        private var panel196Image: android.widget.ImageView? = null
        private var panel196Status: android.widget.TextView? = null
        private var panel196Buttons: List<android.widget.Button> = emptyList()
        private var panel196Count = 0
        private var panel196Updates = 0
        private var panel196Ready = -1
        private fun panel196Disable() {
            panel196Ready = -1
            panel196Buttons.forEach { it.isEnabled = false }
        }
        private fun showPanel196(step: Int) {
            val ctx = this@MainActivity
            val labels = listOf("↑ تقدم / Forward", "↓ تراجع / Backward",
                "← يسار / Left", "→ يمين / Right")
            if (dialog195 == null) {
                check(panel196Count == 0)
                val root = android.widget.LinearLayout(ctx).apply {
                    orientation = android.widget.LinearLayout.VERTICAL
                    setBackgroundColor(android.graphics.Color.rgb(22,24,36))
                    val pad = (12 * resources.displayMetrics.density).toInt()
                    setPadding(pad,pad,pad,pad)
                }
                val status = android.widget.TextView(ctx).apply {
                    setTextColor(android.graphics.Color.WHITE)
                    textSize = 16f
                    gravity = android.view.Gravity.CENTER
                }
                panel196Status = status
                root.addView(status, android.widget.LinearLayout.LayoutParams(-1,-2))
                val image = android.widget.ImageView(ctx).apply {
                    scaleType = android.widget.ImageView.ScaleType.FIT_CENTER
                    contentDescription = "Freedoom diagnostic scene"
                }
                panel196Image = image
                root.addView(image, android.widget.LinearLayout.LayoutParams(-1,0,1f))
                val controls = android.widget.LinearLayout(ctx).apply {
                    orientation = android.widget.LinearLayout.VERTICAL
                }
                panel196Buttons = labels.mapIndexed { index, label ->
                    android.widget.Button(ctx).apply {
                        text = label
                        isEnabled = false
                        isAllCaps = false
                        setOnClickListener {
                            if (panel196Ready == index && isEnabled) {
                                taps195[index]++
                                accepted195[index] = synchronized(linuxBootLock) {
                                    wine11Live180Session === this@Wine11Live180Session &&
                                        linuxBootForeground && !cancelled &&
                                        linuxBootProcess?.isAlive == true &&
                                        movementGate195.request(index,true,true)
                                }
                                panel196Disable()
                                panel196Status?.text = if (accepted195[index])
                                    "تم قبول الحركة — انتظر المرحلة التالية / Accepted — waiting"
                                else "لم يقبل الطلب / Request not accepted"
                            }
                        }
                    }
                }
                for (pair in listOf(listOf(0,1),listOf(2,3))) {
                    val row = android.widget.LinearLayout(ctx).apply {
                        orientation = android.widget.LinearLayout.HORIZONTAL
                    }
                    pair.forEach { index ->
                        row.addView(panel196Buttons[index],android.widget.LinearLayout.LayoutParams(0,-2,1f))
                    }
                    controls.addView(row,android.widget.LinearLayout.LayoutParams(-1,-2))
                }
                root.addView(controls,android.widget.LinearLayout.LayoutParams(-1,-2))
                val cancel = android.widget.Button(ctx).apply {
                    text = "إلغاء الاختبار / Cancel"
                    setOnClickListener {
                        panel196Disable()
                        synchronized(linuxBootLock) {
                            if (wine11Live180Session === this@Wine11Live180Session) {
                                cancelled = true
                                movementGate195.cancel()
                                linuxBootProcess?.destroyForcibly()
                            }
                        }
                    }
                }
                root.addView(cancel,android.widget.LinearLayout.LayoutParams(-1,-2))
                val window = android.app.AlertDialog.Builder(ctx)
                    .setView(root).setCancelable(false).create()
                window.setCanceledOnTouchOutside(false)
                dialog195 = window
                window.show()
                window.window?.setLayout(-1,-1)
                panel196Count++
            }
            check(panel196Count == 1 && panel196Updates == step)
            val bytes = synchronized(this) { checkNotNull(images195[step]) }
            val bitmap = checkNotNull(android.graphics.BitmapFactory.decodeByteArray(bytes,0,bytes.size))
            check(bitmap.width == 640 && bitmap.height == 480)
            panel196Image?.setImageBitmap(bitmap)
            panel196Disable()
            panel196Status?.text = "المرحلة " + (step+1) + "/4 — " + labels[step] +
                " | لقطة تشخيصية / Diagnostic snapshot"
            panel196Ready = step
            panel196Buttons[step].isEnabled = true
            panel196Updates++
            shown195[step] = true
        }

        fun maybeShowMovement195(step: Int) {''')
# Inside the existing checked ready path, choose the panel only for mode 196.
edit('''                dismissMovement195()
                val label = listOf''','''                if (gamePanel) {
                    showPanel196(step)
                    return
                }
                dismissMovement195()
                val label = listOf''')
edit('''        fun dismissMovement195() {
            dialog195?.dismiss()
            dialog195 = null
        }''','''        fun dismissMovement195() {
            panel196Disable()
            dialog195?.dismiss()
            dialog195 = null
            panel196Image?.setImageDrawable(null)
            panel196Image = null
            panel196Status = null
            panel196Buttons = emptyList()
        }''')
edit('''            "movement195Error" to dialogError195
        )''','''            "movement195Error" to dialogError195,
            "movement196PanelCount" to panel196Count,
            "movement196PanelUpdates" to panel196Updates
        )''')
# The source names the session class Wine11Live180Session; assert against actual class.
assert "class Wine11Live180Session(" in s
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
d=ui.read_text()
for var,q in [('operation',"'"),('_x11Operation',"'"),('_x11Operation','"')]:
    a=f"{var} == {q}testWineGame195{q}"
    assert a in d,a
    d=d.replace(a,f"({a} || {var} == {q}testWineGame196{q})")
a="onTap: _busy ? null : () => _x11('testWineGame195'),\n          )),"
assert d.count(a)==1
d=d.replace(a,a+"""
          Card(child: ListTile(
            title: Text(t('اختبار لوحة التحكم 196', 'Test Freedoom control panel 196')),
            subtitle: Text(t('أربع حركات مرتبة داخل شاشة واحدة باستخدام ملف 195 نفسه.', 'Four ordered movements on one screen using the same 195 bootstrap.')),
            onTap: _busy ? null : () => _x11('testWineGame196'),
          )),""")
a="final marker195 = all ? 'PLAYFORGE_ANDROID_GAME_195_TOUCH_OK' : 'PLAYFORGE_ANDROID_GAME_195_TOUCH_INCOMPLETE';"
assert d.count(a)==1
d=d.replace(a,a+"""
                          final panelOk = all &&
                              result['movement196PanelCount'] == 1 &&
                              result['movement196PanelUpdates'] == 4;
                          final panelReport = operation == 'testWineGame196'
                              ? '\\nNative control screens: ${result['movement196PanelCount']}\\nPanel scene updates: ${result['movement196PanelUpdates']}/4\\n${panelOk ? 'PLAYFORGE_ANDROID_GAME_196_PANEL_OK' : 'PLAYFORGE_ANDROID_GAME_196_PANEL_INCOMPLETE'}'
                              : '';""")
# Append after original final marker; preserve original proof.
a=r'\\n$marker195";'
# Python raw literal above contains the two backslashes of the patch script,
# but the generated Dart file contains a single backslash.
a=r'\n$marker195";'
assert d.count(a)==1,(a,d.count(a))
d=d.replace(a,r'\n$marker195$panelReport";')
ui.write_text(d)
print("PLAYFORGE_196_PERSISTENT_NATIVE_PANEL_SCOPE_OK")
