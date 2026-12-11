set -euo pipefail
candidate="$RUNNER_TEMP/surface236"
(cd "$candidate"; sha256sum --strict -c SHA256SUMS; grep -Fxq PLAYFORGE_236_PIXEL_STRIDE_HOST_OK host-test.txt)
python3 - <<'PY'
from pathlib import Path
import os, shutil
r=Path(os.environ["RUNNER_TEMP"])/"surface236"
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
lib=Path("android/app/src/main/jniLibs/arm64-v8a/libplayforge_surface236.so")
assert not lib.exists()
lib.parent.mkdir(parents=True,exist_ok=True)
shutil.copyfile(r/"libplayforge_surface236.so",lib)
shutil.copyfile(r/"GameSurface236.kt",root/"GameSurface236.kt")
def edit(p,a,b):
    s=p.read_text()
    assert s.count(a)==1,(str(p),a,s.count(a))
    p.write_text(s.replace(a,b))
p=root/"MainActivity.kt"
edit(p,'val permitted = setOf("testNativeDisplay144", "testVulkanSurface",','val permitted = setOf("testNativeDisplay144", "testVulkanSurface", "testHardwareBuffer236",')
edit(p,'                if (call.method == "testVulkanSurface") {','''                if (call.method == "testHardwareBuffer236") {
                    if (call.arguments != null || wineCandidateBusy.get() || synchronized(linuxBootLock) { linuxBootProcess?.isAlive == true }) {
                        result.error("SURFACE_BUSY", "Close other diagnostics first; no arguments accepted.", null)
                        return@setMethodCallHandler
                    }
                    android.app.AlertDialog.Builder(this)
                        .setTitle("HardwareBuffer / EGL 236")
                        .setMessage("اختبار 12 إطارا اصطناعيا HD، دون تشغيل لعبة. / 12 fixed HD test frames, no game execution.")
                        .setNegativeButton("Cancel / إلغاء") { _, _ -> result.success(mapOf("status" to "cancelled")) }
                        .setOnCancelListener { result.success(mapOf("status" to "cancelled")) }
                        .setPositiveButton("Start / بدء") { _, _ ->
                            try {
                                startActivity(android.content.Intent(this, Surface236Activity::class.java))
                                result.success(mapOf("status" to "launched", "message" to "Copy the report from the separate surface diagnostic."))
                            } catch (e: Exception) {
                                result.error("SURFACE_LAUNCH", e.javaClass.simpleName, null)
                            }
                        }.show()
                    return@setMethodCallHandler
                }
                if (call.method == "testVulkanSurface") {''')
m=Path("android/app/src/main/AndroidManifest.xml")
edit(m,'        <activity android:name=".VulkanSurfaceProbeActivity"','        <activity android:name=".Surface236Activity" android:exported="false" android:process=":surface236" android:theme="@android:style/Theme.Material.NoActionBar" />\n        <activity android:name=".VulkanSurfaceProbeActivity"')
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
a="onTap: _busy ? null : () => _x11('inspectGameExe235'),\n          )),"
edit(ui,a,a+"""
          Card(child: ListTile(
            title: Text(t('اختبار HardwareBuffer / EGL 236', 'HardwareBuffer / EGL test 236')),
            subtitle: Text(t('12 إطارا اصطناعيا HD؛ اختبار مستقل للعرض', '12 synthetic HD frames; independent display diagnostic')),
            onTap: _busy ? null : () => _x11('testHardwareBuffer236'),
          )),""")
(root/"Surface236Activity.kt").write_text('''package com.playforge.playforge

import android.app.Activity
import android.os.Bundle
import android.graphics.SurfaceTexture
import android.view.Surface
import android.view.TextureView
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Button
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context

/** Dedicated display diagnostic process; never shares a window or EGL display with Flutter. */
class Surface236Activity : Activity() {
    private val lock = Any()
    private var started = false
    private var running = false
    private var detached: SurfaceTexture? = null
    private var report = "Waiting for display surface"
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val panel = LinearLayout(this).apply { orientation=LinearLayout.VERTICAL; setBackgroundColor(android.graphics.Color.BLACK) }
        val status = TextView(this).apply { text=report; setTextColor(android.graphics.Color.WHITE); setPadding(16,12,16,12); setTextIsSelectable(true) }
        val copy = Button(this).apply {
            text="Copy report / نسخ النتيجة"
            isEnabled=false
            setOnClickListener {
                (getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager).setPrimaryClip(ClipData.newPlainText("PlayForge 236",report))
            }
        }
        val exit = Button(this).apply { text="Close / إغلاق"; setOnClickListener { finish() } }
        val texture=TextureView(this)
        panel.addView(texture, LinearLayout.LayoutParams(-1,0,1f))
        panel.addView(status); panel.addView(copy); panel.addView(exit)
        texture.surfaceTextureListener=object:TextureView.SurfaceTextureListener {
            override fun onSurfaceTextureAvailable(t:SurfaceTexture,w:Int,h:Int) {
                synchronized(lock) { if(started) return; started=true; running=true }
                val surface=Surface(t)
                status.text="Running 12 fixed HD frames..."
                Thread {
                    val value=try { GameSurface236().runOnDedicatedSurface(surface) }
                    catch(e:Throwable) { "PLAYFORGE_236_NATIVE_SURFACE_FAILED stage=java error="+e.javaClass.simpleName }
                    finally {
                        surface.release()
                        synchronized(lock) {
                            running=false
                            detached?.release()
                            detached=null
                        }
                    }
                    runOnUiThread {
                        if(!isDestroyed && !isFinishing) {
                            report=value
                            status.text=value
                            copy.isEnabled=true
                        }
                    }
                }.start()
            }
            override fun onSurfaceTextureSizeChanged(t:SurfaceTexture,w:Int,h:Int) {}
            override fun onSurfaceTextureUpdated(t:SurfaceTexture) {}
            override fun onSurfaceTextureDestroyed(t:SurfaceTexture):Boolean = synchronized(lock) {
                if(running) { detached=t; false } else true
            }
        }
        setContentView(panel)
    }
}
''')
assert 'android:exported="false" android:process=":surface236"' in m.read_text()
PY
git diff --check
echo PLAYFORGE_236_SURFACE_INTEGRATION_SOURCE_OK
