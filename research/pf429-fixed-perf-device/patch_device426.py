#!/usr/bin/env python3
"""PF426 fixed-fixture-only additive route patch; production parser/display unchanged."""
import hashlib,pathlib,sys,subprocess
k,t,j=map(pathlib.Path,sys.argv[1:]);draft=pathlib.Path(__file__).resolve().parent
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def edit(n,pin,fn):
 p=k/n;b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==pin,n;p.write_text(fn(b.decode()))
def main(s):
 s=once(s,"::testAccelerated353, ::runDirectGame355)","::testAccelerated353, ::runDirectGame355, ::runPerfNoHash426)")
 s=once(s,"        SelectedDesktopSession395.stopActiveOnBackground()","        SelectedDesktopSession395.stopActiveOnBackground()\n        PerfSession426.stopActiveOnBackground()")
 s=once(s,"    private fun runDirectGame355(grant:",(draft/"runPerfNoHash426.txt").read_text()+"    private fun runDirectGame355(grant:")
 return s
def bridge(s):
 return once(s,"        private fun openManifest(cacheDir:File,manifest:DirectGameManifest355,","        fun preparePerf426(cacheDir:File,fixture:(String)->java.io.InputStream,cancel:()->Unit):AndroidDirectBridge355 = openManifest(cacheDir,PerfFixture426.manifest(fixture,cancel),cancel,false)\n        private fun openManifest(cacheDir:File,manifest:DirectGameManifest355,")
def library(s):
 s=once(s,"String, Boolean, Boolean, Boolean) -> Map<String, Any>) {","String, Boolean, Boolean, Boolean) -> Map<String, Any>, private val runPerfNoHash426:(PerfAdmission426.Run)->Map<String,Any>) {")
 s=once(s,"""                            .setNegativeButton("Cancel",null)
                            .setPositiveButton("Run VirGL")""","""                            .setNegativeButton("Cancel",null)
                            .apply{if(fixture)setNeutralButton("Fixed PERF test") { _,_ ->
                                accepted=true
                                val runs=if(PerfSession426.canTime())PerfAdmission426.Run.values().toList() else listOf(PerfAdmission426.Run.CORRECTNESS_PFP2)
                                android.app.AlertDialog.Builder(activity).setTitle("PF426 fixed benchmark only / اختبار أداء ثابت")
                                    .setItems(runs.map{when(it){
                                        PerfAdmission426.Run.CORRECTNESS_PFP2->"1. PFP2 correctness (NO frame integrity)"
                                        PerfAdmission426.Run.TIMING_PFS2->"2. PFS2 timing calibration (fixed fixture)"
                                        PerfAdmission426.Run.TIMING_PFP2->"3. PFP2 timing (NO frame integrity)"
                                    }}.toTypedArray()){_,i->work(result){runPerfNoHash426(runs[i])}}
                                    .setOnCancelListener{busy=false;result.success(mapOf("status" to "cancelled"))}.show()
                            }}
                            .setPositiveButton("Run VirGL")""")
 return s
def fixed(s):
 s=once(s,"private val desktop393:Boolean=false\n","private val desktop393:Boolean=false,\n    private val perf426:PerfSession426.State?=null\n")
 s=once(s,"        if(desktop393&&!graphicsDiagnostic360)SelectedDesktopSession395.require().check()","        if(perf426!=null)perf426.check() else if(desktop393&&!graphicsDiagnostic360)SelectedDesktopSession395.require().check()")
 s=once(s,"        var screen416:LiveScreen416?=null","        var screen416:LiveScreen416?=null\n        var perfScreen426:PerfScreen426?=null")
 s=once(s,"val selected395=if(desktop393&&!graphicsDiagnostic360)SelectedDesktopSession395.require() else null","val selected395=if(desktop393&&!graphicsDiagnostic360&&perf426==null)SelectedDesktopSession395.require() else null")
 s=once(s,"val screenMode416=selected395?.liveScreen416==true\n            stop421=selected395?.stop421","val screenMode416=selected395?.liveScreen416==true\n            val liveMode426=screenMode416||perf426!=null\n            val nohash426=perf426!=null&&perf426.run!=PerfAdmission426.Run.TIMING_PFS2\n            stop421=selected395?.stop421?:perf426?.ledger")
 s=once(s,"val capsulePin416=if(screenMode416)","val capsulePin416=if(liveMode426)")
 s=once(s,"val productionPin425=if(screenMode416)","val productionPin425=if(screenMode416||perf426?.run==PerfAdmission426.Run.TIMING_PFS2)")
 s=once(s," else null\n            synthetic390?.check()\n            if(zink389||desktop393)DesktopGameRoute395.requireSelection"," else null\n            val experimentPin426=if(nohash426)FixedProfile309.Pin(23218L,\"0c46804f26df21ca05550f6dbeba42dc3f237ce45f22e4d0642d049ef6d8ee08\") else null\n            synthetic390?.check()\n            if(perf426!=null){perf426.check();check(direct355!=null&&desktop393&&accelerated353&&!graphicsDiagnostic360&&!zink389&&!fixture353&&!screenMode416)}\n            else if(zink389||desktop393)DesktopGameRoute395.requireSelection")
 s=once(s,"+ (productionPin425?.bytes?:0L) +","+ (productionPin425?.bytes?:0L) + (experimentPin426?.bytes?:0L) +")
 s=once(s,"            val preparedDir: File","""            val experiment426=if(experimentPin426!=null)File(dir,"experiment426.bin").also{
                stageAsset("library426/experiment-screen-delta.bin",it,experimentPin426,deadline)
                phases.add("PF426_ANDROID_EXACT_FIXED_EXPERIMENT_CAPSULE_OK_NO_FRAME_INTEGRITY")
            } else null
            val preparedDir: File""")
 s=once(s,"                if(production425!=null)production425.inputStream().use { verify(it,checkNotNull(productionPin425),deadline,out) }","                if(production425!=null)production425.inputStream().use { verify(it,checkNotNull(productionPin425),deadline,out) }\n                if(experiment426!=null)experiment426.inputStream().use { verify(it,checkNotNull(experimentPin426),deadline,out) }")
 s=once(s,".let{if(screenMode416)LiveScreen416.displayArgs(it) else it}",".let{if(liveMode426)LiveScreen416.displayArgs(it) else it}")
 s=once(s,"                DirectChild355.wrap(builder)","""                if(perf426!=null){
                    perf426.enterBoot()
                    val screen=PerfScreen426.prepare(activity,dir,perf426.run,{cause->perf426.stop(cause)}){checkDeadline(deadline)}
                    perfScreen426=screen
                    builder.command(builder.command().toList()+screen.qemuArgs())
                }
                DirectChild355.wrap(builder)""")
 s=s.replace("synthetic390?.capDeadline(SyntheticSession390.BOOT_MS) ?: selected395?.capDeadline(3600000L)","synthetic390?.capDeadline(SyntheticSession390.BOOT_MS) ?: perf426?.capDeadline(SyntheticSession390.BOOT_MS) ?: selected395?.capDeadline(3600000L)")
 s=once(s,"                phases.add(\"PF355_ANDROID_PRIVATE_DIRECT_TRANSPORT_STARTED\")","""                perfScreen426?.let{screen->
                    screenReader416=Thread {
                        try{screen.serve(pid,directDeadline355){checkDeadline(directDeadline355,1107296256L)}}
                        catch(e:Exception){stop421?.failure("SCREEN_WORKER",e);screenError416.set(true);if(process.isAlive)process.destroyForcibly()}
                    }.apply{isDaemon=true;start()}
                    phases.add("PF426_ANDROID_FIXED_PRIVATE_SCREEN_TRANSPORT_STARTED")
                }
                phases.add("PF355_ANDROID_PRIVATE_DIRECT_TRANSPORT_STARTED")""")
 s=once(s,"if (imported == null || screenMode416) null","if (imported == null || liveMode426) null")
 s=once(s,"if(screenMode416)4*MAX_OUTPUT else MAX_OUTPUT","if(liveMode426)4*MAX_OUTPUT else MAX_OUTPUT")
 s=once(s,"                                screen416?.observe(buf,n)","                                screen416?.observe(buf,n)\n                                perfScreen426?.observe(buf,n)")
 s=once(s,"            if(screenMode416){\n                screenReader416?.join","            if(liveMode426){\n                screenReader416?.join")
 s=once(s,"            val serial = if (imported == null) raw else LibraryOutput318.evidence(raw)","            if(perf426!=null){checkNotNull(perfScreen426).requireClean(raw);phases.add(\"PF426_ANDROID_FIXED_TRANSPORT_TERMINAL_OK_NO_GAME_CERTIFICATION\")}\n            val serial = if (imported == null) raw else LibraryOutput318.evidence(raw)")
 s=once(s,"            if(production425!=null)verifyFile(production425,checkNotNull(productionPin425),finalDeadline)","            if(production425!=null)verifyFile(production425,checkNotNull(productionPin425),finalDeadline)\n            if(experiment426!=null)verifyFile(experiment426,checkNotNull(experimentPin426),finalDeadline)")
 s=once(s,"                        if(screenMode416){\n                            DesktopGameRoute416.requireRoute","                        if(perf426!=null){DesktopGameRoute416.requireRoute(raw,serial);phases.add(\"PF426_ANDROID_FIXED_DESKTOP_ROUTE_OK_NO_GAME_CERTIFICATION\")}\n                        else if(screenMode416){\n                            DesktopGameRoute416.requireRoute")
 s=once(s,"            reader?.join(1000)","            perfScreen426?.let{\n                runCatching{it.close()}\n                screenReader416?.join(5000)\n                phases.add(it.summary())\n                if(screenReader416?.isAlive==true)phases.add(\"PF426_ANDROID_FIXED_SCREEN_WORKER_CLEANUP_INCOMPLETE\")\n            }\n            reader?.join(1000)")
 s=once(s,"        val rawLog = if (reader?.isAlive == true)","        if(perf426!=null&&stop421?.snapshot()?.fault!=null){ok=false;reason=\"Fixed diagnostic cleanup or transport incomplete\"}\n        val rawLog = if (reader?.isAlive == true)")
 return s
subprocess.run([sys.executable,"-B",str(draft/"generate_screen426.py"),str(k)],check=True)
edit("FixedSession315.kt","0aa8957650e96a9a48977f76a161409b031c6b5a85d4b04d25d5bdb535812e49",fixed)
edit("MainActivity.kt","f3ef747a3ae6cfe3f012a72ad295fd77850e120bdbedfbcad7f4b4a732db0201",main)
edit("GameLibrary301.kt","d2f7700a7ff5583ac34d119507a4a7c154a2c9c8347181efa7a6c480d0cbe467",library)
edit("AndroidDirectBridge355.kt","2b59d309593772cdf6e5e771a4237c0fb5931196b1d0efcc9c753695a514d167",bridge)
for n in ("PerfFixture426.kt","PerfAggregate426.kt","PerfCorrectness426.kt","PerfWire426.kt","PerfAdmission426.kt","PerfSession426.kt","PerfGuestEvidence426.kt"):
 put=k/n;assert not put.exists();put.write_bytes((draft/n).read_bytes())
for n in ("PerfFixture426Test.kt","PerfAggregate426Test.kt","PerfAdmission426Test.kt","PerfGuestEvidence426Test.kt"):
 put=t/n;assert not put.exists();put.write_bytes((draft/n).read_bytes())
p=j/"PerfReadTiming426.java";assert not p.exists();p.write_bytes((draft/p.name).read_bytes())
subprocess.run([sys.executable,"-B",str(draft/"generate_timed426.py"),str(j/"LiveDelta415.java"),str(j)],check=True)
print("PF426_EXACT_FIXED_ONLY_DIAGNOSTIC_SOURCE_OVERLAY")
