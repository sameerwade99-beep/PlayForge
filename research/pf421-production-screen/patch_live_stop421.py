#!/usr/bin/env python3
"""Exact PF416 live-screen source patch, local draft only.
Pass retained PF416 Kotlin source directory, test directory, and verified new
capsule size/hash; no build/commit performed here. Old non-live paths unchanged."""
import hashlib,pathlib,sys
root=pathlib.Path(sys.argv[1]);tests=pathlib.Path(sys.argv[2]);size=int(sys.argv[3]);sha=sys.argv[4];draft=pathlib.Path(__file__).resolve().parent
assert len(sys.argv)==5 and 0<size<=1024*1024 and len(sha)==64 and all(c in '0123456789abcdef' for c in sha)
assert (size,sha)!=(19062,"b97859c42335e54fefb5e6ac97e76adc662273ae0a1cdd1e9317251fd15c3781"),"New exact capsule proof required"
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
def edit(n,pin,fn):
    p=root/n;s=p.read_text()
    assert hashlib.sha256(s.encode()).hexdigest()==pin,(n,hashlib.sha256(s.encode()).hexdigest())
    p.write_text(fn(s))
def selected(s):
    s=one(s,'        val signal=android.os.CancellationSignal()','        val signal=android.os.CancellationSignal()\n        val stop421=if(liveScreen416)LiveStop421() else null')
    s=one(s,'                    stop()\n                    d.setMessage','                    stop(LiveStopCause421.USER_PREFLIGHT)\n                    d.setMessage')
    s=one(s,'        fun stop(){\n            live.stop(live.token)','        fun stop(){stop(LiveStopCause421.UNSPECIFIED)}\n        fun stop(cause:LiveStopCause421){\n            stop421?.request(cause)\n            live.stop(live.token)')
    s=one(s,'        fun check(){\n            check(!live.stopRequested','        fun check(){\n            stop421?.check()\n            check(!live.stopRequested')
    s=one(s,'                it["phases"]="PF395_EXPLICIT_SELECTED_DESKTOP_OFFLINE_NO_GAME_CERTIFICATION\\n"+h+"\\n"+(result["phases"]?:"")','''                it["phases"]="PF395_EXPLICIT_SELECTED_DESKTOP_OFFLINE_NO_GAME_CERTIFICATION\\n"+h+"\\n"+(result["phases"]?:"")
                stop421?.let{ledger->
                    val complete=result["status"]=="library_session_complete"
                    val snap=ledger.snapshot()
                    it["phases"]=it["phases"].toString()+"\\n"+snap.phase(complete)
                    if(!complete&&snap.label(false)=="USER_STOP_SESSION_INCOMPLETE")
                        it["reason"]="Stopped by user; session incomplete, no clean guest exit verified / أوقف المستخدم الجلسة، لم يتم التحقق من خروج الضيف"
                }''')
    s=one(s,'        fun failure(e:Exception):Map<String,Any>{\n            val why=','''        fun failure(e:Exception):Map<String,Any>{
            stop421?.let{ledger->
                // SAF's cancellation exception is expected only when this
                // session's own CancelSignal has actually been cancelled.
                if(e is android.os.OperationCanceledException && signal.isCanceled) {
                    val cause=ledger.requested()
                    if(cause==null||!ledger.observed(cause))ledger.failure("OUTER",e)
                }else ledger.failure("OUTER",e)
            }
            val why=''')
    s=one(s,'fun stopActiveOnBackground(){state.get()?.stop()}','fun stopActiveOnBackground(){state.get()?.stop(LiveStopCause421.BACKGROUND)}')
    return s
def screen(s):
    s=one(s,'private val stopSession:()->Unit','private val stopSession:(LiveStopCause421)->Unit')
    s=one(s,'        stopSession()\n    }','        stopSession(LiveStopCause421.USER_LIVE_BUTTON)\n    }')
    old='if(!closingUi.get()&&!closed.get())stopSession()'
    assert s.count(old)==2
    s=s.replace(old,'if(!closingUi.get()&&!closed.get())stopSession(LiveStopCause421.SURFACE_LOST)',1)
    s=one(s,old,'if(!closingUi.get()&&!closed.get())stopSession(LiveStopCause421.DIALOG_DISMISSED)')
    s=one(s,'stop:()->Unit,guard:()->Unit','stop:(LiveStopCause421)->Unit,guard:()->Unit')
    s=one(s,'        serial.verify(raw,verified.get(),taps.get())','        serial.verify(raw,verified.get(),taps.get())\n        ProductionScreen421.verify(raw,verified.get())')
    return s
def fixed(s):
    s=one(s,'        var screen416:LiveScreen416?=null','        var screen416:LiveScreen416?=null\n        var stop421:LiveStop421?=null\n        var workspaceRemoval421="NOT_CREATED"')
    s=one(s,'            val screenMode416=selected395?.liveScreen416==true','            val screenMode416=selected395?.liveScreen416==true\n            stop421=selected395?.stop421')
    s=one(s,'            val capsulePin416=if(screenMode416)FixedProfile309.Pin(19062L,"b97859c42335e54fefb5e6ac97e76adc662273ae0a1cdd1e9317251fd15c3781") else null','''            val capsulePin416=if(screenMode416)FixedProfile309.Pin(19062L,"b97859c42335e54fefb5e6ac97e76adc662273ae0a1cdd1e9317251fd15c3781") else null
            val productionPin421=if(screenMode416)FixedProfile309.Pin(%sL,"%s") else null'''%(size,sha))
    s=one(s,'+ (capsulePin416?.bytes?:0L) +','+ (capsulePin416?.bytes?:0L) + (productionPin421?.bytes?:0L) +')
    s=one(s,'            val preparedDir: File','''            val production421=if(productionPin421!=null)File(dir,"production421.bin").also{
                stageAsset("library421/production-screen-delta.bin",it,productionPin421,deadline)
                phases.add("PF421_ANDROID_EXACT_ADDITIVE_PRODUCTION_CAPSULE_OK")
            } else null
            val preparedDir: File''')
    s=one(s,'                if(capsule416!=null)capsule416.inputStream().use { verify(it,checkNotNull(capsulePin416),deadline,out) }\n                out.write(actual)','''                out.write(actual)
                if(capsule416!=null)capsule416.inputStream().use { verify(it,checkNotNull(capsulePin416),deadline,out) }
                if(production421!=null)production421.inputStream().use { verify(it,checkNotNull(productionPin421),deadline,out) }''')
    s=one(s,'            if(capsule416!=null)verifyFile(capsule416,checkNotNull(capsulePin416),finalDeadline)','''            if(capsule416!=null)verifyFile(capsule416,checkNotNull(capsulePin416),finalDeadline)
            if(production421!=null)verifyFile(production421,checkNotNull(productionPin421),finalDeadline)''')
    s=one(s,'LiveScreen416.prepare(activity,dir,{selected.stop()})','LiveScreen416.prepare(activity,dir,{cause->selected.stop(cause)})')
    s=one(s,'                    } catch (_: Exception) {\n                        directError355.set(true)','                    } catch (e: Exception) {\n                        stop421?.failure("DIRECT_WORKER",e)\n                        directError355.set(true)')
    s=one(s,'catch(_:Exception){screenError416.set(true);if(process.isAlive)process.destroyForcibly()}','catch(e:Exception){stop421?.failure("SCREEN_WORKER",e);screenError416.set(true);if(process.isAlive)process.destroyForcibly()}')
    s=one(s,'                } catch (_: Exception) {\n                    failedRead.set(true)','                } catch (e: Exception) {\n                    stop421?.failure("OUTPUT_WORKER",e)\n                    failedRead.set(true)')
    # Recognize explicit typed stop after forced child exit before an ambiguous
    # generic reader/exit check. All independently recorded faults survive.
    s=one(s,'            synthetic390?.phase(SyntheticSession390.Phase.VERIFY)','            stop421?.check()\n            synthetic390?.phase(SyntheticSession390.Phase.VERIFY)')
    s=one(s,'        } catch (e: Exception) {\n            reason = e.message ?: e.javaClass.simpleName','        } catch (e: Exception) {\n            stop421?.failure("MAIN",e)\n            reason = e.message ?: e.javaClass.simpleName')
    s=one(s,'                val removed = runCatching { it.deleteRecursively() }.getOrDefault(false)\n                if (imported != null && !removed && it.exists())','''                val removed = runCatching { it.deleteRecursively() }.getOrDefault(false)
                if(stop421!=null)workspaceRemoval421=if(removed||!it.exists())"REMOVED_OR_ABSENT" else "DELETE_FAILED"
                if (imported != null && !removed && it.exists())''')
    s=one(s,'        val rawLog = if (reader?.isAlive == true) "" else output.toString("UTF-8")','''        stop421?.let{ledger->
            fun alive(t:Thread?)=if(t==null)"NOT_STARTED" else if(t.isAlive)"ALIVE" else "STOPPED"
            val childState=if(child==null)"NOT_STARTED" else if(child?.isAlive==true)"ALIVE" else "STOPPED"
            if(workspace!=null&&workspaceRemoval421=="NOT_CREATED")workspaceRemoval421="RETAINED"
            if(childState=="ALIVE"||screenReader416?.isAlive==true||directReader355?.isAlive==true||reader?.isAlive==true||workspaceRemoval421=="DELETE_FAILED"||workspaceRemoval421=="RETAINED")
                ledger.fault("CLEANUP","IncompleteTermination")
            phases.add("PF421_ANDROID_LIVE_TERMINATION_FACTS child="+childState+
                " screen_worker="+alive(screenReader416)+" direct_worker="+alive(directReader355)+
                " output_worker="+alive(reader)+" workspace="+workspaceRemoval421)
        }
        val rawLog = if (reader?.isAlive == true) "" else output.toString("UTF-8")''')
    return s
edit("SelectedDesktopSession395.kt","b6f096f4ab7b233a61299ac1a973b75e7a39e54eff906d9509f758b2e828c38c",selected)
edit("LiveScreen416.kt","be68faa4964865896d2d24b2c31bb60ed9188f06423bebd09e46603316ee7040",screen)
edit("FixedSession315.kt","8173781fef3f9d6b2c7de382dd7e92be905958db80346769cc4b09775e394764",fixed)
for name,target in [("LiveStop421.kt",root),("LiveStop421Test.kt",tests)]:
    p=target/name;assert not p.exists(),name;p.write_bytes((draft/name).read_bytes())
print("PF421_EXACT_PF416_LIVE_ONLY_CANCELLATION_PROVENANCE_AND_NEW_CAPSULE_OVERLAY")
