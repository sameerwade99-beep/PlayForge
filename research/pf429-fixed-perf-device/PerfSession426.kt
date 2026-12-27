package com.playforge.playforge

import android.app.Activity
import android.app.AlertDialog
import android.os.SystemClock
import java.util.concurrent.atomic.AtomicReference

/** App-owned, fixed diagnostic state only. Independent of user game library,
 * synthetic zero-read inventory and original live selected session. */
internal object PerfSession426 {
    private val state=AtomicReference<State?>(null)
    private val admission=PerfAdmission426()
    class State internal constructor(private val activity:Activity,val run:PerfAdmission426.Run){
        val ledger=LiveStop421()
        private val deadline=SystemClock.elapsedRealtime()+18L*60*1000
        private val prep=SystemClock.elapsedRealtime()+3L*60*1000
        private var dialog:AlertDialog?=null
        private val history=mutableListOf<String>()
        @Volatile private var boot=false
        fun check(){
            ledger.check()
            check(!activity.isFinishing&&!activity.isDestroyed&&SystemClock.elapsedRealtime()<deadline){"Fixed PERF diagnostic deadline/lifecycle"}
        }
        fun capDeadline(ms:Long)=minOf(deadline,SystemClock.elapsedRealtime()+ms)
        fun scanDeadline()=prep
        fun stop(cause:LiveStopCause421){ledger.request(cause)}
        fun phase(value:String){synchronized(history){history.add(value.take(32))};activity.runOnUiThread{dialog?.setMessage("Fixed app-owned PF417 only; no game/HDD access. "+value)}}
        fun show(){activity.runOnUiThread{
            if(state.get()!==this||activity.isFinishing||activity.isDestroyed)return@runOnUiThread
            val d=AlertDialog.Builder(activity).setTitle("PF426 fixed fixture • "+run.name).setMessage("No game/HDD access; experimental benchmark, no gameplay FPS.")
                .setCancelable(false).setNegativeButton("Stop / إيقاف",null).create()
            dialog=d;d.show();d.getButton(AlertDialog.BUTTON_NEGATIVE).setOnClickListener{stop(LiveStopCause421.USER_PREFLIGHT);d.getButton(AlertDialog.BUTTON_NEGATIVE).isEnabled=false}
        }}
        fun enterBoot(){check();boot=true;phase("BOOT");hide()}
        fun hide(){activity.runOnUiThread{dialog?.dismiss();dialog=null}}
        fun report(r:Map<String,Any>):Map<String,Any>{
            val complete=r["status"]=="library_session_complete"
            val snap=ledger.snapshot()
            val h=synchronized(history){history.joinToString(" ")}
            return r.toMutableMap().also{it["phases"]="PF426_FIXED_APP_OWNED_ONLY_NO_SAF_OR_HDD run="+run.name+" stages="+h+"\n"+(r["phases"]?:"")+"\nPF426_FIXED_TERMINATION complete="+complete+" fault="+(snap.fault?:"NONE")+" no_game_fps_claim=1"}
        }
    }
    fun canTime()=admission.canTime()
    fun begin(activity:Activity,run:PerfAdmission426.Run):State {
        check(state.get()==null&&SelectedDesktopSession395.active()==null&&SyntheticSession390.active()==null)
        admission.begin(run)
        val s=State(activity,run)
        if(!state.compareAndSet(null,s)){admission.abort(run);error("Fixed PERF session already running")}
        try{s.show();s.phase("ROOT");return s}catch(e:Exception){state.compareAndSet(s,null);admission.abort(run);s.hide();throw e}
    }
    fun stopActiveOnBackground(){state.get()?.stop(LiveStopCause421.BACKGROUND)}
    fun end(s:State,complete:Boolean){
        check(state.compareAndSet(s,null));s.hide()
        if(complete)admission.complete(s.run,s.run==PerfAdmission426.Run.CORRECTNESS_PFP2)
        else admission.abort(s.run)
    }
}
