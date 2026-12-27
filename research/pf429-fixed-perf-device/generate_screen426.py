#!/usr/bin/env python3
"""Generate isolated fixed-fixture diagnostic screen and serial collector from exact PF425 sources."""
import hashlib,pathlib,sys,re
k=pathlib.Path(sys.argv[1])
def source(n,pin):
 p=k/n;b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==pin,n;return b.decode()
def one(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def put(n,t):
 p=k/n;assert not p.exists();p.write_text(t)
s=source("LiveScreenExit416.kt","ceaf2f4c728377d4e16febad092754b1038172ff758b3b3a06f8fe864fd11e03")
s=one(s,"internal class LiveScreenExit416 {","internal class PerfSerial426 {\n    private val selected=java.util.concurrent.atomic.AtomicBoolean(false)\n    fun selectedReady()=selected.get()")
s=one(s,"                if(s.startsWith(exitPrefix)){","                if(s==\"PF416_SELECTED_WINE_EXEC_READY\")check(selected.compareAndSet(false,true)){\"Duplicate fixed fixture ready marker\"}\n                if(s.startsWith(exitPrefix)){")
put("PerfSerial426.kt",s)
s=source("LiveScreen416.kt","d819a1bc52a47f4d0e62dba1042cb37efd7fc935b7f5b80082a47f46a7ab781b")
s=s.replace("LiveScreen416","PerfScreen426").replace("LiveDelta415","PerfWire426").replace("LiveScreenExit416()","PerfSerial426()").replace("verified","parsed").replace("Verified","Parsed")
s=one(s,"private val stopSession:(LiveStopCause421)->Unit","private val stopSession:(LiveStopCause421)->Unit,private val run,DIAG_PLACEHOLDER")
s=one(s,"private val run,DIAG_PLACEHOLDER","private val run:PerfAdmission426.Run")
s=one(s,"    private data class Tap(val seq:Long,val x:Int,val y:Int,val time:Long)","""    private val mode=if(run==PerfAdmission426.Run.TIMING_PFS2)PerfAggregate426.Mode.PFS2_CALIBRATION else PerfAggregate426.Mode.PFP2_NOHASH
    private val correctness=if(run==PerfAdmission426.Run.CORRECTNESS_PFP2)PerfCorrectness426() else null
    private val aggregate=if(correctness==null)PerfAggregate426(mode) else null
    private var finalReport=""
    private var keys=0L;private var dynamic=0L;private var zero=0L;private var payloadTotal=0L
    private var blue=0L;private var green=0L;private var tapped=false""")
s=one(s,"    private val pendingTap=AtomicReference<Tap?>(null)\n","")
s=s.replace("pendingTap.set(null);","").replace(";pendingTap.set(null)","").replace("        pendingTap.set(null)\n","")
a=s.index("                var pointer=-1");b=s.index("                root.addView(view,",a)
s=s[:a]+"                view.setOnTouchListener{_,_->true} // Fixed scripted TAP only; no user/game controls.\n"+s[b:]
s=one(s,"720p Live Screen • waiting for guest / بانتظار الشاشة","PF426 fixed benchmark only • "+'"+mode.name+"'+" / fixed experiment only")
s=one(s,"720p Live Screen • displayed updates: ","PF426 fixed benchmark • displayed updates: ")
s=s.replace("update.regionCount()","update.regions.size").replace("update.region(i)","update.regions[i]")
s=one(s,"val parser=PerfWire426()","val parser=PerfWire426(mode)")
s=one(s,"                    val readStart424=SystemClock.elapsedRealtimeNanos()","                    val readGuard:()->Unit={guard();if(correctness?.expireReadIfWaiting(System.nanoTime())==true)error(checkNotNull(checkNotNull(correctness).failure()))}")
s=one(s,"+(if(first)900000L else 15000L)),guard))","+(if(first)900000L else 15000L)),readGuard))")
s=one(s,"""                    if(!first){
                        readVerifyNs424.addAndGet(SystemClock.elapsedRealtimeNanos()-readStart424)
                        timedReads424.incrementAndGet()
                    }""","                    val returnedNs=System.nanoTime();val tag=frame.centerTag();val selectedReady=serial.selectedReady();val convertBefore=convertBitmapNs424.get();val canvasBefore=canvasNs424.get();val fallbackBefore=fallbackFull424.get();val pixelsBefore=convertedPixels424.get();val regionsBefore=bitmapRegions424.get()")
a=s.index("                    val tap=pendingTap.getAndSet(null)");b=s.index("                    if(exiting){",a)
s=s[:a]+"""                    val exiting=serial.exitCode()!=null
                    val activeGreen=tapped&&selectedReady&&tag==PerfWire426.GREEN
                    if(selectedReady&&tag==PerfWire426.BLUE&&!tapped)blue++
                    if(activeGreen)green++
                    val allowTap= !exiting&&!tapped&&selectedReady&&tag==PerfWire426.BLUE&&
                        (if(correctness!=null){!correctness.expireReadIfWaiting(System.nanoTime())&&correctness.permitFixedTap()}else blue>=3L)
                    val op=if(exiting)PerfWire426.STOP else if(allowTap)PerfWire426.TAP else PerfWire426.ACK
                    val ackGuard424:()->Unit={guard();requireEpoch424(epoch)}
                    ackGuard424()
                    val ackStart=System.nanoTime()
                    frame.respond(responseOutput(fd,minOf(bootDeadline,SystemClock.elapsedRealtime()+5000L),ackGuard424),op,
                        if(allowTap)640 else 0,if(allowTap)360 else 0)
                    val ackDone=System.nanoTime()
                    if(allowTap){tapped=true;taps.incrementAndGet();correctness?.noteFixedTapSent()}
                    val category=frame.category()
                    if(category==PerfAggregate426.Kind.KEY)keys++ else if(category==PerfAggregate426.Kind.DYNAMIC)dynamic++ else zero++
                    payloadTotal=Math.addExact(payloadTotal,frame.payload.toLong())
                    aggregate?.record(frame.sequence,category,frame.payload,frame.timing,returnedNs,ackStart,ackDone,activeGreen,convertBitmapNs424.get()-convertBefore,canvasNs424.get()-canvasBefore,fallbackFull424.get()-fallbackBefore,convertedPixels424.get()-pixelsBefore,bitmapRegions424.get()-regionsBefore)
                    if(correctness!=null){
                        val digest=if(correctness.needsObserver(frame.sequence,tag,selectedReady))frame.observerSha() else null
                        correctness.observeAfterResponse(frame.sequence,tag,selectedReady,returnedNs,ackDone,System.nanoTime(),digest)
                        correctness.failure()?.let{error(it)}
                    }
"""+s[b:]
a=s.index("    fun requireClean(raw:String){");b=s.index("    private fun finishUi()",a)
s=s[:a]+"""    fun requireClean(raw:String){
        check(peerOk.get()&&clean.get()&&stopSent.get()&&parsed.get()>0&&submitted.get()>0&&taps.get()==1L&&tapped&&blue>=3&&green>=5&&keys>0&&dynamic>0&&serial.exitCode()==0){"Fixed PERF diagnostic transport incomplete"}
        serial.verify(raw,parsed.get(),taps.get())
        PerfGuestEvidence426.verify(raw,mode,parsed.get(),keys,dynamic,zero,payloadTotal,taps.get())
        correctness?.requireComplete()
        finalReport=aggregate?.seal()?:checkNotNull(correctness).report()
    }
    fun summary():String="PF426_ANDROID_FIXED_SCREEN mode="+mode.name+" trial="+run.name+" stage="+stage.get()+" peer="+peerOk.get()+
        " parsed_frames="+parsed.get()+" surface_updates="+submitted.get()+" fixed_taps="+taps.get()+
        " stop="+stopSent.get()+" eof="+clean.get()+" no_game_fps_claim=1 no_frame_integrity="+(if(mode==PerfAggregate426.Mode.PFP2_NOHASH)1 else 0)+
        "\\n"+(if(finalReport.isNotEmpty())finalReport else correctness?.report()?:"PF426_TIMING_INCOMPLETE_NO_AGGREGATE")
"""+s[b:]
s=s.replace("s416.sock","s426.sock").replace("SystemClock.elapsedRealtimeNanos()","System.nanoTime()")
s=one(s,"fun prepare(activity:Activity,work:File,stop:(LiveStopCause421)->Unit,guard:()->Unit)","fun prepare(activity:Activity,work:File,run:PerfAdmission426.Run,stop:(LiveStopCause421)->Unit,guard:()->Unit)")
s=one(s,"PerfScreen426(activity,path,bind,listen,stop)","PerfScreen426(activity,path,bind,listen,stop,run)")
assert "pendingTap" not in s and "FrameInput" in s and "ProductionScreen425.verify" not in s and "frame.observerSha()" in s and "verified_frames" not in s
put("PerfScreen426.kt",s)
