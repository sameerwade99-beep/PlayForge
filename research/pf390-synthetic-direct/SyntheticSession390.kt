package com.playforge.playforge

import android.app.Activity
import android.app.AlertDialog
import android.os.SystemClock
import java.util.concurrent.atomic.AtomicReference

/** Only synthetic inventory attaches a real preview token before preflight.
 * Existing frame/command verification remains exactly LibraryLive328. No manufactured frames. */
internal object SyntheticSession390 {
    const val OVERALL_MS=18L*60*1000
    const val PREP_MS=3L*60*1000
    const val BOOT_MS=10L*60*1000
    enum class Phase(val label:String) {
        ROOT("Verify imported Wine root and guest (no game folder access)"),
        CONTROL("Prepare reviewed fixed synthetic fixture (no selected game bytes)"),
        MODULE("Verify installed PF388 graphics module, package signer and exact libraries"),
        STAGE("Prepare verified disposable Wine root and scratch storage"),
        BOOT("Start Wine synthetic Direct3D inventory; no gameplay image required"),
        VERIFY("Verify Wine matrix and immutable inputs"),
        CLEANUP("Clean temporary synthetic session files"),
        COMPLETE("Synthetic diagnostic complete"),
        FAILED("Synthetic diagnostic stopped or failed")
    }
    class State internal constructor(private val activity:Activity,val live:LibraryLive328) {
        private val deadline=SystemClock.elapsedRealtime()+OVERALL_MS
        private val history=mutableListOf<Phase>()
        @Volatile private var current=Phase.ROOT
        private var dialog:AlertDialog?=null
        fun show() {
            activity.runOnUiThread {
                if(activity.isFinishing||activity.isDestroyed||active()!==this)return@runOnUiThread
                val d=AlertDialog.Builder(activity).setTitle("PF390 • Synthetic Wine graphics inventory")
                    .setMessage(current.label+"\n\nأبق التطبيق مفتوحاً. لا يتم فحص اللعبة أو الهارد الخارجي.")
                    .setCancelable(false).setNegativeButton("Stop",null).create()
                dialog=d;d.show()
                d.getButton(AlertDialog.BUTTON_NEGATIVE).setOnClickListener {
                    live.stop(live.token)
                    d.setMessage("Stopping safely… / إيقاف آمن")
                    d.getButton(AlertDialog.BUTTON_NEGATIVE).isEnabled=false
                }
            }
        }
        fun phase(value:Phase) {
            current=value
            synchronized(history){if(history.lastOrNull()!=value)history.add(value)}
            activity.runOnUiThread {
                if(!activity.isFinishing&&!activity.isDestroyed&&active()===this&&!live.stopRequested)
                    dialog?.setMessage(value.label+"\n\nأبق التطبيق مفتوحاً. لا يتم فحص اللعبة أو الهارد الخارجي.")
            }
        }
        fun notice():String="PF390: "+current.label
        fun check() {
            check(!live.stopRequested) {"Synthetic inventory stopped by user"}
            check(!activity.isFinishing&&!activity.isDestroyed) {"Synthetic inventory activity closed"}
            check(SystemClock.elapsedRealtime()<deadline) {"Synthetic inventory overall timeout (18 minutes)"}
        }
        fun capDeadline(ms:Long):Long=minOf(deadline,SystemClock.elapsedRealtime()+ms)
        fun report(result:Map<String,Any>):Map<String,Any> {
            val h=synchronized(history){history.joinToString("\n"){ "PF390_PHASE_"+it.name }}
            return result.toMutableMap().also{
                it["phases"]="PF390_SYNTHETIC_APP_OWNED_SOURCE_NO_SAF_SCAN\n"+h+"\n"+(result["phases"]?: "")
            }
        }
        fun failure(e:Exception):Map<String,Any> {
            val why=(e.message?:e.javaClass.simpleName).let{if(it.length>240||it.contains("/data/")||it.contains("/mnt/")||it.contains("content://"))e.javaClass.simpleName else it}
            return report(mapOf("status" to "library_session_incomplete","phases" to "PF390_PREFLIGHT_FAILED","reason" to why,
                "log" to "Synthetic-only diagnostic; no selected game files accessed.\n"+why,"exitCode" to -1,
                "controlsVerified" to false,"graphicsVerified" to false,"rootSnapshots" to emptyList<Map<String,Any>>()))
        }
        internal fun dismiss(){activity.runOnUiThread{dialog?.dismiss();dialog=null}}
    }
    private val state=AtomicReference<State?>(null)
    fun active():State?=state.get()
    fun require():State=checkNotNull(state.get()){"Synthetic session state unavailable"}
    fun begin(activity:Activity):State {
        check(state.get()==null) {"Synthetic session already active"}
        val live=LibraryLive328.attach()
        val s=State(activity,live)
        if(!state.compareAndSet(null,s)){LibraryLive328.detach(live);error("Synthetic session already active")}
        try { s.phase(Phase.ROOT);s.show();return s } catch(e:Exception) { state.compareAndSet(s,null);LibraryLive328.detach(live);s.dismiss();throw e }
    }
    fun end(s:State) {
        check(state.compareAndSet(s,null)) {"Synthetic session ownership changed"}
        LibraryLive328.detach(s.live)
        s.dismiss()
    }
}
