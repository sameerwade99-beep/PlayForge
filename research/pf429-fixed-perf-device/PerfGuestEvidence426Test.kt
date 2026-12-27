package com.playforge.playforge
import java.io.File
import org.junit.Assert.*
import org.junit.Test
class PerfGuestEvidence426Test {
    private fun raw(kind:String)=File(checkNotNull(System.getenv("PF426_HOST_PROOF_DIR")),"evidence-"+kind+"/guest.log").readText()
    @Test fun exactPfp2Correctness(){PerfGuestEvidence426.verify(raw("correctness"),PerfAggregate426.Mode.PFP2_NOHASH,303,10,264,29,40628352,1)}
    @Test fun exactTimingPfp2(){PerfGuestEvidence426.verify(raw("timing-pfp2"),PerfAggregate426.Mode.PFP2_NOHASH,313,10,269,34,40874192,1)}
    @Test fun exactTimingPfs2(){PerfGuestEvidence426.verify(raw("timing-pfs2"),PerfAggregate426.Mode.PFS2_CALIBRATION,146,7,110,29,24762080,1)}
    @Test fun rejectsCrossMode(){try{PerfGuestEvidence426.verify(raw("correctness"),PerfAggregate426.Mode.PFS2_CALIBRATION,303,10,264,29,40628352,1);fail("cross mode accepted")}catch(_:IllegalStateException){}}
    @Test fun rejectsMissingIsolation(){try{PerfGuestEvidence426.verify(raw("correctness").replace("PF418_WINE_UID_SHM_ATTACH_DENIED errno=13","PF418_WINE_UID_SHM_ATTACH_DENIED errno=0"),PerfAggregate426.Mode.PFP2_NOHASH,303,10,264,29,40628352,1);fail("unsafe isolation accepted")}catch(_:IllegalStateException){}}
}
