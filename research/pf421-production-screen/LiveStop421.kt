package com.playforge.playforge

/** Local cancellation provenance only. Never authorizes success or cleanup. */
internal enum class LiveStopCause421(val explicitUser:Boolean) {
    USER_PREFLIGHT(true), USER_LIVE_BUTTON(true), BACKGROUND(false),
    SURFACE_LOST(false), DIALOG_DISMISSED(false), UNSPECIFIED(false)
}
internal class LiveStopRequested421(val cause421:LiveStopCause421):
    IllegalStateException("Selected live screen cancellation: "+cause421.name)

internal class LiveStop421 {
    private var first:LiveStopCause421?=null
    private var explicitUser=false
    private var observed=false
    private var firstFault:String?=null
    // Synchronized transitions establish one first request and independently
    // preserve real faults. Later button presses cannot erase earlier faults.
    @Synchronized fun request(cause:LiveStopCause421) {
        if(cause.explicitUser)explicitUser=true
        if(first==null)first=cause
    }
    @Synchronized fun requested():LiveStopCause421?=first
    fun check() { requested()?.let{throw LiveStopRequested421(it)} }
    @Synchronized fun observed(cause:LiveStopCause421):Boolean {
        if(first!=cause)return false
        observed=true;return true
    }
    fun failure(stage:String,e:Exception) {
        if(e is LiveStopRequested421&&observed(e.cause421))return
        fault(stage,e.javaClass.simpleName)
    }
    @Synchronized fun fault(stage:String,type:String) {
        // Only programmer-owned stages and short exception class names.
        require(stage.matches(Regex("[A-Z_]{1,32}")))
        val safe=type.takeIf{it.matches(Regex("[A-Za-z0-9_$]{1,64}"))}?:"Exception"
        if(firstFault==null)firstFault=stage+":"+safe
    }
    data class Snapshot(val cause:LiveStopCause421?,val userRequested:Boolean,
                        val cancellationObserved:Boolean,val fault:String?) {
        fun label(complete:Boolean):String=when {
            complete&&fault!=null->"VERIFIED_SESSION_WITH_TERMINATION_FAULT"
            complete->"NATURAL_VERIFIED_COMPLETION"
            fault!=null&&cause!=null->"STOP_REQUEST_WITH_FAILURE_OR_UNCLASSIFIED_IO"
            fault!=null->"FAILURE"
            cause?.explicitUser==true&&cancellationObserved->"USER_STOP_SESSION_INCOMPLETE"
            cause!=null&&cancellationObserved->"LIFECYCLE_STOP_SESSION_INCOMPLETE"
            cause!=null->"STOP_REQUEST_UNCONFIRMED_SESSION_INCOMPLETE"
            else->"SESSION_INCOMPLETE_UNCLASSIFIED"
        }
        fun phase(complete:Boolean):String=
            "PF421_ANDROID_LIVE_TERMINATION="+label(complete)+
            " first_request="+(cause?.name?:"NONE")+
            " explicit_user_request="+userRequested+
            " cancellation_observed="+cancellationObserved+
            " first_fault="+(fault?:"NONE")+" no_clean_exit_claim="+(!complete||fault!=null)
    }
    @Synchronized fun snapshot()=Snapshot(first,explicitUser,observed,firstFault)
}

/** Require the actual production reporter's security/cleanup markers in
 * addition to the existing PF416 natural-exit and frame/tap reconciliation. */
internal object ProductionScreen421 {
    fun verify(raw:String,frames:Long) {
        check(raw.length<=16*1024*1024&&frames in 1..1_000_000L)
        val lines=raw.lines().map{it.removeSuffix("\r")}
        fun one(prefix:String,pattern:Regex):Int {
            val p=lines.indices.filter{lines[it].startsWith(prefix)}
            check(p.size==1&&pattern.matches(lines[p.single()])){"Missing/invalid production screen proof"}
            return p.single()
        }
        fun exact(s:String)=one(s,Regex(Regex.escape(s)))
        val ready=one("PF418_SHM_READY ",Regex("PF418_SHM_READY version=[0-9]+[.][0-9]+ size=3686400 mode=0600 owner=1001 marked=1"))
        val dual=one("PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK ",Regex("PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK sha256=[0-9a-f]{64}"))
        val deny=exact("PF418_WINE_UID_SHM_ATTACH_DENIED errno=13")
        val root=exact("PF418_ROOT_LIVE_SEGMENT_PERMISSION_NEGATIVE_VERIFIED")
        val pacing=one("PF420_CAPTURE_PACING ",Regex("PF420_CAPTURE_PACING frames=[0-9]{1,7} min_start_gap_ns=[0-9]{1,19} backend=shm scalar_sha=1"))
        val m=checkNotNull(Regex("PF420_CAPTURE_PACING frames=([0-9]{1,7}) min_start_gap_ns=([0-9]{1,19}) backend=shm scalar_sha=1").matchEntire(lines[pacing]))
        check(m.groupValues[1].toLong()==frames)
        val gap=checkNotNull(m.groupValues[2].toLongOrNull())
        check(if(frames==1L)gap==0L else gap>=50_000_000L)
        val detached=exact("PF418_SHM_DETACHED_AND_REMOVED")
        val done=one("PF416_GUEST_SCREEN_STREAM_DONE ",Regex("PF416_GUEST_SCREEN_STREAM_DONE frames=[0-9]{1,7} taps=[0-9]{1,7} stop=1 keys=[0-9]{1,7} deltas=[0-9]{1,7} payload_bytes=[0-9]{1,13}"))
        val gone=exact("PF418_ROOT_SHM_ID_GONE")
        val clean=exact("PF416_GUEST_SCREEN_STREAM_CLEAN")
        check(listOf(ready,dual,deny,root,pacing,detached,done,gone,clean).zipWithNext().all{(a,b)->a<b})
    }
}
