package com.playforge.playforge
import org.junit.Assert.*
import org.junit.Test
class PerfAdmission426Test {
    private fun rejected(f:()->Unit){try{f();fail("Unexpected admission")}catch(_:IllegalStateException){}}
    @Test fun timingRequiresCompletedCorrectness(){
        val a=PerfAdmission426();rejected{a.begin(PerfAdmission426.Run.TIMING_PFP2)}
        a.begin(PerfAdmission426.Run.CORRECTNESS_PFP2);assertFalse(a.canTime())
        a.complete(PerfAdmission426.Run.CORRECTNESS_PFP2,true);assertTrue(a.canTime())
        a.begin(PerfAdmission426.Run.TIMING_PFS2);assertFalse(a.canTime())
        a.complete(PerfAdmission426.Run.TIMING_PFS2,false);assertTrue(a.canTime())
    }
    @Test fun failedOrAbortedCorrectnessClears(){
        val a=PerfAdmission426();a.begin(PerfAdmission426.Run.CORRECTNESS_PFP2)
        a.complete(PerfAdmission426.Run.CORRECTNESS_PFP2,false);assertFalse(a.canTime())
        a.begin(PerfAdmission426.Run.CORRECTNESS_PFP2);a.abort(PerfAdmission426.Run.CORRECTNESS_PFP2)
        rejected{a.begin(PerfAdmission426.Run.TIMING_PFS2)}
    }
}
