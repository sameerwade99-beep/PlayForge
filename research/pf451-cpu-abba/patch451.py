#!/usr/bin/env python3
import hashlib, pathlib, sys, shutil
k=pathlib.Path(sys.argv[1]); t=pathlib.Path(sys.argv[2]); here=pathlib.Path(__file__).parent
pins={
 "MainActivity.kt":"0e42b44afed3da7fcde69e7be50b82afa4c9802917f15fd4e218f68e8bb115eb",
 "GameLibrary301.kt":"513223e1e947af661d1a2b3f05c2e59ca6e7823bd1186849dc23dac7ebfb01d9",
 "FixedSession315.kt":"fc0ad61ab6a9b56e794e4fadf21fefe4fb735c935961f0fc3a76fc59147a2ef5",
 "AndroidDirectBridge355.kt":"2156aed14d8eb03ae394aebf70900b9aeeb09ea869720d3301a4109186403cf7"}
for name,sha in pins.items(): assert hashlib.sha256((k/name).read_bytes()).hexdigest()==sha,name
def rep(s,a,b):
    assert s.count(a)==1,(a[:80],s.count(a));return s.replace(a,b)
def edit(name,changes):
    p=k/name;s=p.read_text()
    for a,b in changes:s=rep(s,a,b)
    p.write_text(s)
edit("AndroidDirectBridge355.kt",[
 ("private val syntheticNoReads390:Boolean=false","private val syntheticNoReads390:Boolean=false,\n    val fixedCpu451:Boolean=false"),
 ("        private fun openManifest(cacheDir:File,manifest:DirectGameManifest355,cancel:()->Unit,synthetic:Boolean):AndroidDirectBridge355 {",
 """        fun prepareCpu451(cacheDir:File,fixture:()->java.io.InputStream,cancel:()->Unit):AndroidDirectBridge355 =
            openManifest(cacheDir,CpuAbba451.manifest(fixture,cancel),cancel,false,true)
        private fun openManifest(cacheDir:File,manifest:DirectGameManifest355,cancel:()->Unit,synthetic:Boolean,fixedCpu451:Boolean=false):AndroidDirectBridge355 {"""),
 ("AndroidDirectBridge355(table,work,socket,manifest,b,s,synthetic)","AndroidDirectBridge355(table,work,socket,manifest,b,s,synthetic,fixedCpu451)")])
edit("FixedSession315.kt",[
 ("private val perf426:PerfSession426.State?=null","private val perf426:PerfSession426.State?=null,\n    private val cpu451:CpuAbba451.Arm?=null"),
 ("private val cpu = 8", "private val cpu = cpu451?.cpu ?: 8"),
 ("var guestExit: Int? = null","var guestExit: Int? = null\n        var measurement451:CpuAbba451.Measurement?=null\n        var bootStart451=0L"),
 ("""            check((cpu == 4 && ram == 2048""","""            if(cpu451!=null)CpuAbba451.requireAdmission(cpu451,direct355?.fixedCpu451==true,optimized443,ram,scratchPin.bytes,renderThreads,LibraryCpu321.model(imported!=null),LibraryAccel331.mode(imported!=null))
            check((cpu451==null&&direct355?.fixedCpu451!=true)||(cpu451!=null&&direct355?.fixedCpu451==true))
            check((cpu == 4 && ram == 2048"""),
 ("cpu == DirectConfig355.CPU && ram == DirectConfig355.RAM","(cpu == DirectConfig355.CPU || cpu451?.cpu==cpu) && ram == DirectConfig355.RAM"),
 ("DirectConfig355.write(dataPin.bytes,dataPin.sha256,sums.readText(Charsets.UTF_8))","""val sumText=sums.readText(Charsets.UTF_8)
                val directConfig=DirectConfig355.write(dataPin.bytes,dataPin.sha256,sumText)
                if(cpu451==null)directConfig else CpuAbba451.config(cpu451,directConfig,dataPin.bytes,dataPin.sha256,sumText)"""),
 ("            val process = start(builder)","""            if(cpu451!=null){CpuAbba451.requireCommand(cpu451,builder.command().toList());bootStart451=SystemClock.elapsedRealtime()}
            val process = start(builder)"""),
 ("            stop421?.check()\n            synthetic390?.phase(SyntheticSession390.Phase.VERIFY)",
 """            val wall451=if(cpu451!=null)SystemClock.elapsedRealtime()-bootStart451 else 0L
            stop421?.check()
            synthetic390?.phase(SyntheticSession390.Phase.VERIFY)"""),
 ("            if (imported != null) phases.add(\"PF318_ANDROID_LIBRARY_OUTPUT_OK bytes=\" + LibraryOutput318.requireCapture(raw))",
 """            if (imported != null) phases.add("PF318_ANDROID_LIBRARY_OUTPUT_OK bytes=" + LibraryOutput318.requireCapture(raw))
            if(cpu451!=null){
                check(guestExit==0)
                check(raw.lines().count{it.removeSuffix("\\r")=="PF439_KEYBOARD_COUNTS keys=0 printable=0 backspace=0 enter=0 escape=0"}==1)
                val screen=checkNotNull(optimizedScreen443).summary()
                check(" requested_taps=0 " in screen)
                check("PF439_ANDROID_KEYBOARD_SENT_COUNTS keys=0 printable=0 backspace=0 enter=0 escape=0 " in screen)
                measurement451=CpuAbba451.measured(cpu451,raw,wall451)
            }"""),
 ("        val rawLog = if (reader?.isAlive == true)","""        if(cpu451!=null){
            if(ok&&measurement451!=null&&stop421?.snapshot()?.cause==null&&stop421?.snapshot()?.fault==null)phases.add(checkNotNull(measurement451).report())
            else {ok=false;measurement451=null;reason="PF451 diagnostic proof incomplete"}
        }
        val rawLog = if (reader?.isAlive == true)"""),
 ('else emptyMap<String,Any>())\n        return mapOf("status"','else emptyMap<String,Any>()) + (measurement451?.let{mapOf("cpu451Measurement" to it)}?:emptyMap<String,Any>())\n        return mapOf("status"')])
edit("GameLibrary301.kt",[
 ("private val runMemoryPolicy444:()->Map<String,Any>)","private val runMemoryPolicy444:()->Map<String,Any>, private val runCpuAbba451:()->String)"),
 ('"4. Android Memory Policy (synthetic only, no mapped-byte execution) / فحص الذاكرة فقط")).toTypedArray()){_,i->if(i==runs.size)workPolicy444(result) else work(result){runPerfNoHash426(runs[i])}}',
 '''"4. Android Memory Policy (synthetic only, no mapped-byte execution) / فحص الذاكرة فقط","5. PF451 CPU profile ABBA (8–4–4–8) / قياس المعالج فقط")).toTypedArray()){_,i->when(i){runs.size->workPolicy444(result);runs.size+1->confirmCpuAbba451(result);else->work(result){runPerfNoHash426(runs[i])}}}'''),
 ("    // Native report because Flutter's existing library result is explicitly a Wine session.",
 """    private fun confirmCpuAbba451(result:MethodChannel.Result) {
        android.app.AlertDialog.Builder(activity).setTitle("PF451 fixed CPU experiment / فحص المعالج")
            .setMessage("Four sequential fresh offline Wine boots: 8, 4, 4, 8 vCPU, exact fixed PF444. Keep the screen open; do not touch the guest or enter keys. Takes several minutes and uses temporary space. Stop ends the entire comparison. No user games, FPS claims, settings or persistent saves.")
            .setNegativeButton("Cancel"){_,_->busy=false;result.success(mapOf("status" to "cancelled"))}
            .setOnCancelListener{busy=false;result.success(mapOf("status" to "cancelled"))}
            .setPositiveButton("Run / تشغيل"){_,_->
                Thread{
                    val report=runCatching{runCpuAbba451()}.getOrElse{"PF451_INCOMPLETE "+it.javaClass.simpleName}
                    activity.runOnUiThread{
                        busy=false;result.success(mapOf("status" to "cancelled"))
                        if(activity.isFinishing||activity.isDestroyed)return@runOnUiThread
                        val view=android.widget.TextView(activity).apply{text=report;setTextIsSelectable(true);setPadding(24,16,24,16)}
                        val scroll=android.widget.ScrollView(activity).apply{addView(view)}
                        android.app.AlertDialog.Builder(activity).setTitle("PF451 CPU comparison — research only")
                            .setView(scroll).setNegativeButton("Close",null)
                            .setPositiveButton("Copy report"){_,_->
                                val clipboard=activity.getSystemService(Activity.CLIPBOARD_SERVICE) as android.content.ClipboardManager
                                clipboard.setPrimaryClip(android.content.ClipData.newPlainText("PlayForge PF451 CPU comparison",report))
                            }.show()
                    }
                }.start()
            }.show()
    }
    // Native report because Flutter's existing library result is explicitly a Wine session.""")])
edit("MainActivity.kt",[
 ("::runPerfNoHash426, ::runMemoryPolicy444)","::runPerfNoHash426, ::runMemoryPolicy444, ::runCpuAbba451)"),
 ("    private fun runDirectGame355(grant:",(here/"runCpuAbba451.txt").read_text()+"\n    private fun runDirectGame355(grant:")])
shutil.copyfile(here/"CpuAbba451.kt",k/"CpuAbba451.kt")
shutil.copyfile(here/"CpuAbba451Test.kt",t/"CpuAbba451Test.kt")
print("PF451_SOURCE_PATCH_EXACT_FOUR_FILES_AND_NEW_FIXED_DIAGNOSTIC")
