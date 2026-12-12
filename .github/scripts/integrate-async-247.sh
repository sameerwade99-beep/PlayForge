set -euo pipefail
(
cd "$RUNNER_TEMP/runtime247"
echo '54ef242117a1250326e10f3491ab46f8ce985a9c281a6690fb503e8efcd769db  gui247-async-evidence-bootstrap.cpio.gz' | sha256sum -c -
test "$(stat -c %s gui247-async-evidence-bootstrap.cpio.gz)" = 23877638
python3 - <<'PY'
import json
p=json.load(open("214-interactive-stream-proof.json"))
assert (p["width"],p["height"],p["control_count"],p["interactive_frames"],p["stop_index"],p["unique_rgb"])==(1920,1080,16,222,241,195)
assert p["explicit_stop"] and p["delivery_span_ms"]>=90000
q=json.load(open("223-virtio-gzip3-proof.json"))
assert q["guest_profile_serial_export_verified"] and q["frame_count"]==222 and q["fallback_frame_count_all"]==0
v=q["async_evidence247"]
assert v["frames"]==220 and len(v["paired_guest_benchmark"])==4
assert v["writer"]["slots"]==2 and v["writer"]["frames"]==220 and v["writer"]["bytes"]==1825479040 and v["writer"]["all_evidence_independently_verified"]
assert all(v["median_"+key+"_us"]>=0 for key in ("capture_validate","queue_wait_submit","convert","native_sha256","tile_pack","wire_ack"))
t=json.load(open("247-async-evidence-proof.json"))
assert t["exact_reconstruction"] and t["delta_frames"]==219 and t["keyframes"]==1
PY
echo PLAYFORGE_247_PINNED_RESEARCH_OK
)
(
cd "$RUNNER_TEMP/runtime245"
echo '87e2196252e1867037ed1638eee55c14d1c3efd85654fb8101975aba64a2cd5b  gui245-persistent-delta-bootstrap.cpio.gz' | sha256sum -c -
test "$(stat -c %s gui245-persistent-delta-bootstrap.cpio.gz)" = 23804285
python3 - <<'PY'
import json
p=json.load(open("214-interactive-stream-proof.json"))
assert (p["width"],p["height"],p["control_count"],p["interactive_frames"],p["stop_index"],p["unique_rgb"])==(1920,1080,16,135,154,132)
assert p["explicit_stop"] and p["delivery_span_ms"]>=90000
q=json.load(open("223-virtio-gzip3-proof.json"))
assert q["guest_profile_serial_export_verified"] and q["frame_count"]==135 and q["fallback_frame_count_all"]==0
assert q["persistent_delta245"]["frames"]==133
t=json.load(open("245-persistent-delta-proof.json"))
assert t["exact_reconstruction"] and t["delta_frames"]==132 and t["keyframes"]==1
PY
)
(
cd "$RUNNER_TEMP/runtime246"
echo '1822195c47842043936a82a14af4866ee5c9a45d9730b4d942bb587385eef464  gui246-optimized-delta-bootstrap.cpio.gz' | sha256sum -c -
test "$(stat -c %s gui246-optimized-delta-bootstrap.cpio.gz)" = 23815461
python3 - <<'PY'
import json
p=json.load(open("214-interactive-stream-proof.json"))
assert (p["width"],p["height"],p["control_count"],p["interactive_frames"],p["stop_index"],p["unique_rgb"])==(1920,1080,16,142,161,130)
assert p["explicit_stop"] and p["delivery_span_ms"]>=90000
q=json.load(open("223-virtio-gzip3-proof.json"))
assert q["guest_profile_serial_export_verified"] and q["frame_count"]==142 and q["fallback_frame_count_all"]==0
v=q["optimized_delta246"]
assert v["frames"]==140 and len(v["paired_guest_benchmark"])==4
assert all(v["median_"+key+"_us"]>=0 for key in ("capture_validate","save_evidence","convert","native_sha256","tile_pack","wire_ack"))
t=json.load(open("246-optimized-delta-proof.json"))
assert t["exact_reconstruction"] and t["delta_frames"]==139 and t["keyframes"]==1
PY
echo PLAYFORGE_246_PINNED_RESEARCH_OK
)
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


python3 - <<'PY'
from pathlib import Path
import os,json,hashlib,gzip,struct
work=Path(os.environ["RUNNER_TEMP"])
source=work/"runtime234"
out=Path("android/app/src/main/assets/diagnostic/surface237")
out.mkdir(parents=True,exist_ok=False)
rows=json.loads((source/"214-interactive-observation.json").read_text())
proof=json.loads((source/"214-interactive-stream-proof.json").read_text())
assert proof["width"]==1280 and proof["height"]==720 and proof["interactive_frames"]==108
assert [v["index"] for v in rows]==list(range(20,128))
manifest=[]
for i in (22,24,28,32):
    r=rows[i-20]
    assert r["mode"]=="raw"
    rgb=(source/f"234-live-{i}.rgb").read_bytes()
    xwd=(source/f"234-live-{i}.xwd").read_bytes()
    assert len(rgb)==2764800 and 100<=len(xwd)<=4194304
    h=struct.unpack(">25I",xwd[:100])
    assert 100<=h[0]<=4096 and h[1:7]==(7,2,24,1280,720,0)
    assert h[7] in (0,1) and h[11]==32 and h[12]==5120 and h[14:17]==(0xff0000,0xff00,0xff) and 0<=h[19]<=256
    pixels=xwd[h[0]+12*h[19]:]
    assert len(pixels)==3686400
    check=bytearray(2764800)
    for c,k in enumerate((2,1,0) if h[7]==0 else (1,2,3)):
        check[c::3]=pixels[k::4]
    sha=hashlib.sha256(rgb).hexdigest()
    assert check==rgb and sha==r["sha256"]
    (out/f"{i}.rgb.bin").write_bytes(gzip.compress(rgb,compresslevel=6,mtime=0))
    manifest.append(f"{i} {sha}")
assert len(set(v.split()[1] for v in manifest))>=3
(out/"manifest.txt").write_text("\n".join(manifest)+"\n")
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
def edit(p,a,b):
    s=p.read_text()
    assert s.count(a)==1,(str(p),a,s.count(a))
    p.write_text(s.replace(a,b))
p=root/"Surface236Activity.kt"
edit(p,'val value=try { GameSurface236().runOnDedicatedSurface(surface) }','''val value=try {
                        val first=GameSurface236().runOnDedicatedSurface(surface)
                        val second=if(first.startsWith("PLAYFORGE_236_NATIVE_SURFACE_OK")) GameSurface237.run(assets,surface) else "PLAYFORGE_237_REAL_FRAME_SKIPPED prerequisite failed"
                        first+"\\n"+second
                    }''')
(root/"GameSurface237.kt").write_text('''package com.playforge.playforge

import android.content.res.AssetManager
import android.view.Surface
import java.security.MessageDigest
import java.util.zip.GZIPInputStream

internal object GameSurface237 {
    private const val SIZE=1280*720*3
    private external fun nativeProbe(surface:Surface, images:ByteArray):String
    fun run(assets:AssetManager,surface:Surface):String {
        check(android.os.Looper.myLooper()!=android.os.Looper.getMainLooper() && surface.isValid)
        val ids=listOf(22,24,28,32)
        val lines=assets.open("diagnostic/surface237/manifest.txt").bufferedReader().use { it.readText() }.trim().lines()
        require(lines.size==ids.size)
        val all=ByteArray(SIZE*ids.size)
        for((j,id) in ids.withIndex()) {
            val parts=lines[j].split(" ")
            require(parts.size==2 && parts[0]==id.toString() && parts[1].matches(Regex("[a-f0-9]{64}")))
            GZIPInputStream(assets.open("diagnostic/surface237/$id.rgb.bin")).use { gz ->
                var n=0
                while(n<SIZE) {
                    val got=gz.read(all,j*SIZE+n,SIZE-n)
                    require(got>0)
                    n+=got
                }
                require(gz.read()==-1)
            }
            val md=MessageDigest.getInstance("SHA-256")
            md.update(all,j*SIZE,SIZE)
            require(md.digest().joinToString(""){"%02x".format(it.toInt() and 255)}==parts[1])
        }
        System.loadLibrary("playforge_surface237")
        return nativeProbe(surface,all)
    }
}
''')
# Reuse only the exact reviewed 236 source; keep the original diagnostic unchanged.
c=(work/"surface236/surface236.c").read_text()
def rep(a,b):
    global c
    assert c.count(a)==1,(a,c.count(a))
    c=c.replace(a,b)
rep('enum { W=1280, H=720, FRAMES=12 };','enum { W=1280, H=720, FRAMES=4 };')
# The fixture fill and palette are not used in the Android build of this variant.
rep('static const uint8_t palette[4][4]', '#ifdef PF236_HOST_TEST\nstatic const uint8_t palette[4][4]')
rep('#ifdef PF236_HOST_TEST\n#include <stdlib.h>','#include <stdlib.h>')
rep('#include <stdlib.h>\nstatic int ext', '''#include <stdlib.h>
static int fill_real(uint8_t *p,size_t stride,const uint8_t *rgb) {
    if(!p||!rgb||stride<W||stride>8192) return 0;
    for(size_t y=0;y<H;y++) for(size_t x=0;x<W;x++) {
        const uint8_t *s=rgb+3*(y*W+x);
        uint8_t *d=p+4*(y*stride+x);
        d[0]=s[0];d[1]=s[1];d[2]=s[2];d[3]=255;
    }
    return 1;
}
static int ext''')
rep('Java_com_playforge_playforge_GameSurface236_nativeProbe(JNIEnv *env,jobject self,jobject surface)', 'Java_com_playforge_playforge_GameSurface237_nativeProbe(JNIEnv *env,jobject self,jobject surface,jbyteArray images)')
rep('GLuint vs=0,fs=0,program=0,tex=0;','GLuint vs=0,fs=0,program=0,tex=0,fbo=0,verify_tex=0;\n    uint8_t *rgb=NULL,*readback=NULL;')
rep('if(!surface) goto done;','''if(!surface||!images||(*env)->GetArrayLength(env,images)!=FRAMES*W*H*3) goto done;
    rgb=malloc(W*H*3);readback=malloc(W*H*4);
    if(!rgb||!readback) goto done;''')
rep('attribute vec2 a; varying vec2 uv; void main(){gl_Position=vec4(a,0.,1.);uv=(a+1.)*.5;}','attribute vec2 a; varying highp vec2 uv; uniform float flipY; void main(){gl_Position=vec4(a,0.,1.);uv=(a+1.)*.5;uv.y=mix(uv.y,1.-uv.y,flipY);}')
rep('precision mediump float; varying vec2 uv; uniform sampler2D t; void main(){gl_FragColor=texture2D(t,uv);}','precision highp float; varying highp vec2 uv; uniform sampler2D t; void main(){gl_FragColor=texture2D(t,uv);}')
rep('if(sampler<0) goto done;','GLint flip=glGetUniformLocation(program,"flipY");\n    if(sampler<0||flip<0) goto done;')
rep('glActiveTexture(GL_TEXTURE0);','''glActiveTexture(GL_TEXTURE0);
    status="verify_fbo";
    glGenTextures(1,&verify_tex);glBindTexture(GL_TEXTURE_2D,verify_tex);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA,W,H,0,GL_RGBA,GL_UNSIGNED_BYTE,NULL);
    glGenFramebuffers(1,&fbo);glBindFramebuffer(GL_FRAMEBUFFER,fbo);
    glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,verify_tex,0);
    if(!verify_tex||!fbo||glCheckFramebufferStatus(GL_FRAMEBUFFER)!=GL_FRAMEBUFFER_COMPLETE||glGetError()!=GL_NO_ERROR) goto done;
    glBindFramebuffer(GL_FRAMEBUFFER,0);''')
rep('uint64_t a=now();','''(*env)->GetByteArrayRegion(env,images,(jsize)(f*W*H*3),W*H*3,(jbyte*)rgb);
        if((*env)->ExceptionCheck(env)) goto done;
        uint64_t a=now();''')
rep('if(!fill(pixels,desc.stride,f)) goto done;','if(!fill_real(pixels,desc.stride,rgb)) goto done;')
rep('''        glDrawArrays(GL_TRIANGLE_STRIP,0,4);
        for(unsigned stripe=0;stripe<4;stripe++) {
            uint8_t rgba[4]={0};
            glReadPixels((GLint)((2*stripe+1)*(unsigned)width/8),height/2,1,1,GL_RGBA,GL_UNSIGNED_BYTE,rgba);
            if(memcmp(rgba,palette[(stripe+f)%4],3)||glGetError()!=GL_NO_ERROR) goto done;
        }
        glFinish();''','''        glBindFramebuffer(GL_FRAMEBUFFER,fbo);
        glViewport(0,0,W,H);glUniform1f(flip,0.0f);
        glDrawArrays(GL_TRIANGLE_STRIP,0,4);
        glReadPixels(0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,readback);
        if(glGetError()!=GL_NO_ERROR) goto done;
        for(size_t i=0;i<(size_t)W*H;i++) {
            if(memcmp(readback+4*i,rgb+3*i,3)||readback[4*i+3]!=255) goto done;
        }
        glBindFramebuffer(GL_FRAMEBUFFER,0);
        glViewport(0,0,width,height);glClearColor(0,0,0,1);glClear(GL_COLOR_BUFFER_BIT);
        EGLint vw=width,vh=(EGLint)((int64_t)width*H/W);
        if(vh>height) { vh=height;vw=(EGLint)((int64_t)height*W/H); }
        glViewport((width-vw)/2,(height-vh)/2,vw,vh);
        glUniform1f(flip,1.0f);
        glDrawArrays(GL_TRIANGLE_STRIP,0,4);
        glFinish();
        if(glGetError()!=GL_NO_ERROR) goto done;''')
rep('if(program) glDeleteProgram(program);','if(fbo) glDeleteFramebuffers(1,&fbo);\n        if(verify_tex) glDeleteTextures(1,&verify_tex);\n        if(program) glDeleteProgram(program);')
rep('if(win) ANativeWindow_release(win);','if(win) ANativeWindow_release(win);\n    free(rgb);free(readback);\n    if((*env)->ExceptionCheck(env)) return NULL;')
rep('PLAYFORGE_236_NATIVE_SURFACE_%s','PLAYFORGE_237_REAL_FRAME_SURFACE_%s')
rep('synthetic fixture only, no game FPS','recorded Wine frames; exact offscreen RGB+alpha, not live or FPS')
p=Path("android/app/src/main/cpp/surface237.c")
p.parent.mkdir(parents=True,exist_ok=True)
p.write_text(c)
print("PLAYFORGE_237_REAL_CAPTURE_SOURCE_OK")
PY
git diff --check


python3 - <<'PY'
from pathlib import Path
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
def edit(p,a,b):
    s=p.read_text()
    assert s.count(a)==1,(str(p),a,s.count(a))
    p.write_text(s.replace(a,b))
p=root/"MainActivity.kt"
edit(p,'val rawOpt234 = if (virtio223) android.widget.CheckBox(this).apply {','''val surfaceOpt238 = if (virtio223) android.widget.CheckBox(this).apply {
              text = "Live HardwareBuffer / EGL 238 — عرض مباشر تجريبي"
              setTextColor(android.graphics.Color.WHITE)
              isChecked = false
          } else null
          val rawOpt234 = if (virtio223) android.widget.CheckBox(this).apply {''')
edit(p,'addView(checkNotNull(rawOpt234))','addView(checkNotNull(rawOpt234))\n                              addView(checkNotNull(surfaceOpt238))')
edit(p,'rawOpt234?.isChecked == true) else null','rawOpt234?.isChecked == true, surfaceOpt238?.isChecked == true) else null')
edit(p,'val raw234: Boolean = false) {','val raw234: Boolean = false, val surface238: Boolean = false) {')
edit(p,'GameLimits221.EXTENDED else GameLimits221.SHORT, raw234) {','GameLimits221.EXTENDED else GameLimits221.SHORT, raw234, surface238) {')
p=root/"GameNativeSession221.kt"
edit(p,'private val mixed: Boolean = false,','private val mixed: Boolean = false,\n    private val surface238: Boolean = false,')
edit(p,'private var image: ImageView? = null','''private var image: ImageView? = null
    @Volatile private var surfaceReady238: android.view.Surface? = null
    private var renderer238: GameLive238? = null
    @Volatile private var presented238 = 0
    private val render238Ns = mutableListOf<Long>()
    private fun surface238Summary(): String {
        val v = synchronized(render238Ns) { render238Ns.sorted() }
        return "PF238_LIVE_SURFACE enabled=$surface238 frames=$presented238 median_us="+
            (if(v.isEmpty()) 0L else v[v.size/2]/1000L)
    }''')
edit(p,'fun perf225Summary(): String = if(mixed) perf234.summary() else perf225.summary() + "\\n" + perf226.summary()','fun perf225Summary(): String = (if(mixed) perf234.summary() else perf225.summary() + "\\n" + perf226.summary()) + "\\n" + surface238Summary()')
edit(p,'root.addView(image,LinearLayout.LayoutParams(-1,0,1f))','''if(surface238) {
            val view=android.view.SurfaceView(activity)
            view.holder.addCallback(object:android.view.SurfaceHolder.Callback {
                override fun surfaceCreated(h:android.view.SurfaceHolder) { surfaceReady238=h.surface }
                override fun surfaceChanged(h:android.view.SurfaceHolder,f:Int,w:Int,z:Int) {}
                override fun surfaceDestroyed(h:android.view.SurfaceHolder) {
                    surfaceReady238=null
                    if(!closingUi && active()) abortFromUi("Native EGL surface destroyed")
                }
            })
            root.addView(view,LinearLayout.LayoutParams(-1,0,1f))
        } else root.addView(image,LinearLayout.LayoutParams(-1,0,1f))''')
edit(p,'private fun showFrame(frame: GameFrameWire221.Frame): Pair<Long,Long> {\n        val start = System.nanoTime()','''private fun showFrame(frame: GameFrameWire221.Frame): Pair<Long,Long> {
        if(surface238) {
            if(renderer238==null) {
                ui { ensurePanel() }
                waitUntil(10000,"Live EGL surface unavailable") { surfaceReady238?.isValid==true }
                renderer238=GameLive238(checkNotNull(surfaceReady238))
            }
            val begin=System.nanoTime()
            check(active())
            checkNotNull(renderer238).draw(frame.rgb,frame.index)
            val elapsed=System.nanoTime()-begin
            presented238++
            if(frame.index>=22) synchronized(render238Ns) { render238Ns.add(elapsed) }
            if(frame.index<20) ui { status?.text="HardwareBuffer HD \${frame.index+1}/20" }
            return 0L to elapsed
        }
        val start = System.nanoTime()'''.replace("\\$","$"))
edit(p,'} catch(e: Exception) { abort("Frames: "+(e.message?:e.javaClass.simpleName)) }','''} catch(e: Throwable) { abort("Frames: "+(e.message?:e.javaClass.simpleName)) }
                finally { renderer238?.close(); renderer238=null }''')
edit(p,'if(!transportDone || aborted.get() || exit!=0 || !complete','if((surface238 && presented238!=frames) || !transportDone || aborted.get() || exit!=0 || !complete')
(root/"GameLive238.kt").write_text('''package com.playforge.playforge

import android.view.Surface

/** All JNI calls owned by the existing frame worker. No fallback or arbitrary inputs. */
internal class GameLive238(surface:Surface) : AutoCloseable {
    private val owner=Thread.currentThread()
    private var handle:Long
    private var next=0
    init {
        check(surface.isValid && android.os.Looper.myLooper()!=android.os.Looper.getMainLooper())
        System.loadLibrary("playforge_live238")
        handle=openNative(surface)
        check(handle!=0L) { "Live EGL initialization failed" }
    }
    private external fun openNative(surface:Surface):Long
    private external fun drawNative(handle:Long,rgb:ByteArray,index:Int):Int
    private external fun closeNative(handle:Long)
    fun draw(rgb:ByteArray,index:Int) {
        check(Thread.currentThread()===owner && handle!=0L && index==next && index in 0..159 && rgb.size==2764800)
        val rc=drawNative(handle,rgb,index)
        check(rc==0) { "Live EGL draw failed stage=$rc index=$index" }
        next++
    }
    override fun close() {
        check(Thread.currentThread()===owner)
        if(handle!=0L) { closeNative(handle);handle=0L }
    }
}
''')
PY
cat > android/app/src/main/cpp/live238.c <<'C'
#include <jni.h>
#include <android/hardware_buffer.h>
#include <android/native_window_jni.h>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES2/gl2.h>
#include <GLES2/gl2ext.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
enum { W=1280,H=720 };
typedef struct {
    ANativeWindow *window;
    AHardwareBuffer *buf;
    EGLDisplay d;
    EGLSurface s;
    EGLContext c;
    PFNEGLGETNATIVECLIENTBUFFERANDROIDPROC client;
    PFNEGLCREATEIMAGEKHRPROC create;
    PFNEGLDESTROYIMAGEKHRPROC destroy;
    PFNGLEGLIMAGETARGETTEXTURE2DOESPROC target;
    GLuint program,vs,fs,texture;
    uint32_t stride;
    uint8_t *rgb;
    int next,current;
} State;
static GLuint shader(GLenum kind,const char *src) {
    GLuint a=glCreateShader(kind);
    if(!a) return 0;
    glShaderSource(a,1,&src,NULL);glCompileShader(a);
    GLint ok=0;glGetShaderiv(a,GL_COMPILE_STATUS,&ok);
    if(!ok){glDeleteShader(a);return 0;}
    return a;
}
static void cleanup(State *p) {
    if(!p)return;
    if(p->current) {
        glFinish();
        if(p->texture)glDeleteTextures(1,&p->texture);
        if(p->program)glDeleteProgram(p->program);
        if(p->vs)glDeleteShader(p->vs);
        if(p->fs)glDeleteShader(p->fs);
        eglMakeCurrent(p->d,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);
    }
    if(p->s!=EGL_NO_SURFACE)eglDestroySurface(p->d,p->s);
    if(p->c!=EGL_NO_CONTEXT)eglDestroyContext(p->d,p->c);
    /* EGLDisplay may also be used by Flutter; never eglTerminate it here. */
    eglReleaseThread();
    if(p->buf)AHardwareBuffer_release(p->buf);
    if(p->window)ANativeWindow_release(p->window);
    free(p->rgb);free(p);
}
JNIEXPORT jlong JNICALL Java_com_playforge_playforge_GameLive238_openNative(JNIEnv *e,jobject self,jobject surface) {
    (void)self;
    State *p=calloc(1,sizeof(*p));if(!p)return 0;
    p->d=EGL_NO_DISPLAY;p->s=EGL_NO_SURFACE;p->c=EGL_NO_CONTEXT;
    p->window=ANativeWindow_fromSurface(e,surface);if(!p->window)goto fail;
    p->rgb=malloc(W*H*3);if(!p->rgb)goto fail;
    p->d=eglGetDisplay(EGL_DEFAULT_DISPLAY);
    if(p->d==EGL_NO_DISPLAY||!eglInitialize(p->d,NULL,NULL)||!eglBindAPI(EGL_OPENGL_ES_API))goto fail;
    p->client=(PFNEGLGETNATIVECLIENTBUFFERANDROIDPROC)eglGetProcAddress("eglGetNativeClientBufferANDROID");
    p->create=(PFNEGLCREATEIMAGEKHRPROC)eglGetProcAddress("eglCreateImageKHR");
    p->destroy=(PFNEGLDESTROYIMAGEKHRPROC)eglGetProcAddress("eglDestroyImageKHR");
    p->target=(PFNGLEGLIMAGETARGETTEXTURE2DOESPROC)eglGetProcAddress("glEGLImageTargetTexture2DOES");
    if(!p->client||!p->create||!p->destroy||!p->target)goto fail;
    EGLConfig cfg;EGLint n=0,visual=0;
    const EGLint attrs[]={EGL_SURFACE_TYPE,EGL_WINDOW_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_ES2_BIT,EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_ALPHA_SIZE,8,EGL_NONE};
    if(!eglChooseConfig(p->d,attrs,&cfg,1,&n)||n!=1||!eglGetConfigAttrib(p->d,cfg,EGL_NATIVE_VISUAL_ID,&visual))goto fail;
    if(ANativeWindow_setBuffersGeometry(p->window,0,0,visual))goto fail;
    const EGLint ca[]={EGL_CONTEXT_CLIENT_VERSION,2,EGL_NONE};
    p->c=eglCreateContext(p->d,cfg,EGL_NO_CONTEXT,ca);
    if(p->c==EGL_NO_CONTEXT)goto fail;
    p->s=eglCreateWindowSurface(p->d,cfg,p->window,NULL);
    if(p->s==EGL_NO_SURFACE||!eglMakeCurrent(p->d,p->s,p->s,p->c))goto fail;
    p->current=1;
    p->vs=shader(GL_VERTEX_SHADER,"attribute vec2 a; varying highp vec2 uv; void main(){gl_Position=vec4(a,0.,1.);uv=(a+1.)*.5;uv.y=1.-uv.y;}");
    p->fs=shader(GL_FRAGMENT_SHADER,"precision highp float; varying highp vec2 uv; uniform sampler2D t; void main(){gl_FragColor=texture2D(t,uv);}");
    if(!p->vs||!p->fs)goto fail;
    p->program=glCreateProgram();if(!p->program)goto fail;
    glAttachShader(p->program,p->vs);glAttachShader(p->program,p->fs);glBindAttribLocation(p->program,0,"a");glLinkProgram(p->program);
    GLint linked=0;glGetProgramiv(p->program,GL_LINK_STATUS,&linked);if(!linked)goto fail;
    glUseProgram(p->program);
    GLint sampler=glGetUniformLocation(p->program,"t");if(sampler<0)goto fail;
    glUniform1i(sampler,0);glDisable(GL_DITHER);glActiveTexture(GL_TEXTURE0);
    static const GLfloat xy[]={-1,-1,1,-1,-1,1,1,1};
    glBindBuffer(GL_ARRAY_BUFFER,0);glVertexAttribPointer(0,2,GL_FLOAT,GL_FALSE,0,xy);glEnableVertexAttribArray(0);
    AHardwareBuffer_Desc desc={0};desc.width=W;desc.height=H;desc.layers=1;
    desc.format=AHARDWAREBUFFER_FORMAT_R8G8B8A8_UNORM;
    desc.usage=AHARDWAREBUFFER_USAGE_CPU_WRITE_OFTEN|AHARDWAREBUFFER_USAGE_GPU_SAMPLED_IMAGE;
    if(AHardwareBuffer_allocate(&desc,&p->buf)||!p->buf)goto fail;
    AHardwareBuffer_describe(p->buf,&desc);
    if(desc.width!=W||desc.height!=H||desc.layers!=1||desc.format!=AHARDWAREBUFFER_FORMAT_R8G8B8A8_UNORM||desc.stride<W||desc.stride>8192||glGetError()!=GL_NO_ERROR)goto fail;
    p->stride=desc.stride;
    return (jlong)(intptr_t)p;
fail:cleanup(p);return 0;
}
JNIEXPORT jint JNICALL Java_com_playforge_playforge_GameLive238_drawNative(JNIEnv *e,jobject self,jlong handle,jbyteArray rgb,jint index) {
    (void)self;State *p=(State*)(intptr_t)handle;
    if(!p||!rgb||index!=p->next||index<0||index>159||(*e)->GetArrayLength(e,rgb)!=W*H*3)return 1;
    (*e)->GetByteArrayRegion(e,rgb,0,W*H*3,(jbyte*)p->rgb);
    if((*e)->ExceptionCheck(e))return 2;
    void *mem=NULL;
    if(AHardwareBuffer_lock(p->buf,AHARDWAREBUFFER_USAGE_CPU_WRITE_OFTEN,-1,NULL,&mem))return 3;
    if(!mem){AHardwareBuffer_unlock(p->buf,NULL);return 4;}
    for(size_t y=0;y<H;y++)for(size_t x=0;x<W;x++) {
        uint8_t *d=(uint8_t*)mem+4*(y*p->stride+x);
        const uint8_t *s=p->rgb+3*(y*W+x);
        d[0]=s[0];d[1]=s[1];d[2]=s[2];d[3]=255;
    }
    if(AHardwareBuffer_unlock(p->buf,NULL))return 5;
    EGLClientBuffer cb=p->client(p->buf);if(!cb)return 6;
    const EGLint ia[]={EGL_IMAGE_PRESERVED_KHR,EGL_TRUE,EGL_NONE};
    EGLImageKHR img=p->create(p->d,EGL_NO_CONTEXT,EGL_NATIVE_BUFFER_ANDROID,cb,ia);
    if(img==EGL_NO_IMAGE_KHR)return 7;
    int rc=8;
    glGenTextures(1,&p->texture);
    if(!p->texture)goto done;
    glBindTexture(GL_TEXTURE_2D,p->texture);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    p->target(GL_TEXTURE_2D,(GLeglImageOES)img);
    EGLint w=0,h=0;
    if(glGetError()!=GL_NO_ERROR||!eglQuerySurface(p->d,p->s,EGL_WIDTH,&w)||!eglQuerySurface(p->d,p->s,EGL_HEIGHT,&h)||w<16||h<16||w>8192||h>8192)goto done;
    glViewport(0,0,w,h);glClearColor(0,0,0,1);glClear(GL_COLOR_BUFFER_BIT);
    EGLint vw=w,vh=(EGLint)((int64_t)w*H/W);
    if(vh>h){vh=h;vw=(EGLint)((int64_t)h*W/H);}
    glViewport((w-vw)/2,(h-vh)/2,vw,vh);glDrawArrays(GL_TRIANGLE_STRIP,0,4);
    glFinish();
    if(glGetError()!=GL_NO_ERROR){rc=9;goto done;}
    if(!eglSwapBuffers(p->d,p->s)){rc=10;goto done;}
    rc=0;
done:
    glFinish();
    if(p->texture){glDeleteTextures(1,&p->texture);p->texture=0;}
    if(!p->destroy(p->d,img)&&!rc)rc=11;
    if(!rc)p->next++;
    return rc;
}
JNIEXPORT void JNICALL Java_com_playforge_playforge_GameLive238_closeNative(JNIEnv *e,jobject self,jlong handle) {
    (void)e;(void)self;cleanup((State*)(intptr_t)handle);
}
C
# Build the independent live adapter; use the same exact NDK revision as 236.
NDK="$ANDROID_HOME/ndk/28.2.13676358"
if [ ! -x "$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin/clang" ]; then
  "$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager" 'ndk;28.2.13676358'
fi
TOOL="$NDK/toolchains/llvm/prebuilt/linux-x86_64/bin"
"$TOOL/aarch64-linux-android31-clang" -std=c11 -O2 -Wall -Wextra -Werror -fPIC -shared -Wl,--no-undefined,-z,max-page-size=16384 android/app/src/main/cpp/live238.c -landroid -lEGL -lGLESv2 -o android/app/src/main/jniLibs/arm64-v8a/libplayforge_live238.so
"$TOOL/llvm-readelf" -h -l -d -Ws android/app/src/main/jniLibs/arm64-v8a/libplayforge_live238.so > "$RUNNER_TEMP/live238-elf.txt"
grep -Fq Java_com_playforge_playforge_GameLive238_drawNative "$RUNNER_TEMP/live238-elf.txt"
git diff --check
echo PLAYFORGE_238_LIVE_SURFACE_INTEGRATION_SOURCE_OK

# Explicit 6/8-vCPU and memory profiles, retaining the verified HD path.
python3 - <<'PY'
from pathlib import Path
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
p=root/"MainActivity.kt"
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b)
edit('4 to "4 vCPU / Multi TCG — أربع نوى تجريبية (45 ثانية)"','''4 to "4 vCPU / Multi TCG — أربع نوى تجريبية (45 ثانية)",
                  6 to "6 vCPU / Multi TCG — ست نوى تجريبية (45 ثانية)",
                  8 to "8 vCPU / Multi TCG — ثماني نوى تجريبية (45 ثانية)"''')
edit('val optIn227 = if (virtio223) android.widget.RadioGroup(this).apply {','''val optInRam242 = if (virtio223) android.widget.Spinner(this).apply {
              adapter = android.widget.ArrayAdapter(this@MainActivity, android.R.layout.simple_spinner_dropdown_item,
                  listOf("3072 MiB (default)", "4096 MiB", "6144 MiB", "8192 MiB (requires 10 GiB free)"))
              setSelection(0)
          } else null
          val optIn227 = if (virtio223) android.widget.RadioGroup(this).apply {''')
edit('addView(radio)\n                              addView(checkNotNull(rawOpt234))','''addView(radio)
                              addView(android.widget.TextView(this@MainActivity).apply { text = "Guest RAM — الذاكرة الافتراضية" })
                              addView(checkNotNull(optInRam242))
                              addView(android.widget.TextView(this@MainActivity).apply { text = "1280 × 720 (verified); 1080p pending full-path validation" })
                              addView(checkNotNull(rawOpt234))''')
edit('rawOpt234?.isChecked == true, surfaceOpt238?.isChecked == true) else null','rawOpt234?.isChecked == true, surfaceOpt238?.isChecked == true, GameResources242.ramAt(optInRam242?.selectedItemPosition ?: 0)) else null')
edit('val surface238: Boolean = false) {','val surface238: Boolean = false, val requestedRam242: Int = 3072) {')
edit('check(memoryOkay(5368709120L)) { "3 GiB guest requires 5 GiB available host RAM; " + resources() }','''val guestRam242 = live?.requestedRam242 ?: 3072
                      val minHost242 = GameResources242.requiredBytes(guestRam242)
                      check(memoryOkay(minHost242)) { "Selected guest RAM requires 2 GiB additional available host RAM; no automatic fallback; " + resources() }''')
edit('check(memoryOkay(5368709120L)) { "Insufficient host RAM after staging; " + resources() }','check(memoryOkay(minHost242)) { "Insufficient host RAM for selected profile after staging; no fallback; " + resources() }')
edit('val tcg227 = GameTcg227.select(gui,virtio223,live?.requested227 ?: 1)','''val tcg227 = GameTcg227.select(gui,virtio223,live?.requested227 ?: 1)
              check(GameResources242.cpuAllowed(tcg227.cpus.toInt(),Runtime.getRuntime().availableProcessors())) { "Selected vCPU count exceeds Android-visible processors; no fallback" }''')
edit('"-cpu", "max", "-smp", tcg227.cpus, "-m", "3072"','"-cpu", "max", "-smp", tcg227.cpus, "-m", guestRam242.toString()')
edit('STEP: start QEMU with 3072 MiB\\n','STEP: start QEMU with $guestRam242 MiB\\n')
edit('if (virtio223 && (raw234 || requested227 == 4)) GameLimits221.QUAD_COMPARE','if (virtio223 && (raw234 || requested227 >= 4)) GameLimits221.QUAD_COMPARE')
edit('if (raw234 || tcg227 == GameTcg227.QUAD) 45000 else 90000','if (raw234 || tcg227.cpus.toInt() >= 4) 45000 else 90000')
edit('phases.add("PF227_TCG_PROFILE mode=" + tcg227.name + " vcpu=" + tcg227.cpus)','phases.add("PF227_TCG_PROFILE mode=" + tcg227.name + " vcpu=" + tcg227.cpus)\n                      phases.add("PF242_MANUAL_PROFILE vcpu=" + tcg227.cpus + " ram_mib=" + guestRam242 + " resolution=1280x720")')
p.write_text(s)
p=root/"GameTcg227.kt"
s=p.read_text()
edit('QUAD("4","thread=multi; 4 vCPU (experimental; coroutine guard retained)");','''QUAD("4","thread=multi; 4 vCPU (experimental; coroutine guard retained)"),
    HEXA("6","thread=multi; 6 vCPU (experimental; coroutine guard retained)"),
    OCTA("8","thread=multi; 8 vCPU (experimental; coroutine guard retained)");''')
edit('QUAD -> arrayOf("-accel","tcg,thread=multi")','''QUAD -> arrayOf("-accel","tcg,thread=multi")
        HEXA -> arrayOf("-accel","tcg,thread=multi")
        OCTA -> arrayOf("-accel","tcg,thread=multi")''')
edit('setOf(1,2,4)','setOf(1,2,4,6,8)')
edit('4 -> QUAD','8 -> OCTA\n                6 -> HEXA\n                4 -> QUAD')
p.write_text(s)
(root/"GameResources242.kt").write_text('''package com.playforge.playforge

/** Manual bounded profile; never downshift requested resources. */
internal object GameResources242 {
    private val memory = intArrayOf(3072,4096,6144,8192)
    fun ramAt(index:Int):Int {
        require(index in memory.indices)
        return memory[index]
    }
    fun requiredBytes(mib:Int):Long {
        require(mib in memory)
        return (mib.toLong()+2048L)*1048576L
    }
    fun cpuAllowed(requested:Int, visible:Int):Boolean =
        requested in setOf(1,2,4,6,8) && requested<=visible
}
''')
PY
git diff --check
cat > "$RUNNER_TEMP/Manual242Test.kt" <<'KT'
package com.playforge.playforge
fun main() {
    for(n in listOf(1,2,4,6,8)) {
        val p=GameTcg227.select(true,true,n)
        check(p.cpus==n.toString())
        check(p.accelArgs().contentEquals(arrayOf("-accel",if(n==1) "tcg,thread=single" else "tcg,thread=multi")))
        check(GameResources242.cpuAllowed(n,8))
    }
    for(n in listOf(-1,0,3,5,7,9,16)) {
        check(runCatching{GameTcg227.select(true,true,n)}.isFailure)
        check(!GameResources242.cpuAllowed(n,8))
    }
    check(!GameResources242.cpuAllowed(8,6))
    check(runCatching{GameTcg227.select(true,false,8)}.isFailure)
    check(runCatching{GameTcg227.select(false,false,8)}.isFailure)
    for((i,mib) in listOf(3072,4096,6144,8192).withIndex()) {
        check(GameResources242.ramAt(i)==mib)
        check(GameResources242.requiredBytes(mib)==(mib+2048L)*1048576L)
    }
    for(mib in listOf(-1,0,2048,9000,Int.MAX_VALUE)) check(runCatching{GameResources242.requiredBytes(mib)}.isFailure)
    check(GameResources242.requiredBytes(8192)>8147L*1048576L)
    println("PLAYFORGE_242_MANUAL_PROFILE_POLICY_OK")
}
KT
base=android/app/src/main/kotlin/com/playforge/playforge
kotlinc -jvm-target 1.8 "$base/GameTcg227.kt" "$base/GameResources242.kt" "$RUNNER_TEMP/Manual242Test.kt" -include-runtime -d "$RUNNER_TEMP/manual242.jar"
java -jar "$RUNNER_TEMP/manual242.jar"

# 242: Full HD is an explicit session profile, never inferred from incoming bytes.
python3 - <<'PY'
from pathlib import Path
import re
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
def edit(p,a,b):
    s=p.read_text()
    assert s.count(a)==1,(str(p),a,s.count(a))
    p.write_text(s.replace(a,b))
p=root/"MainActivity.kt"
s=p.read_text()
a=s.index("    private val game234Bytes =")
b=s.index("    private fun encodeGame189Png(",a)
clone=s[a:b]
for old,new in [("game234","game242"),("Game234","Game242"),("GAME_234","GAME_242"),("Game 234","Game 242"),("gui241-fused-raw-bootstrap","gui242-fullhd-octa-bootstrap"),("23798505L","23798580L"),("91681368d30da6f081da12c9e4c13e1f65ec928038229cc3abbbfb26cbcea3e1","adfcc7ed903e4d824bb5066672be7eef431d9151cba3ccfda9c9518803429d29")]:
    assert old in clone,old
    clone=clone.replace(old,new)
p.write_text(s[:b]+clone+s[b:])
edit(p,"private val game234Request = 7237","private val game234Request = 7237\n    private val game242Request = 7239")
edit(p,"&& requestCode != exe235Request) return","&& requestCode != exe235Request && requestCode != game242Request) return")
edit(p,"game234Request -> importGame234(uri)","game234Request -> importGame234(uri)\n                    game242Request -> importGame242(uri)")
edit(p,'"importGame234", "inspectGameExe235", "ackGame199"','"importGame234", "importGame242", "inspectGameExe235", "ackGame199"')
edit(p,'if (call.method == "inspectGameExe235" ||','if (call.method == "importGame242" || call.method == "inspectGameExe235" ||')
edit(p,'"importGame234" -> game234Request','"importGame234" -> game234Request\n                            "importGame242" -> game242Request')
edit(p,'val optInRam242 = if (virtio223) android.widget.Spinner(this).apply {','''val fullOpt242 = if (virtio223) android.widget.CheckBox(this).apply {
              text = "Full HD 1920 × 1080 — requires RAW and Bootstrap 242"
              isChecked = false
              setTextColor(android.graphics.Color.WHITE)
          } else null
          val optInRam242 = if (virtio223) android.widget.Spinner(this).apply {''')
edit(p,'listOf("3072 MiB (default)", "4096 MiB", "6144 MiB", "8192 MiB (requires 10 GiB free)")','listOf("3072 MiB (default)", "4096 MiB", "5120 MiB", "6144 MiB", "8192 MiB (requires 10 GiB free)")')
edit(p,'addView(android.widget.TextView(this@MainActivity).apply { text = "1280 × 720 (verified); 1080p pending full-path validation" })','''addView(android.widget.TextView(this@MainActivity).apply {
                                  val info=android.app.ActivityManager.MemoryInfo()
                                  getSystemService(android.app.ActivityManager::class.java).getMemoryInfo(info)
                                  text = "Available RAM / الذاكرة المتاحة: " + info.availMem/1048576L + " MiB. Reserve 2048 MiB."
                              })
                              addView(checkNotNull(fullOpt242))''')
edit(p,'GameResources242.ramAt(optInRam242?.selectedItemPosition ?: 0)) else null','GameResources242.ramAt(optInRam242?.selectedItemPosition ?: 0), fullOpt242?.isChecked == true) else null')
edit(p,'val requestedRam242: Int = 3072) {','val requestedRam242: Int = 3072, val full242: Boolean = false) {')
edit(p,'GameLimits221.EXTENDED else GameLimits221.SHORT, raw234, surface238) {','GameLimits221.EXTENDED else GameLimits221.SHORT, raw234, surface238, full242) {')
edit(p,'check(!raw234 || virtio223)','check(!raw234 || virtio223)\n              val full242 = live?.full242 == true\n              check(!full242 || (virtio223 && raw234)) { "1080p requires explicit Fused RAW selection and Bootstrap 242; no fallback" }')
edit(p,'val gameSource = if (raw234) game234Source()','val gameSource = if (full242) game242Source().also { verifyGame242Source(it) } else if (raw234) game234Source()')
edit(p,'val gameBytes = if (raw234) game234Bytes','val gameBytes = if (full242) game242Bytes else if (raw234) game234Bytes')
edit(p,'val gameSha = if (raw234) game234Sha','val gameSha = if (full242) game242Sha else if (raw234) game234Sha')
edit(p,'+ " resolution=1280x720")','+ " resolution=" + (if(full242) "1920x1080" else "1280x720"))')
edit(p,'GameGuest228.parse(report,(live?.native221?.acceptedFrames() ?: 0)-20,live?.raw234 == true)','GameGuest228.parse(report,(live?.native221?.acceptedFrames() ?: 0)-20,live?.raw234 == true,live?.full242 == true)')
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
a="onTap: _busy ? null : () => _x11('importGame234'),\n          )),"
edit(ui,a,a+"""
          Card(child: ListTile(
            title: Text(t('استيراد ملف Full HD 242', 'Import Full HD 242 bootstrap')),
            subtitle: const Text('gui242-fullhd-octa-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame242'),
          )),""")
p=root/"GameResources242.kt"
edit(p,'intArrayOf(3072,4096,6144,8192)','intArrayOf(3072,4096,5120,6144,8192)')
p=root/"GameFrameWire221.kt"
edit(p,'mixed: Boolean = false): Frame {','mixed: Boolean = false, full242: Boolean = false): Frame {\n        require(!full242 || mixed)\n        val width=if(full242) 1920 else WIDTH\n        val height=if(full242) 1080 else HEIGHT\n        val rawBytes=width*height*3\n        val gzipCap=if(full242) 1048576 else MAX_GZIP')
edit(p,'GameRaw234.read(data,expectedIndex,wireStart)','GameRaw234.read(data,expectedIndex,wireStart,full242)')
edit(p,'h.short.toInt() == WIDTH && h.short.toInt() == HEIGHT','h.short.toInt() == width && h.short.toInt() == height')
edit(p,'h.int == RAW_BYTES','h.int == rawBytes')
edit(p,'length in 20..MAX_GZIP','length in 20..gzipCap')
edit(p,'inflateExact(compressed)','inflateExact(compressed,rawBytes)')
edit(p,'private fun inflateExact(gzip: ByteArray): ByteArray','private fun inflateExact(gzip: ByteArray,rawBytes:Int): ByteArray')
s=p.read_text()
assert s.count("RAW_BYTES")==4,(s.count("RAW_BYTES"),s)
a=s.index("private fun inflateExact")
p.write_text(s[:a]+s[a:].replace("RAW_BYTES","rawBytes"))
p=root/"GameRaw234.kt"
edit(p,'fun read(data:DataInputStream,index:Int,start:Long):GameFrameWire221.Frame {','''fun read(data:DataInputStream,index:Int,start:Long,full242:Boolean=false):GameFrameWire221.Frame {
        val width=if(full242) 1920 else 1280
        val height=if(full242) 1080 else 720
        val pixels=width*height
        val cap=if(full242) 9437184 else CAP''')
s=p.read_text()
a=s.index("    fun read(");b=s.index("    fun ack(",a)
t=s[a:b].replace("PIXELS","pixels").replace("..CAP","..cap").replace("v[4]==1280 && v[5]==720","v[4]==width && v[5]==height").replace("v[12]==5120","v[12]==width*4")
p.write_text(s[:a]+t+s[b:])
edit(p,'internal class GamePerf234 {','internal class GamePerf234(private val full242:Boolean=false) {')
edit(p,'require(payload in if(raw) 100..4194304 else 20..262144)','require(payload in if(raw) 100..(if(full242) 9437184 else 4194304) else 20..(if(full242) 1048576 else 262144))')
p=root/"GameGuest228.kt"
edit(p,'mixed:Boolean=false):String?','mixed:Boolean=false, full242:Boolean=false):String?')
edit(p,'row[4].toInt() in 100..4194304','row[4].toInt() in 100..(if(full242) 9437184 else 4194304)')
edit(p,'row[4].toInt() in 20..262144','row[4].toInt() in 20..(if(full242) 1048576 else 262144)')
p=root/"GameTransport221.kt"
edit(p,'private val mixed: Boolean = false\n','private val mixed: Boolean = false,\n    private val full242:Boolean=false\n')
edit(p,'GameFrameWire221.read(input, expected, limits, mixed)','GameFrameWire221.read(input, expected, limits, mixed,full242)')
p=root/"GameLocalSockets221.kt"
edit(p,'private val mixed: Boolean\n','private val mixed: Boolean,\n    private val full242:Boolean\n')
edit(p,'{ abort() }, limits, mixed)','{ abort() }, limits, mixed,full242)')
edit(p,'mixed: Boolean = false): GameLocalSockets221','mixed: Boolean = false,full242:Boolean=false): GameLocalSockets221')
edit(p,'GameLocalSockets221(child,control,frames,foreground,limits,mixed)','GameLocalSockets221(child,control,frames,foreground,limits,mixed,full242)')
p=root/"GameNativeSession221.kt"
edit(p,'private val surface238: Boolean = false,','private val surface238: Boolean = false,\n    private val full242:Boolean=false,')
edit(p,'GameLocalSockets221.connect(process,workspace,::active,limits,mixed)','GameLocalSockets221.connect(process,workspace,::active,limits,mixed,full242)')
edit(p,'GamePerf234()','GamePerf234(full242)')
edit(p,'IntArray(GameFrameWire221.WIDTH*GameFrameWire221.HEIGHT)','IntArray(if(full242) 1920*1080 else GameFrameWire221.WIDTH*GameFrameWire221.HEIGHT)')
edit(p,'Bitmap.createBitmap(pixels,1280,720,Bitmap.Config.ARGB_8888)','Bitmap.createBitmap(pixels,if(full242) 1920 else 1280,if(full242) 1080 else 720,Bitmap.Config.ARGB_8888)')
edit(p,'GameLive238(checkNotNull(surfaceReady238))','GameLive238(checkNotNull(surfaceReady238),full242)')
edit(p,'"PlayForge — HD 720p"','if(full242) "PlayForge — Full HD 1080p" else "PlayForge — HD 720p"')
edit(p,'"تهيئة اللعبة HD 720p / Preparing game"','if(full242) "Preparing game — Full HD 1080p" else "تهيئة اللعبة HD 720p / Preparing game"')
p=root/"GameLive238.kt"
edit(p,'GameLive238(surface:Surface)','GameLive238(surface:Surface,private val full242:Boolean=false)')
edit(p,'handle=openNative(surface)','handle=openNative(surface,if(full242) 1920 else 1280,if(full242) 1080 else 720)')
edit(p,'openNative(surface:Surface):Long','openNative(surface:Surface,width:Int,height:Int):Long')
edit(p,'rgb.size==2764800','rgb.size==(if(full242) 6220800 else 2764800)')
p=Path("android/app/src/main/cpp/live238.c")
s=p.read_text()
assert s.count("enum { W=1280,H=720 };")==1
s=s.replace("enum { W=1280,H=720 };","").replace("uint32_t stride;","uint32_t stride,width,height;")
s=s.replace("jobject self,jobject surface) {","jobject self,jobject surface,jint width,jint height) {")
s=s.replace("    State *p=calloc(1,sizeof(*p));if(!p)return 0;","    if(!((width==1280&&height==720)||(width==1920&&height==1080)))return 0;\n    State *p=calloc(1,sizeof(*p));if(!p)return 0;\n    p->width=(uint32_t)width;p->height=(uint32_t)height;")
s=re.sub(r"\bW\b","p->width",s)
s=re.sub(r"\bH\b","p->height",s)
s=s.replace("GetArrayLength(e,rgb)!=p->width*p->height*3","GetArrayLength(e,rgb)!=(jsize)(p->width*p->height*3)")
assert "desc.width=p->width" in s and "desc.height=p->height" in s
p.write_text(s)
PY
# Rebuild the exact JNI adapter for both bounded dimensions.
"$TOOL/aarch64-linux-android31-clang" -std=c11 -O2 -Wall -Wextra -Werror -fPIC -shared -Wl,--no-undefined,-z,max-page-size=16384 android/app/src/main/cpp/live238.c -landroid -lEGL -lGLESv2 -o android/app/src/main/jniLibs/arm64-v8a/libplayforge_live238.so
"$TOOL/llvm-readelf" -h -l -d -Ws android/app/src/main/jniLibs/arm64-v8a/libplayforge_live238.so > "$RUNNER_TEMP/live238-elf.txt"
cat > "$RUNNER_TEMP/Full242Test.kt" <<'KT'
package com.playforge.playforge
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.nio.ByteBuffer
import java.security.MessageDigest
import java.util.zip.GZIPOutputStream
fun main() {
    for(full in listOf(false,true)) {
        val w=if(full) 1920 else 1280; val h=if(full) 1080 else 720
        val n=w*h
        val rgb=ByteArray(n*3){(it%251).toByte()}
        val hash=MessageDigest.getInstance("SHA-256").digest(rgb)
        val gz=ByteArrayOutputStream().also{b->GZIPOutputStream(b).use{it.write(rgb)}}.toByteArray()
        val packet=ByteBuffer.allocate(53+gz.size).putInt(0x50464844).put(1.toByte()).putShort(w.toShort()).putShort(h.toShort()).putInt(20).putInt(rgb.size).putInt(gz.size).put(hash).put(gz).array()
        fun read(b:ByteArray,i:Int,f:Boolean)=GameFrameWire221.read(ByteArrayInputStream(b),i,GameLimits221.EXTENDED,true,f)
        check(read(packet,20,full).rgb.contentEquals(rgb))
        check(runCatching{read(packet,20,!full)}.isFailure)
        val x=IntArray(25)
        x[0]=100;x[1]=7;x[2]=2;x[3]=24;x[4]=w;x[5]=h;x[11]=32;x[12]=w*4;x[14]=0xff0000;x[15]=0xff00;x[16]=0xff
        val raw=ByteBuffer.allocate(112+n*4).putInt(0x50465852).putInt(22).putInt(100+n*4)
        x.forEach{raw.putInt(it)}
        for(i in 0 until n) raw.put(rgb[i*3+2]).put(rgb[i*3+1]).put(rgb[i*3]).put(0.toByte())
        check(read(raw.array(),22,full).rgb.contentEquals(rgb))
        check(runCatching{read(raw.array(),22,!full)}.isFailure)
        check(runCatching{read(raw.array().copyOf(100),22,full)}.isFailure)
    }
    check(GameResources242.ramAt(2)==5120)
    check(GameResources242.requiredBytes(5120)==7168L*1048576L)
    println("PLAYFORGE_242_BOTH_RESOLUTIONS_WIRE_AND_MEMORY_OK")
}
KT
base=android/app/src/main/kotlin/com/playforge/playforge
kotlinc -jvm-target 1.8 "$base/GameSessionPolicy221.kt" "$base/GameFrameWire221.kt" "$base/GameRaw234.kt" "$base/GameResources242.kt" "$RUNNER_TEMP/Full242Test.kt" -include-runtime -d "$RUNNER_TEMP/full242.jar"
java -jar "$RUNNER_TEMP/full242.jar"
git diff --check

# 243: manually selected continuous fused Full HD; keep both verified older profiles.
python3 - <<'PY'
from pathlib import Path
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
def edit(p,a,b):
    s=p.read_text()
    assert s.count(a)==1,(str(p),a,s.count(a))
    p.write_text(s.replace(a,b))
p=root/"MainActivity.kt"
s=p.read_text()
a=s.index("    private val game242Bytes =")
b=s.index("    private fun encodeGame189Png(",a)
clone=s[a:b]
for old,new in [("game242","game243"),("Game242","Game243"),("GAME_242","GAME_243"),("Game 242","Game 243"),("gui242-fullhd-octa-bootstrap","gui243-continuous-fused-bootstrap"),("23798580L","23798568L"),("adfcc7ed903e4d824bb5066672be7eef431d9151cba3ccfda9c9518803429d29","60588c7fe3e40c1151bddca6411aaac14a344ac2e6cf4bfe162b16ca62d08f3b")]:
    assert old in clone,old
    clone=clone.replace(old,new)
p.write_text(s[:b]+clone+s[b:])
edit(p,"private val game242Request = 7239","private val game242Request = 7239\n    private val game243Request = 7240")
edit(p,"&& requestCode != game242Request) return","&& requestCode != game242Request && requestCode != game243Request) return")
edit(p,"game242Request -> importGame242(uri)","game242Request -> importGame242(uri)\n                    game243Request -> importGame243(uri)")
edit(p,'"importGame242", "inspectGameExe235"','"importGame242", "importGame243", "inspectGameExe235"')
edit(p,'if (call.method == "importGame242" ||','if (call.method == "importGame243" || call.method == "importGame242" ||')
edit(p,'"importGame242" -> game242Request','"importGame242" -> game242Request\n                            "importGame243" -> game243Request')
edit(p,'val fullOpt242 = if (virtio223) android.widget.CheckBox(this).apply {','''val fusedOpt243 = if (virtio223) android.widget.CheckBox(this).apply {
              text = "Continuous Fused RAW 243 — 1080p only; requires Bootstrap 243"
              isChecked = false
              setTextColor(android.graphics.Color.WHITE)
          } else null
          val fullOpt242 = if (virtio223) android.widget.CheckBox(this).apply {''')
edit(p,'addView(checkNotNull(fullOpt242))','addView(checkNotNull(fullOpt242))\n                              addView(checkNotNull(fusedOpt243))')
edit(p,'text = "Guest RAM — الذاكرة الافتراضية"','text = "Guest RAM — الذاكرة الافتراضية"; setTextColor(android.graphics.Color.WHITE)')
edit(p,'text = "Available RAM / الذاكرة المتاحة: " + info.availMem/1048576L + " MiB. Reserve 2048 MiB."','text = "Available RAM / الذاكرة المتاحة: " + info.availMem/1048576L + " MiB. Reserve 2048 MiB."\n                                  setTextColor(android.graphics.Color.WHITE)')
edit(p,'fullOpt242?.isChecked == true) else null','fullOpt242?.isChecked == true, fusedOpt243?.isChecked == true) else null')
edit(p,'val full242: Boolean = false) {','val full242: Boolean = false, val fused243: Boolean = false) {')
edit(p,'val full242 = live?.full242 == true','val full242 = live?.full242 == true\n              val fused243 = live?.fused243 == true\n              check(!fused243 || (virtio223 && raw234 && full242)) { "Continuous Fused RAW 243 requires RAW + Full HD + Bootstrap 243; no fallback" }')
edit(p,'val gameSource = if (full242) game242Source()','val gameSource = if (fused243) game243Source().also { verifyGame243Source(it) } else if (full242) game242Source()')
edit(p,'val gameBytes = if (full242) game242Bytes','val gameBytes = if (fused243) game243Bytes else if (full242) game242Bytes')
edit(p,'val gameSha = if (full242) game242Sha','val gameSha = if (fused243) game243Sha else if (full242) game242Sha')
edit(p,'live?.raw234 == true,live?.full242 == true)','live?.raw234 == true,live?.full242 == true,live?.fused243 == true)')
edit(p,'phases.add("PF241_FUSED_RAW_COMPARISON=" + (live?.raw234 == true))','phases.add("PF241_FUSED_RAW_COMPARISON=" + (live?.raw234 == true && live?.fused243 != true))\n    if (virtio223) phases.add("PF243_CONTINUOUS_FUSED=" + (live?.fused243 == true))')
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
a="onTap: _busy ? null : () => _x11('importGame242'),\n          )),"
edit(ui,a,a+"""
          Card(child: ListTile(
            title: Text(t('استيراد ملف الالتقاط المستمر 243', 'Import continuous fused 243 bootstrap')),
            subtitle: const Text('gui243-continuous-fused-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame243'),
          )),""")
p=root/"GameGuest228.kt"
edit(p,'full242:Boolean=false):String?','full242:Boolean=false, fused243:Boolean=false):String?')
edit(p,'val lines=report.lines()','''val lines=report.lines()
                  require(!fused243 || (mixed && full242))
                  val marker243="PF243_FUSED_ALL_RAW"
                  require(lines.count { it==marker243 } == (if(fused243) 1 else 0))
                  if(fused243) require(lines.indexOf(marker243)<lines.indexOf("PF214_INTERACTIVE_STREAM_COMPLETE"))''')
edit(p,'if(raw) { storage[i%2].add((t.last()-t.first())*10); snapshot[i%2].add((t[2]-t[0])*10) }','if(raw) { val path=if(fused243) 0 else i%2; storage[path].add((t.last()-t.first())*10); snapshot[path].add((t[2]-t[0])*10) }')
edit(p,'return@runCatching "PF241_GUEST_GZIP_INIT "','''if(fused243) {
                require(fallback==0 && storage[1].isEmpty() && storage[0].size==expected-2)
                return@runCatching "PF243_GUEST_GZIP_INIT "+stats(groups[0])+" fallback="+fallback+"\\nPF243_GUEST_FUSED_ALL "+stats(storage[0])+" pre_send_"+stats(snapshot[0])
            }
            return@runCatching "PF241_GUEST_GZIP_INIT "''')
PY
cat > "$RUNNER_TEMP/Fused243Test.kt" <<'KT'
package com.playforge.playforge
fun main() {
    val rows=(20..31).map { i ->
        val t=i*10
        if(i>=22) "PF228_GUEST_PROFILE $i 0 0 8297632 $t.00 $t.10 $t.20 $t.20 $t.20 $t.50"
        else "PF228_GUEST_PROFILE $i 3 3 180000 $t.00 $t.10 $t.20 $t.30 $t.40 $t.90"
    }
    val base=(listOf("PF214_INTERACTIVE_STREAM_COMPLETE","PF228_GUEST_PROFILE_BEGIN count=12")+rows+listOf("PF228_GUEST_PROFILE_END","PF223_PROFILE_COMPLETE")).joinToString("\n")
    val marked="PF243_FUSED_ALL_RAW\n"+base
    check(GameGuest228.parse(marked,12,true,true,true)?.contains("PF243_GUEST_FUSED_ALL frames=10")==true)
    check(GameGuest228.parse(marked,12,true,true,true)?.contains("PF241_GUEST_BASELINE")==false)
    check(GameGuest228.parse(marked,12,true,true)==null)
    check(GameGuest228.parse(base,12,true,true,true)==null)
    check(GameGuest228.parse(marked,12,true,false,true)==null)
    check(GameGuest228.parse("PF243_FUSED_ALL_RAW\n"+marked,12,true,true,true)==null)
    check(GameGuest228.parse(marked.replace("3 3 180000","3 6 180000"),12,true,true,true)==null)
    check(GameGuest228.parse(base,12,true,true)?.contains("PF241_GUEST_BASELINE frames=5")==true)
    println("PLAYFORGE_243_CONTINUOUS_PROFILE_OK")
}
KT
base=android/app/src/main/kotlin/com/playforge/playforge
kotlinc -jvm-target 1.8 "$base/GameGuest228.kt" "$RUNNER_TEMP/Fused243Test.kt" -include-runtime -d "$RUNNER_TEMP/fused243.jar"
java -jar "$RUNNER_TEMP/fused243.jar"
git diff --check

# 245 manual PFD4 profile, retaining earlier modes.
python3 - <<'PY'
from pathlib import Path
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
def edit(p,a,b):
    s=p.read_text()
    assert s.count(a)==1,(str(p),a,s.count(a))
    p.write_text(s.replace(a,b))
p=root/"MainActivity.kt"
s=p.read_text()
a=s.index("    private val game243Bytes =")
b=s.index("    private fun encodeGame189Png(",a)
clone=s[a:b]
for old,new in [("game243","game245"),("Game243","Game245"),("GAME_243","GAME_245"),("Game 243","Game 245"),("gui243-continuous-fused-bootstrap","gui245-persistent-delta-bootstrap"),("23798568L","23804285L"),("60588c7fe3e40c1151bddca6411aaac14a344ac2e6cf4bfe162b16ca62d08f3b","87e2196252e1867037ed1638eee55c14d1c3efd85654fb8101975aba64a2cd5b")]:
    assert old in clone,old
    clone=clone.replace(old,new)
p.write_text(s[:b]+clone+s[b:])
edit(p,"private val game243Request = 7240","private val game243Request = 7240\n    private val game245Request = 7241")
edit(p,"&& requestCode != game243Request) return","&& requestCode != game243Request && requestCode != game245Request) return")
edit(p,"game243Request -> importGame243(uri)","game243Request -> importGame243(uri)\n                    game245Request -> importGame245(uri)")
edit(p,'"importGame243", "inspectGameExe235"','"importGame243", "importGame245", "inspectGameExe235"')
edit(p,'if (call.method == "importGame243" ||','if (call.method == "importGame245" || call.method == "importGame243" ||')
edit(p,'"importGame243" -> game243Request','"importGame243" -> game243Request\n                            "importGame245" -> game245Request')
edit(p,'val fusedOpt243 = if (virtio223) android.widget.CheckBox(this).apply {','''val deltaOpt245 = if (virtio223) android.widget.CheckBox(this).apply {
              text = "Persistent Delta 245 — 1080p only; requires Bootstrap 245; disable Continuous 243"
              isChecked = false
              setTextColor(android.graphics.Color.WHITE)
          } else null
          val fusedOpt243 = if (virtio223) android.widget.CheckBox(this).apply {''')
edit(p,'addView(checkNotNull(fusedOpt243))','addView(checkNotNull(fusedOpt243))\n                              addView(checkNotNull(deltaOpt245))')
edit(p,'fusedOpt243?.isChecked == true) else null','fusedOpt243?.isChecked == true, deltaOpt245?.isChecked == true) else null')
edit(p,'val fused243: Boolean = false) {','val fused243: Boolean = false, val delta245: Boolean = false) {')
edit(p,'GameLimits221.EXTENDED else GameLimits221.SHORT, raw234, surface238, full242) {','GameLimits221.EXTENDED else GameLimits221.SHORT, raw234, surface238, full242, delta245) {')
edit(p,'val fused243 = live?.fused243 == true','''val fused243 = live?.fused243 == true
              val delta245 = live?.delta245 == true
              check(!delta245 || (virtio223 && raw234 && full242 && !fused243)) { "Persistent Delta requires Full HD + RAW + Bootstrap 245; disable Continuous 243; no fallback" }''')
edit(p,'val gameSource = if (fused243) game243Source()','val gameSource = if (delta245) game245Source().also { verifyGame245Source(it) } else if (fused243) game243Source()')
edit(p,'val gameBytes = if (fused243) game243Bytes','val gameBytes = if (delta245) game245Bytes else if (fused243) game243Bytes')
edit(p,'val gameSha = if (fused243) game243Sha','val gameSha = if (delta245) game245Sha else if (fused243) game243Sha')
edit(p,'"-initrd", ramdisk.absolutePath, "-append", "console=ttyS0 rdinit=/init panic=1",','"-initrd", ramdisk.absolutePath, "-append", (if(delta245) "console=ttyS0 rdinit=/init panic=1 loglevel=4" else "console=ttyS0 rdinit=/init panic=1"),')
edit(p,'live?.raw234 == true,live?.full242 == true,live?.fused243 == true)','live?.raw234 == true,live?.full242 == true,live?.fused243 == true,live?.delta245 == true)')
edit(p,'live?.raw234 == true && live?.fused243 != true','live?.raw234 == true && live?.fused243 != true && live?.delta245 != true')
edit(p,'phases.add("PF243_CONTINUOUS_FUSED=" + (live?.fused243 == true))','phases.add("PF243_CONTINUOUS_FUSED=" + (live?.fused243 == true))\n    if (virtio223) phases.add("PF245_PERSISTENT_DELTA=" + (live?.delta245 == true))')
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
a="onTap: _busy ? null : () => _x11('importGame243'),\n          )),"
edit(ui,a,a+"""
          Card(child: ListTile(
            title: Text(t('استيراد ملف النقل الجزئي 245', 'Import persistent delta 245 bootstrap')),
            subtitle: const Text('gui245-persistent-delta-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame245'),
          )),""")
p=root/"GameGuest228.kt"
edit(p,'fused243:Boolean=false):String?','fused243:Boolean=false, delta245:Boolean=false):String?')
edit(p,'require(!fused243 || (mixed && full242))','''require(!fused243 || (mixed && full242))
                  require(!delta245 || (mixed && full242 && !fused243))
                  val deltaMarker="PF245_PERSISTENT_DELTA"
                  val nativeMarker="PF245_NATIVE_SHA256_AND_PREVIOUS_RGB"
                  require(lines.count { it==deltaMarker } == (if(delta245) 1 else 0))
                  require(lines.count { it==nativeMarker } == (if(delta245) 1 else 0))
                  if(delta245) {
                      require(lines.indexOf(deltaMarker)<lines.indexOf(nativeMarker) && lines.indexOf(nativeMarker)<lines.indexOf("PF214_INTERACTIVE_STREAM_COMPLETE"))
                      require(lines.count{it=="PF244_SERIAL_KERNEL_WARNINGS_SEPARATED"}==1)
                      require(lines.count{it=="PF244_KERNEL_RING_SAVED"}==1)
                      require(lines.count{it in listOf("PF244_SERIAL_CONSOLE_LEVEL=1","PF244_SERIAL_CONSOLE_LEVEL=2","PF244_SERIAL_CONSOLE_LEVEL=3","PF244_SERIAL_CONSOLE_LEVEL=4")}==1)
                      require(lines.indexOf("PF244_SERIAL_KERNEL_WARNINGS_SEPARATED")<lines.indexOf(deltaMarker) && lines.indexOf("PF244_KERNEL_RING_SAVED")>lines.indexOf("PF223_PROFILE_COMPLETE"))
                  }''')
edit(p,'row[4].toInt() in 100..(if(full242) 9437184 else 4194304)','row[4].toInt() in (if(delta245) 0..6224880 else 100..(if(full242) 9437184 else 4194304))')
edit(p,'if(fused243) 0 else i%2','if(fused243 || delta245) 0 else i%2')
edit(p,'if(fused243) {\n                require(fallback==0','if(delta245) {\n                require(fallback==0 && storage[1].isEmpty() && storage[0].size==expected-2)\n                return@runCatching "PF245_GUEST_GZIP_INIT "+stats(groups[0])+" fallback="+fallback+"\\nPF245_GUEST_DELTA_ALL "+stats(storage[0])+" pre_send_"+stats(snapshot[0])\n            }\n            if(fused243) {\n                require(fallback==0')
p=root/"GameFrameWire221.kt"
edit(p,'full242: Boolean = false): Frame {','full242: Boolean = false, delta245: GameDelta245?=null): Frame {\n        require(delta245==null || (mixed && full242))')
edit(p,'if(mixed && expectedIndex>=22) return GameRaw234.read(data,expectedIndex,wireStart,full242)','if(delta245!=null && expectedIndex>=22) return delta245.read(data,expectedIndex,wireStart)\n        if(mixed && expectedIndex>=22) return GameRaw234.read(data,expectedIndex,wireStart,full242)')
p=root/"GameTransport221.kt"
edit(p,'private val full242:Boolean=false\n','private val full242:Boolean=false,\n    private val delta245:Boolean=false\n')
edit(p,'private val policy =','private val deltaDecoder245 = if(delta245) GameDelta245() else null\n    private val policy =')
edit(p,'GameFrameWire221.read(input, expected, limits, mixed,full242)','GameFrameWire221.read(input, expected, limits, mixed,full242,deltaDecoder245)')
edit(p,'frameOut.flush()\n        policy.frameReplyWritten','frameOut.flush()\n        if(deltaDecoder245!=null && frame.index>=22) deltaDecoder245.acknowledged(frame)\n        policy.frameReplyWritten')
p=root/"GameLocalSockets221.kt"
edit(p,'private val full242:Boolean\n','private val full242:Boolean,\n    private val delta245:Boolean\n')
edit(p,'{ abort() }, limits, mixed,full242)','{ abort() }, limits, mixed,full242,delta245)')
edit(p,'full242:Boolean=false): GameLocalSockets221','full242:Boolean=false,delta245:Boolean=false): GameLocalSockets221')
edit(p,'GameLocalSockets221(child,control,frames,foreground,limits,mixed,full242)','GameLocalSockets221(child,control,frames,foreground,limits,mixed,full242,delta245)')
p=root/"GameNativeSession221.kt"
edit(p,'private val full242:Boolean=false,','private val full242:Boolean=false,\n    private val delta245:Boolean=false,')
edit(p,'GameLocalSockets221.connect(process,workspace,::active,limits,mixed,full242)','GameLocalSockets221.connect(process,workspace,::active,limits,mixed,full242,delta245)')
edit(p,'GamePerf234(full242)','GamePerf234(full242,delta245)')
p=root/"GameRaw234.kt"
edit(p,'private val full242:Boolean=false) {','private val full242:Boolean=false,private val delta245:Boolean=false) {')
edit(p,'require(payload in if(raw) 100..(if(full242) 9437184 else 4194304) else 20..(if(full242) 1048576 else 262144))','require(payload in if(raw) (if(delta245) 0..6224880 else 100..(if(full242) 9437184 else 4194304)) else 20..(if(full242) 1048576 else 262144))')
edit(p,'"PF241_HOST_"+(if(i==0) "GZIP" else "RAW")','(if(delta245) "PF245_HOST_" else "PF241_HOST_")+(if(i==0) "GZIP" else if(delta245) "DELTA" else "RAW")')
(root/"GameDelta245.kt").write_text('''package com.playforge.playforge

import java.io.DataInputStream
import java.nio.ByteBuffer
import java.security.MessageDigest

/** Bounded PFD4 decoder. Previous frame advances only after presentation ACK. */
internal class GameDelta245 {
    private var base: GameFrameWire221.Frame?=null
    private var pending: GameFrameWire221.Frame?=null
    fun read(data:DataInputStream,index:Int,start:Long):GameFrameWire221.Frame {
        require(index in 22..159 && pending==null)
        val previous=base
        require(if(index==22) previous==null else previous?.index==index-1)
        val h=ByteArray(84)
        h[0]=data.readByte()
        val firstEnd=System.nanoTime()
        data.readFully(h,1,83)
        val b=ByteBuffer.wrap(h)
        require(b.int==0x50464434 && b.int==index)
        val baseIndex=b.int
        val length=b.int
        val count=b.int
        val baseHash=ByteArray(32);b.get(baseHash)
        val digest=ByteArray(32);b.get(digest)
        require(length in 0..CAP)
        if(index==22) {
            require(baseIndex==-1 && count==-1 && baseHash.all{it==0.toByte()} && length==RGB)
        } else {
            require(baseIndex==index-1 && count in 0..510 && baseHash.contentEquals(checkNotNull(previous?.rawDigest)))
        }
        val bytes=ByteArray(length);data.readFully(bytes)
        val wireEnd=System.nanoTime()
        val rgb=if(index==22) bytes else checkNotNull(previous).rgb.copyOf()
        if(index!=22) {
            val packet=ByteBuffer.wrap(bytes)
            var last=-1
            repeat(count) {
                require(packet.remaining()>=8)
                val x=packet.short.toInt() and 65535;val y=packet.short.toInt() and 65535
                val w=packet.short.toInt() and 65535;val hgt=packet.short.toInt() and 65535
                require(x<1920 && y<1080 && x%64==0 && y%64==0)
                require(w==minOf(64,1920-x) && hgt==minOf(64,1080-y))
                val tile=y/64*30+x/64
                require(tile>last);last=tile
                repeat(hgt) { j->
                    val n=w*3
                    require(packet.remaining()>=n)
                    packet.get(rgb,((y+j)*1920+x)*3,n)
                }
            }
            require(!packet.hasRemaining())
        }
        val colors=HashSet<Int>()
        for(o in rgb.indices step 3) {
            colors.add(((rgb[o].toInt() and 255) shl 16) or ((rgb[o+1].toInt() and 255) shl 8) or (rgb[o+2].toInt() and 255))
            if(colors.size>=32)break
        }
        require(colors.size>=32)
        val converted=System.nanoTime()
        require(MessageDigest.getInstance("SHA-256").digest(rgb).contentEquals(digest))
        val verified=System.nanoTime()
        return GameFrameWire221.Frame(index,rgb,wireEnd-start,converted-wireEnd,verified-converted,length,firstEnd-start,wireEnd-firstEnd,digest).also{pending=it}
    }
    fun acknowledged(frame:GameFrameWire221.Frame) {
        check(pending===frame)
        base=frame
        pending=null
    }
    companion object {
        private const val RGB=6220800
        private const val CAP=6224880
    }
}
''')
PY
cat > "$RUNNER_TEMP/Delta245Test.kt" <<'KT'
package com.playforge.playforge
import java.io.ByteArrayInputStream
import java.nio.ByteBuffer
import java.security.MessageDigest
fun main() {
    fun sha(b:ByteArray)=MessageDigest.getInstance("SHA-256").digest(b)
    val rgb=ByteArray(6220800){(it%251).toByte()}
    fun pack(i:Int,base:Int,count:Int,data:ByteArray,bh:ByteArray,dh:ByteArray)=ByteBuffer.allocate(84+data.size).putInt(0x50464434).putInt(i).putInt(base).putInt(data.size).putInt(count).put(bh).put(dh).put(data).array()
    val key=pack(22,-1,-1,rgb,ByteArray(32),sha(rgb))
    val p=ByteBuffer.allocate(8+64*56*3).putShort(1856.toShort()).putShort(1024.toShort()).putShort(64.toShort()).putShort(56.toShort()).put(ByteArray(64*56*3){17}).array()
    val changed=rgb.copyOf()
    repeat(56){j->changed.fill(17,((1024+j)*1920+1856)*3,((1024+j)*1920+1920)*3)}
    fun read(d:GameDelta245,b:ByteArray,i:Int)=GameFrameWire221.read(ByteArrayInputStream(b),i,GameLimits221.QUAD_COMPARE,true,true,d)
    val d=GameDelta245()
    val first=read(d,key,22)
    check(first.rgb.contentEquals(rgb))
    val valid=pack(23,22,1,p,sha(rgb),sha(changed))
    check(runCatching{read(d,valid,23)}.isFailure)
    d.acknowledged(first)
    fun bad(b:ByteArray)=check(runCatching{read(d,b,23)}.isFailure)
    bad(pack(23,22,1,p,ByteArray(32),sha(changed)))
    bad(pack(23,22,1,p,sha(rgb),ByteArray(32)))
    bad(pack(24,22,1,p,sha(rgb),sha(changed)))
    bad(valid.copyOf(valid.size-1))
    bad(pack(23,22,2,p+p,sha(rgb),sha(changed)))
    bad(pack(23,22,511,p,sha(rgb),sha(changed)))
    bad(pack(23,22,1,p.copyOf().also{it[0]=0xff.toByte()},sha(rgb),sha(changed)))
    bad(pack(23,22,0,p,sha(rgb),sha(changed)))
    val second=read(d,valid,23);check(second.rgb.contentEquals(changed))
    d.acknowledged(second)
    val third=read(d,pack(24,23,0,ByteArray(0),sha(changed),sha(changed)),24)
    check(third.rgb.contentEquals(changed));d.acknowledged(third)
    check(runCatching{GameFrameWire221.read(ByteArrayInputStream(key),22,GameLimits221.QUAD_COMPARE,true,true)}.isFailure)
    check(runCatching{read(GameDelta245(),key,23)}.isFailure)
    val rows=(20..31).map{i->
        val t=i*10
        val bytes=if(i==22) 6220800 else 0
        if(i>=22) "PF228_GUEST_PROFILE $i 0 0 $bytes $t.00 $t.10 $t.20 $t.20 $t.20 $t.50"
        else "PF228_GUEST_PROFILE $i 3 3 180000 $t.00 $t.10 $t.20 $t.30 $t.40 $t.90"
    }
    val log=(listOf("PF244_SERIAL_CONSOLE_LEVEL=4","PF244_SERIAL_KERNEL_WARNINGS_SEPARATED","PF245_PERSISTENT_DELTA","PF245_NATIVE_SHA256_AND_PREVIOUS_RGB","PF214_INTERACTIVE_STREAM_COMPLETE","PF228_GUEST_PROFILE_BEGIN count=12")+rows+listOf("PF228_GUEST_PROFILE_END","PF223_PROFILE_COMPLETE","PF244_KERNEL_RING_SAVED")).joinToString("\n")
    check(GameGuest228.parse(log,12,true,true,false,true)?.contains("PF245_GUEST_DELTA_ALL frames=10")==true)
    check(GameGuest228.parse(log,12,true,true,false,false)==null)
    check(GameGuest228.parse(log,12,true,true,true,true)==null)
    check(GameGuest228.parse(log.replace("PF245_NATIVE_SHA256_AND_PREVIOUS_RGB","missing"),12,true,true,false,true)==null)
    println("PLAYFORGE_245_DELTA_DECODER_AND_PROFILE_OK")
}
KT
base=android/app/src/main/kotlin/com/playforge/playforge
kotlinc -jvm-target 1.8 "$base/GameSessionPolicy221.kt" "$base/GameFrameWire221.kt" "$base/GameRaw234.kt" "$base/GameDelta245.kt" "$base/GameGuest228.kt" "$RUNNER_TEMP/Delta245Test.kt" -include-runtime -d "$RUNNER_TEMP/delta245.jar"
java -jar "$RUNNER_TEMP/delta245.jar"
git diff --check

# 246 independent manual optimized PFD4 mode. Same validated decoder as 245.
python3 - <<'PY'
from pathlib import Path
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
def edit(p,a,b):
    s=p.read_text()
    assert s.count(a)==1,(str(p),a,s.count(a))
    p.write_text(s.replace(a,b))
p=root/"MainActivity.kt"
s=p.read_text()
a=s.index("    private val game245Bytes =")
b=s.index("    private fun encodeGame189Png(",a)
clone=s[a:b]
for old,new in [("game245","game246"),("Game245","Game246"),("GAME_245","GAME_246"),("Game 245","Game 246"),("gui245-persistent-delta-bootstrap","gui246-optimized-delta-bootstrap"),("23804285L","23815461L"),("87e2196252e1867037ed1638eee55c14d1c3efd85654fb8101975aba64a2cd5b","1822195c47842043936a82a14af4866ee5c9a45d9730b4d942bb587385eef464")]:
    assert old in clone,old
    clone=clone.replace(old,new)
p.write_text(s[:b]+clone+s[b:])
edit(p,"private val game245Request = 7241","private val game245Request = 7241\n    private val game246Request = 7242")
edit(p,"&& requestCode != game245Request) return","&& requestCode != game245Request && requestCode != game246Request) return")
edit(p,"game245Request -> importGame245(uri)","game245Request -> importGame245(uri)\n                    game246Request -> importGame246(uri)")
edit(p,'"importGame245", "inspectGameExe235"','"importGame245", "importGame246", "inspectGameExe235"')
edit(p,'if (call.method == "importGame245" ||','if (call.method == "importGame246" || call.method == "importGame245" ||')
edit(p,'"importGame245" -> game245Request','"importGame245" -> game245Request\n                            "importGame246" -> game246Request')
edit(p,'val deltaOpt245 = if (virtio223) android.widget.CheckBox(this).apply {','''val optimizedOpt246 = if (virtio223) android.widget.CheckBox(this).apply {
              text = "Optimized Delta 246 — Full HD + RAW; disable 243 and 245; Bootstrap 246"
              isChecked = false
              setTextColor(android.graphics.Color.WHITE)
          } else null
          val deltaOpt245 = if (virtio223) android.widget.CheckBox(this).apply {''')
edit(p,'addView(checkNotNull(deltaOpt245))','addView(checkNotNull(deltaOpt245))\n                              addView(checkNotNull(optimizedOpt246))')
edit(p,'deltaOpt245?.isChecked == true) else null','deltaOpt245?.isChecked == true, optimizedOpt246?.isChecked == true) else null')
edit(p,'val delta245: Boolean = false) {','val delta245: Boolean = false, val optimized246: Boolean = false) {')
edit(p,'GameLimits221.EXTENDED else GameLimits221.SHORT, raw234, surface238, full242, delta245) {','GameLimits221.EXTENDED else GameLimits221.SHORT, raw234, surface238, full242, delta245 || optimized246) {')
edit(p,'val delta245 = live?.delta245 == true','''val optimized246 = live?.optimized246 == true
              check(!optimized246 || live?.delta245 != true) { "Select exactly one Delta profile, 245 or 246; no fallback" }
              val delta245 = live?.delta245 == true || optimized246''')
edit(p,'Persistent Delta requires Full HD + RAW + Bootstrap 245; disable Continuous 243; no fallback','Delta requires Full HD + RAW + selected Bootstrap 245/246; disable Continuous 243; no fallback')
edit(p,'val gameSource = if (delta245) game245Source()','val gameSource = if (optimized246) game246Source().also { verifyGame246Source(it) } else if (delta245) game245Source()')
edit(p,'val gameBytes = if (delta245) game245Bytes','val gameBytes = if (optimized246) game246Bytes else if (delta245) game245Bytes')
edit(p,'val gameSha = if (delta245) game245Sha','val gameSha = if (optimized246) game246Sha else if (delta245) game245Sha')
edit(p,'live?.raw234 == true,live?.full242 == true,live?.fused243 == true,live?.delta245 == true)','live?.raw234 == true,live?.full242 == true,live?.fused243 == true,(live?.delta245 == true || live?.optimized246 == true),live?.optimized246 == true)')
edit(p,'live?.raw234 == true && live?.fused243 != true && live?.delta245 != true','live?.raw234 == true && live?.fused243 != true && live?.delta245 != true && live?.optimized246 != true')
edit(p,'phases.add("PF245_PERSISTENT_DELTA=" + (live?.delta245 == true))','phases.add("PF245_PERSISTENT_DELTA=" + (live?.delta245 == true))\n    if (virtio223) phases.add("PF246_OPTIMIZED_DELTA=" + (live?.optimized246 == true))')
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
a="onTap: _busy ? null : () => _x11('importGame245'),\n          )),"
edit(ui,a,a+"""
          Card(child: ListTile(
            title: Text(t('استيراد ملف النقل المحسن 246', 'Import optimized delta 246 bootstrap')),
            subtitle: const Text('gui246-optimized-delta-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame246'),
          )),""")
p=root/"GameGuest228.kt"
edit(p,'delta245:Boolean=false):String?','delta245:Boolean=false, optimized246:Boolean=false):String?')
edit(p,'val deltaMarker="PF245_PERSISTENT_DELTA"\n                  val nativeMarker="PF245_NATIVE_SHA256_AND_PREVIOUS_RGB"','''require(!optimized246 || delta245)
                  val deltaMarker=if(optimized246) "PF246_OPTIMIZED_DELTA" else "PF245_PERSISTENT_DELTA"
                  val nativeMarker=if(optimized246) "PF246_UNROLLED_SHA256_AND_SSSE3_RGB" else "PF245_NATIVE_SHA256_AND_PREVIOUS_RGB"
                  val unusedDelta=if(optimized246) "PF245_PERSISTENT_DELTA" else "PF246_OPTIMIZED_DELTA"
                  val unusedNative=if(optimized246) "PF245_NATIVE_SHA256_AND_PREVIOUS_RGB" else "PF246_UNROLLED_SHA256_AND_SSSE3_RGB"
                  require(lines.none{it==unusedDelta || it==unusedNative})
                  require(optimized246 || lines.none{it.startsWith("PF246_STAGE") || it.startsWith("PF246_BENCH")})''')
edit(p,'return@runCatching "PF245_GUEST_GZIP_INIT "+stats(groups[0])+" fallback="+fallback+"\\nPF245_GUEST_DELTA_ALL "+stats(storage[0])+" pre_send_"+stats(snapshot[0])','''val prefix=if(optimized246) "PF246" else "PF245"
                val extra=if(optimized246) "\\n"+stage246(lines,expected-2) else ""
                return@runCatching prefix+"_GUEST_GZIP_INIT "+stats(groups[0])+" fallback="+fallback+"\\n"+prefix+"_GUEST_DELTA_ALL "+stats(storage[0])+" pre_send_"+stats(snapshot[0])+extra''')
edit(p,'    private val number=Regex("[0-9]{1,7}[.][0-9]{2}")','''    private val number=Regex("[0-9]{1,7}[.][0-9]{2}")
              private fun stage246(lines:List<String>,count:Int):String {
                  require(count in 10..138)
                  val start="PF246_STAGE_BEGIN count=$count"
                  val end="PF246_STAGE_END"
                  val a=lines.indexOf(start);val b=lines.indexOf(end)
                  require(lines.count{it.startsWith("PF246_STAGE_BEGIN")}==1 && lines.count{it==end}==1)
                  require(a>lines.indexOf("PF223_PROFILE_COMPLETE") && b-a==count+1)
                  require(lines.count{it.startsWith("PF246_STAGE ")}==count)
                  val samples=(0 until count).map{i->
                      val row=lines[a+1+i].split(" ")
                      require(row.size==8 && row[0]=="PF246_STAGE" && row[1]==(22+i).toString())
                      row.drop(2).map{v->require(v.matches(Regex("[0-9]{1,8}")));v.toLong().also{require(it in 0..30000000)}}
                  }
                  val c=lines.indexOf("PF246_BENCH_BEGIN");val d=lines.indexOf("PF246_BENCH_END")
                  require(lines.count{it=="PF246_BENCH_BEGIN"}==1 && lines.count{it=="PF246_BENCH_END"}==1)
                  require(c>b && d-c==5 && d<lines.indexOf("PF244_KERNEL_RING_SAVED"))
                  require(lines.count{it.startsWith("PF246_BENCH ")}==4)
                  val paired=(0..3).map{i->
                      val row=lines[c+1+i].split(" ")
                      require(row.size==8 && row[0]=="PF246_BENCH" && row[1]==listOf(20,24,28,31)[i].toString())
                      require(row[2]==(if(i%2==0) "old" else "new") && row[3]=="1")
                      row.drop(4).map{v->require(v.matches(Regex("[0-9]{1,8}")));v.toLong().also{require(it in 1..30000000)}}
                  }
                  fun med(v:List<Long>):Long {val s=v.sorted();return (s[(s.size-1)/2]+s[s.size/2])/2}
                  val names=listOf("rgb","sha256","tiles","capture","save","wire_ack")
                  val names2=listOf("old_rgb","old_sha","new_rgb","new_sha")
                  return "PF246_GUEST_STAGE frames=$count"+names.indices.joinToString(""){j->" "+names[j]+"_median_us="+med(samples.map{it[j]})}+"\\nPF246_GUEST_PAIRED samples=4"+names2.indices.joinToString(""){j->" "+names2[j]+"_median_us="+med(paired.map{it[j]})}
              }''')
PY
cat > "$RUNNER_TEMP/Stage246Test.kt" <<'KT'
package com.playforge.playforge
fun main(){
    val rows=(20..31).map{i->
        val t=i*10
        val bytes=if(i==22) 6220800 else 0
        if(i>=22) "PF228_GUEST_PROFILE $i 0 0 $bytes $t.00 $t.10 $t.20 $t.20 $t.20 $t.50"
        else "PF228_GUEST_PROFILE $i 3 3 180000 $t.00 $t.10 $t.20 $t.30 $t.40 $t.90"
    }
    val stages=(22..31).map{"PF246_STAGE $it 1000 2000 3000 4000 5000 6000"}
    val bench=listOf(20,24,28,31).mapIndexed{i,v->"PF246_BENCH $v "+(if(i%2==0)"old" else "new")+" 1 100 200 50 100"}
    val all=listOf("PF244_SERIAL_CONSOLE_LEVEL=4","PF244_SERIAL_KERNEL_WARNINGS_SEPARATED","PF246_OPTIMIZED_DELTA","PF246_UNROLLED_SHA256_AND_SSSE3_RGB","PF214_INTERACTIVE_STREAM_COMPLETE","PF228_GUEST_PROFILE_BEGIN count=12")+rows+listOf("PF228_GUEST_PROFILE_END","PF223_PROFILE_COMPLETE","PF246_STAGE_BEGIN count=10")+stages+listOf("PF246_STAGE_END","PF246_BENCH_BEGIN")+bench+listOf("PF246_BENCH_END","PF244_KERNEL_RING_SAVED")
    fun parse(v:List<String>)=GameGuest228.parse(v.joinToString("\n"),12,true,true,false,true,true)
    val ok=checkNotNull(parse(all))
    check(ok.contains("PF246_GUEST_DELTA_ALL frames=10") && ok.contains("PF246_GUEST_STAGE frames=10") && ok.contains("save_median_us=5000") && ok.contains("new_sha_median_us=100"))
    check(parse(all+stages[0])==null)
    check(parse(all-stages[0])==null)
    check(parse(all.map{it.replace("PF246_STAGE 23 ","PF246_STAGE 22 ")})==null)
    check(parse(all.map{it.replace(" 5000 6000"," 30000001 6000")})==null)
    check(parse(all.map{it.replace("old 1 100","old 0 100")})==null)
    check(GameGuest228.parse(all.joinToString("\n"),12,true,true,false,true)==null)
    check(GameGuest228.parse(all.joinToString("\n"),12,true,true,false,false,true)==null)
    println("PLAYFORGE_246_STAGE_AND_PROFILE_OK")
}
KT
base=android/app/src/main/kotlin/com/playforge/playforge
kotlinc -jvm-target 1.8 "$base/GameGuest228.kt" "$RUNNER_TEMP/Stage246Test.kt" -include-runtime -d "$RUNNER_TEMP/stage246.jar"
java -jar "$RUNNER_TEMP/stage246.jar"
git diff --check

# 247 uses the same validated PFD4 decoder and the bounded existing Android session limit.
python3 - <<'PY'
from pathlib import Path
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
def edit(p,a,b):
    s=p.read_text()
    assert s.count(a)==1,(str(p),a,s.count(a))
    p.write_text(s.replace(a,b))
p=root/"MainActivity.kt"
s=p.read_text()
a=s.index("    private val game246Bytes =")
b=s.index("    private fun encodeGame189Png(",a)
clone=s[a:b]
for old,new in [("game246","game247"),("Game246","Game247"),("GAME_246","GAME_247"),("Game 246","Game 247"),("gui246-optimized-delta-bootstrap","gui247-async-evidence-bootstrap"),("23815461L","23877638L"),("1822195c47842043936a82a14af4866ee5c9a45d9730b4d942bb587385eef464","54ef242117a1250326e10f3491ab46f8ce985a9c281a6690fb503e8efcd769db")]:
    assert old in clone,old
    clone=clone.replace(old,new)
p.write_text(s[:b]+clone+s[b:])
edit(p,"private val game246Request = 7242","private val game246Request = 7242\n    private val game247Request = 7243")
edit(p,"&& requestCode != game246Request) return","&& requestCode != game246Request && requestCode != game247Request) return")
edit(p,"game246Request -> importGame246(uri)","game246Request -> importGame246(uri)\n                    game247Request -> importGame247(uri)")
edit(p,'"importGame246", "inspectGameExe235"','"importGame246", "importGame247", "inspectGameExe235"')
edit(p,'if (call.method == "importGame246" ||','if (call.method == "importGame247" || call.method == "importGame246" ||')
edit(p,'"importGame246" -> game246Request','"importGame246" -> game246Request\n                            "importGame247" -> game247Request')
edit(p,'val optimizedOpt246 = if (virtio223) android.widget.CheckBox(this).apply {','''val asyncOpt247 = if (virtio223) android.widget.CheckBox(this).apply {
              text = "Async Evidence 247 — Full HD + RAW; disable 243/245/246; Bootstrap 247"
              isChecked = false
              setTextColor(android.graphics.Color.WHITE)
          } else null
          val optimizedOpt246 = if (virtio223) android.widget.CheckBox(this).apply {''')
edit(p,'addView(checkNotNull(optimizedOpt246))','addView(checkNotNull(optimizedOpt246))\n                              addView(checkNotNull(asyncOpt247))')
edit(p,'optimizedOpt246?.isChecked == true) else null','optimizedOpt246?.isChecked == true, asyncOpt247?.isChecked == true) else null')
edit(p,'val optimized246: Boolean = false) {','val optimized246: Boolean = false, val async247: Boolean = false) {')
edit(p,'full242, delta245 || optimized246) {','full242, delta245 || optimized246 || async247) {')
edit(p,'val optimized246 = live?.optimized246 == true','''val async247 = live?.async247 == true
              check(!async247 || (live?.optimized246 != true && live?.delta245 != true)) { "Select exactly one Delta profile; no fallback" }
              val optimized246 = live?.optimized246 == true || async247''')
edit(p,'Delta requires Full HD + RAW + selected Bootstrap 245/246; disable Continuous 243; no fallback','Delta requires Full HD + RAW + selected Bootstrap 245/246/247; disable Continuous 243; no fallback')
edit(p,'val gameSource = if (optimized246) game246Source()','val gameSource = if (async247) game247Source().also { verifyGame247Source(it) } else if (optimized246) game246Source()')
edit(p,'val gameBytes = if (optimized246) game246Bytes','val gameBytes = if (async247) game247Bytes else if (optimized246) game246Bytes')
edit(p,'val gameSha = if (optimized246) game246Sha','val gameSha = if (async247) game247Sha else if (optimized246) game246Sha')
edit(p,'(live?.delta245 == true || live?.optimized246 == true),live?.optimized246 == true)','(live?.delta245 == true || live?.optimized246 == true || live?.async247 == true),(live?.optimized246 == true || live?.async247 == true),live?.async247 == true)')
edit(p,'live?.raw234 == true && live?.fused243 != true && live?.delta245 != true && live?.optimized246 != true','live?.raw234 == true && live?.fused243 != true && live?.delta245 != true && live?.optimized246 != true && live?.async247 != true')
edit(p,'phases.add("PF246_OPTIMIZED_DELTA=" + (live?.optimized246 == true))','phases.add("PF246_OPTIMIZED_DELTA=" + (live?.optimized246 == true))\n    if (virtio223) phases.add("PF247_ASYNC_EVIDENCE=" + (live?.async247 == true))')
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
a="onTap: _busy ? null : () => _x11('importGame246'),\n          )),"
edit(ui,a,a+"""
          Card(child: ListTile(
            title: Text(t('استيراد ملف الحفظ المتوازي 247', 'Import async evidence 247 bootstrap')),
            subtitle: const Text('gui247-async-evidence-bootstrap.cpio.gz'),
            onTap: _busy ? null : () => _x11('importGame247'),
          )),""")
p=root/"GameGuest228.kt"
edit(p,'optimized246:Boolean=false):String?','optimized246:Boolean=false, async247:Boolean=false):String?')
edit(p,'require(!optimized246 || delta245)','''require(!optimized246 || delta245)
                  require(!async247 || (optimized246 && delta245))
                  require(lines.count{it=="PF247_ASYNC_EVIDENCE"}==(if(async247) 1 else 0))
                  require(async247 || lines.none{it.startsWith("PF247_WRITER") || it.startsWith("PF247_EVIDENCE_SPACE")})
                  if(async247){
                      val capacity=lines.filter{it.startsWith("PF247_EVIDENCE_SPACE_OK ")}
                      require(capacity.size==1 && capacity[0].matches(Regex("PF247_EVIDENCE_SPACE_OK available_kib=[0-9]{1,12} max_interactive=268")))
                      require(capacity[0].split(" ")[1].substringAfter("=").toLong()>=293L*9216+131072)
                      require(lines.indexOf(capacity[0])<lines.indexOf("PF247_ASYNC_EVIDENCE"))
                      require(lines.none{it.startsWith("PF247_EVIDENCE_SPACE_INSUFFICIENT")})
                  }''')
edit(p,'val deltaMarker=if(optimized246) "PF246_OPTIMIZED_DELTA" else "PF245_PERSISTENT_DELTA"','val deltaMarker=if(async247) "PF247_ASYNC_EVIDENCE" else if(optimized246) "PF246_OPTIMIZED_DELTA" else "PF245_PERSISTENT_DELTA"')
edit(p,'require(lines.none{it==unusedDelta || it==unusedNative})','require(lines.none{it==unusedDelta || it==unusedNative || (async247 && it=="PF246_OPTIMIZED_DELTA")})')
edit(p,'val prefix=if(optimized246) "PF246" else "PF245"','val prefix=if(async247) "PF247" else if(optimized246) "PF246" else "PF245"')
edit(p,'val extra=if(optimized246) "\\n"+stage246(lines,expected-2) else ""','val extra=if(optimized246) "\\n"+stage246(lines,expected-2,async247) else ""')
edit(p,'private fun stage246(lines:List<String>,count:Int):String {','private fun stage246(lines:List<String>,count:Int,async247:Boolean=false):String {')
edit(p,'val names=listOf("rgb","sha256","tiles","capture","save","wire_ack")','val names=listOf("rgb","sha256","tiles","capture",if(async247) "queue" else "save","wire_ack")')
edit(p,'return "PF246_GUEST_STAGE frames=$count"+names.indices.joinToString(""){j->" "+names[j]+"_median_us="+med(samples.map{it[j]})}+"\\nPF246_GUEST_PAIRED samples=4"+names2.indices.joinToString(""){j->" "+names2[j]+"_median_us="+med(paired.map{it[j]})}','''val prefix=if(async247) "PF247" else "PF246"
                  val writer=if(async247){
                      val wa="PF247_WRITER_BEGIN count=$count";val wb="PF247_WRITER_END"
                      val u=lines.indexOf(wa);val v=lines.indexOf(wb)
                      require(lines.count{it.startsWith("PF247_WRITER_BEGIN")}==1 && lines.count{it==wb}==1)
                      require(u>b && v<c && v-u==count+2)
                      require(lines.count{it.startsWith("PF247_WRITER ")}==count+1)
                      val drain=lines[u+1].split(" ")
                      require(drain.size==3 && drain[0]=="PF247_WRITER" && drain[1]=="drain")
                      fun bounded(t:String):Long {require(t.matches(Regex("[0-9]{1,8}")));return t.toLong().also{require(it in 0..30000000)}}
                      val drainUs=bounded(drain[2])
                      val writes=(0 until count).map{i->
                          val row=lines[u+2+i].split(" ")
                          require(row.size==4 && row[0]=="PF247_WRITER" && row[1]==(22+i).toString())
                          val size=bounded(row[2]);require(size==8297632L)
                          size to bounded(row[3])
                      }
                      "\\nPF247_GUEST_WRITER frames=$count bytes="+writes.sumOf{it.first}+" write_median_us="+med(writes.map{it.second})+" drain_us="+drainUs
                  }else ""
                  return prefix+"_GUEST_STAGE frames=$count"+names.indices.joinToString(""){j->" "+names[j]+"_median_us="+med(samples.map{it[j]})}+"\\n"+prefix+"_GUEST_PAIRED samples=4"+names2.indices.joinToString(""){j->" "+names2[j]+"_median_us="+med(paired.map{it[j]})}+writer''')
PY
cat > "$RUNNER_TEMP/Writer247Test.kt" <<'KT'
package com.playforge.playforge
fun main(){
    val rows=(20..31).map{i->
        val t=i*10
        val bytes=if(i==22) 6220800 else 0
        if(i>=22) "PF228_GUEST_PROFILE $i 0 0 $bytes $t.00 $t.10 $t.20 $t.20 $t.20 $t.50"
        else "PF228_GUEST_PROFILE $i 3 3 180000 $t.00 $t.10 $t.20 $t.30 $t.40 $t.90"
    }
    val stages=(22..31).map{"PF246_STAGE $it 1000 2000 3000 4000 5000 6000"}
    val writes=(22..31).map{"PF247_WRITER $it 8297632 10000"}
    val bench=listOf(20,24,28,31).mapIndexed{i,v->"PF246_BENCH $v "+(if(i%2==0)"old" else "new")+" 1 100 200 50 100"}
    val all=listOf("PF244_SERIAL_CONSOLE_LEVEL=4","PF244_SERIAL_KERNEL_WARNINGS_SEPARATED","PF247_EVIDENCE_SPACE_OK available_kib=3000000 max_interactive=268","PF247_ASYNC_EVIDENCE","PF246_UNROLLED_SHA256_AND_SSSE3_RGB","PF214_INTERACTIVE_STREAM_COMPLETE","PF228_GUEST_PROFILE_BEGIN count=12")+rows+listOf("PF228_GUEST_PROFILE_END","PF223_PROFILE_COMPLETE","PF246_STAGE_BEGIN count=10")+stages+listOf("PF246_STAGE_END","PF247_WRITER_BEGIN count=10","PF247_WRITER drain 200")+writes+listOf("PF247_WRITER_END","PF246_BENCH_BEGIN")+bench+listOf("PF246_BENCH_END","PF244_KERNEL_RING_SAVED")
    fun parse(v:List<String>)=GameGuest228.parse(v.joinToString("\n"),12,true,true,false,true,true,true)
    val ok=checkNotNull(parse(all))
    check(ok.contains("PF247_GUEST_DELTA_ALL frames=10") && ok.contains("queue_median_us=5000") && ok.contains("PF247_GUEST_WRITER frames=10 bytes=82976320 write_median_us=10000 drain_us=200"))
    check(parse(all+writes[0])==null)
    check(parse(all-writes[0])==null)
    check(parse(all.map{it.replace("PF247_WRITER 23 ","PF247_WRITER 22 ")})==null)
    check(parse(all.map{it.replace("8297632 10000","8297631 10000")})==null)
    check(parse(all.map{it.replace("available_kib=3000000","available_kib=1")})==null)
    check(parse(all.map{it.replace("PF247_WRITER drain 200","PF247_WRITER drain 30000001")})==null)
    check(GameGuest228.parse(all.joinToString("\n"),12,true,true,false,true,true)==null)
    println("PLAYFORGE_247_WRITER_AND_PROFILE_OK")
}
KT
base=android/app/src/main/kotlin/com/playforge/playforge
kotlinc -jvm-target 1.8 "$base/GameGuest228.kt" "$RUNNER_TEMP/Writer247Test.kt" -include-runtime -d "$RUNNER_TEMP/writer247.jar"
java -jar "$RUNNER_TEMP/writer247.jar"

python3 - <<'PFSCROLL'
#!/usr/bin/env python3
"""Wrap the existing manual performance controls in one vertical scroll view.
Run after the verified 246/247 integration, before source validation and APK build.
No change to profile selections, defaults, engine or safety gates.
"""
from pathlib import Path
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
start='setView(android.widget.LinearLayout(this@MainActivity).apply {'
end='addView(checkNotNull(surfaceOpt238))\n                          })'
assert s.count(start)==1 and s.count(end)==1
a=s.index(start)
b=s.index(end,a)+len(end)
original=s[a:b]
assert 'addView(radio)' in original
assert 'addView(checkNotNull(optInRam242))' in original
for name in ('fullOpt242','fusedOpt243','deltaOpt245','optimizedOpt246','asyncOpt247','rawOpt234','surfaceOpt238'):
    assert original.count('addView(checkNotNull('+name+'))')==1,name
replacement=original.replace(start,'''setView(android.widget.ScrollView(this@MainActivity).apply {
                              isFillViewport = false
                              isVerticalScrollBarEnabled = true
                              isScrollbarFadingEnabled = false
                              isFocusableInTouchMode = true
                              addView(android.widget.LinearLayout(this@MainActivity).apply {''',1)
replacement=replacement.replace(end,'''addView(checkNotNull(surfaceOpt238))
                              }, android.widget.FrameLayout.LayoutParams(
                                  android.view.ViewGroup.LayoutParams.MATCH_PARENT,
                                  android.view.ViewGroup.LayoutParams.WRAP_CONTENT))
                          })''',1)
# Exact preservation of every existing option, order and state.
assert [x.strip() for x in original.splitlines() if 'addView(checkNotNull(' in x]==[x.strip() for x in replacement.splitlines() if 'addView(checkNotNull(' in x]
s=s[:a]+replacement+s[b:]
p.write_text(s)
print("PLAYFORGE_247_SCROLLABLE_PERFORMANCE_DIALOG_SOURCE_OK")

PFSCROLL
git diff --check
