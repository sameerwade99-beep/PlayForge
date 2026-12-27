#!/usr/bin/env python3
import hashlib,pathlib,sys
app=pathlib.Path(sys.argv[1]);root=app/'android/app/src/main/kotlin/com/playforge/playforge'
if not root.is_dir(): root=app/'app/src/main/kotlin/com/playforge/playforge'
def edit(path,expected,repls):
 b=path.read_bytes();assert hashlib.sha256(b).hexdigest()==expected
 t=b.decode()
 for old,new in repls:
  assert t.count(old)==1,old
  t=t.replace(old,new,1)
 path.write_text(t)
main=root/'MainActivity.kt'
edit(main,'6cf57b646aa8773c8a8e3a1cb2a957776856f1f05bbdd67f45dd49a902bd11fb',[
 ('::runDirectGame355, ::runPerfNoHash426) }','::runDirectGame355, ::runPerfNoHash426, ::runMemoryPolicy444) }'),
 ('    private fun testAccelerated353(): Map<String, Any> {','''    private fun runMemoryPolicy444(): Map<String,Any> {
        check(wineCandidateBusy.compareAndSet(false,true)) { "Engine operation already running" }
        try {
            val foreground:()->Boolean={synchronized(linuxBootLock){linuxBootForeground}}
            val start:(ProcessBuilder)->Process={builder->synchronized(linuxBootLock){
                check(linuxBootForeground&&linuxBootProcess==null&&LibraryLive328.active()==null) { "Engine not available" }
                builder.start().also{linuxBootProcess=it}
            }}
            val release:(Process)->Unit={process->synchronized(linuxBootLock){
                if(linuxBootProcess===process)linuxBootProcess=null
                Unit
            }}
            return MemoryPolicy444.run(this,foreground,start,release)
        } finally { wineCandidateBusy.set(false) }
    }

    private fun testAccelerated353(): Map<String, Any> {''')
])
lib=root/'GameLibrary301.kt'
edit(lib,'d307c71037594229b77aa4272f05b70f0e98261894ab51896d9e3c777169638c',[
 ('private val runPerfNoHash426:(PerfAdmission426.Run)->Map<String,Any>) {','private val runPerfNoHash426:(PerfAdmission426.Run)->Map<String,Any>, private val runMemoryPolicy444:()->Map<String,Any>) {'),
 ('setNeutralButton("Fixed PERF test")','setNeutralButton("Fixed diagnostics / فحوصات ثابتة")'),
 ('.setTitle("PF426 fixed benchmark only / اختبار أداء ثابت")\n                                    .setItems(runs.map{when(it){','.setTitle("Fixed research diagnostics / فحوصات تجريبية ثابتة")\n                                    .setItems((runs.map{when(it){'),
 ('}}.toTypedArray()){_,i->work(result){runPerfNoHash426(runs[i])}}','}}+listOf("4. Android Memory Policy (synthetic only, no mapped-byte execution) / فحص الذاكرة فقط")).toTypedArray()){_,i->if(i==runs.size)workPolicy444(result) else work(result){runPerfNoHash426(runs[i])}}'),
 ('    private fun work(result: MethodChannel.Result, action: () -> Any?) {','''    // Native report because Flutter's existing library result is explicitly a Wine session.
    private fun workPolicy444(result: MethodChannel.Result) {
        busy=true
        Thread {
            val outcome=runCatching{runMemoryPolicy444()}
            activity.runOnUiThread {
                busy=false
                result.success(mapOf("status" to "cancelled"))
                if(activity.isFinishing||activity.isDestroyed)return@runOnUiThread
                val report=outcome.getOrNull()?.get("message")?.toString()?.take(10000)
                    ?: "Android Memory Policy — incomplete. No mapped-byte execution."
                val view=android.widget.TextView(activity).apply{
                    text=report
                    setTextIsSelectable(true)
                    setPadding(24,16,24,16)
                }
                val scroll=android.widget.ScrollView(activity).apply{addView(view)}
                android.app.AlertDialog.Builder(activity)
                    .setTitle("Android Memory Policy — research only / فحص الذاكرة")
                    .setView(scroll)
                    .setNegativeButton("Close",null)
                    .setPositiveButton("Copy report"){_,_->
                        val clipboard=activity.getSystemService(Activity.CLIPBOARD_SERVICE) as android.content.ClipboardManager
                        clipboard.setPrimaryClip(android.content.ClipData.newPlainText("PlayForge memory policy",report))
                    }.show()
            }
        }.start()
    }

    private fun work(result: MethodChannel.Result, action: () -> Any?) {''')
])
new=root/'MemoryPolicy444.kt';assert not new.exists()
new.write_bytes(pathlib.Path(__file__).with_name('MemoryPolicy444.kt').read_bytes())
