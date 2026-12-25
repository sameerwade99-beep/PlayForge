package com.playforge.playforge

import android.app.Activity
import android.app.AlertDialog
import android.os.SystemClock
import java.util.concurrent.atomic.AtomicReference

/** The explicit real selected-folder desktop path has a cancellable preflight
 * UI. It does not claim synthetic source isolation or gameplay certification. */
internal object SelectedDesktopSession395 {
    private const val OVERALL_MS=2L*60*60*1000
    private const val PREP_MS=60L*60*1000
    enum class Phase(val label:String) {
        SCAN("Verify selected game folder on its original drive / فحص مجلد اللعبة في مكانه"),
        ROOT("Verify imported Wine root / التحقق من بيئة Wine"),
        CONTROL("Fingerprint read-only selected files; no full game copy / فحص بصمات الملفات دون نسخ"),
        MODULE("Verify installed PF394 desktop module and original signer"),
        STAGE("Prepare disposable Wine root and scratch storage"),
        BOOT("Starting offline Wine; waiting for verified guest images"),
        VERIFY("Verify session and immutable inputs"),
        CLEANUP("Clean private temporary session files"),
        COMPLETE("Session complete; no game compatibility certification"),
        FAILED("Session stopped or failed")
    }
    class State internal constructor(private val activity:Activity,val live:LibraryLive328) {
        private val deadline=SystemClock.elapsedRealtime()+OVERALL_MS
        private val prepDeadline=SystemClock.elapsedRealtime()+PREP_MS
        val signal=android.os.CancellationSignal()
        private val history=mutableListOf<Phase>()
        @Volatile private var current=Phase.SCAN
        private var dialog:AlertDialog?=null
        fun show(){
            activity.runOnUiThread {
                if(activity.isFinishing||activity.isDestroyed||active()!==this)return@runOnUiThread
                val d=AlertDialog.Builder(activity).setTitle("PlayForge • Direct desktop game")
                    .setMessage(current.label+"\n\nKeep the original drive connected. Offline experimental route.")
                    .setCancelable(false).setNegativeButton("Stop / إيقاف",null).create()
                dialog=d;d.show()
                d.getButton(AlertDialog.BUTTON_NEGATIVE).setOnClickListener {
                    stop()
                    d.setMessage("Stopping safely… / إيقاف آمن")
                    d.getButton(AlertDialog.BUTTON_NEGATIVE).isEnabled=false
                }
            }
        }
        fun phase(value:Phase){
            current=value
            synchronized(history){if(history.lastOrNull()!=value)history.add(value)}
            activity.runOnUiThread {
                if(active()!==this)return@runOnUiThread
                if(value==Phase.BOOT){dialog?.dismiss();dialog=null}
                else if(!activity.isFinishing&&!activity.isDestroyed&&!live.stopRequested)
                    dialog?.setMessage(value.label+"\n\nKeep the original drive connected. Offline experimental route.")
            }
        }
        fun stop(){
            live.stop(live.token)
            runCatching { signal.cancel() }
        }
        fun check(){
            check(!live.stopRequested&&!signal.isCanceled) {"Selected desktop session stopped by user"}
            check(!activity.isFinishing&&!activity.isDestroyed) {"Selected desktop session activity closed"}
            check(SystemClock.elapsedRealtime()<deadline) {"Selected desktop session overall timeout"}
            if(current.ordinal<Phase.BOOT.ordinal)
                check(SystemClock.elapsedRealtime()<prepDeadline) {"Selected desktop preflight timeout"}
        }
        fun capDeadline(ms:Long):Long=minOf(deadline,SystemClock.elapsedRealtime()+ms)
        fun report(result:Map<String,Any>):Map<String,Any>{
            val h=synchronized(history){history.joinToString("\n"){"PF395_SELECTED_PHASE_"+it.name}}
            return result.toMutableMap().also{
                it["phases"]="PF395_EXPLICIT_SELECTED_DESKTOP_OFFLINE_NO_GAME_CERTIFICATION\n"+h+"\n"+(result["phases"]?:"")
            }
        }
        fun failure(e:Exception):Map<String,Any>{
            val why=(e.message?:e.javaClass.simpleName).let{if(it.length>240||it.contains("/data/")||it.contains("/mnt/")||it.contains("content://"))e.javaClass.simpleName else it}
            return report(mapOf("status" to "library_session_incomplete","phases" to "PF395_SELECTED_PREFLIGHT_FAILED","reason" to why,
                "log" to "Selected game offline experimental route; no compatibility certification.\n"+why,"exitCode" to -1,
                "controlsVerified" to false,"graphicsVerified" to false,"rootSnapshots" to emptyList<Map<String,Any>>()))
        }
        internal fun dismiss(){activity.runOnUiThread{dialog?.dismiss();dialog=null}}
    }
    private val state=AtomicReference<State?>(null)
    fun active():State?=state.get()
    fun require():State=checkNotNull(state.get()){"Selected desktop session state unavailable"}
    fun stopActiveOnBackground(){state.get()?.stop()}
    fun begin(activity:Activity):State {
        check(state.get()==null&&SyntheticSession390.active()==null) {"Desktop session already active"}
        val live=LibraryLive328.attach()
        val s=State(activity,live)
        if(!state.compareAndSet(null,s)){LibraryLive328.detach(live);error("Desktop session already active")}
        try{s.phase(Phase.SCAN);s.show();return s}catch(e:Exception){state.compareAndSet(s,null);LibraryLive328.detach(live);s.dismiss();throw e}
    }
    fun end(s:State){
        check(state.compareAndSet(s,null)) {"Selected desktop session ownership changed"}
        LibraryLive328.detach(s.live);s.dismiss()
    }
}
