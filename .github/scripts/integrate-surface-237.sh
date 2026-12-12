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


python3 - <<'PY'
from pathlib import Path
import os,json,hashlib,gzip,struct
work=Path(os.environ["RUNNER_TEMP"])
source=work/"runtime234"
out=Path("android/app/src/main/assets/diagnostic/surface237")
out.mkdir(parents=True,exist_ok=False)
rows=json.loads((source/"214-interactive-observation.json").read_text())
proof=json.loads((source/"214-interactive-stream-proof.json").read_text())
assert proof["width"]==1280 and proof["height"]==720 and proof["interactive_frames"]==60
assert [v["index"] for v in rows]==list(range(20,80))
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
