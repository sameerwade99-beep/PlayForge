package com.playforge.playforge

/** Process-only explicit fixed diagnostic admission. No disk preference,
 * no restored stale success, no gate satisfied by pre-TAP observations alone. */
internal class PerfAdmission426 {
    enum class Run { CORRECTNESS_PFP2,TIMING_PFS2,TIMING_PFP2 }
    private var admitted=false
    private var active:Run?=null
    @Synchronized fun begin(run:Run){
        check(active==null){"Fixed diagnostic already running"}
        if(run==Run.CORRECTNESS_PFP2)admitted=false
        else check(admitted){"Run fixed correctness diagnostic successfully first"}
        active=run
    }
    /** Only completed fixed-identity correctness route may set success;
     * caller must require actual terminal, source, transport/cleanup gates. */
    @Synchronized fun complete(run:Run,actualCorrectnessAdmission:Boolean){
        check(active==run){"Unexpected fixed diagnostic completion"}
        if(run==Run.CORRECTNESS_PFP2)admitted=actualCorrectnessAdmission
        else if(actualCorrectnessAdmission)error("Timing cannot authorize admission")
        active=null
    }
    @Synchronized fun abort(run:Run){check(active==run);if(run==Run.CORRECTNESS_PFP2)admitted=false;active=null}
    @Synchronized fun canTime()=admitted&&active==null
}
