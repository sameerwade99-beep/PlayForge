package com.playforge.playforge
import org.junit.Assert.*
import org.junit.Test

class AdaptiveScreenEvidence435Test{
    private val names=listOf("flat_key","flat_dynamic","flat_static","tree_rebuild","tree_dynamic","tree_static")
    private val rgb=LiveFrame414.RGB_BYTES
    private val payload=rgb.toLong()+4L*12292
    private val counts=AdaptiveScreenEvidence435.Counts(1,2,1,1,1,1,payload)
    private fun report():String{
        val lines=mutableListOf(
            "PF418_SHM_READY version=1.2 size=3686400 mode=0600 owner=1001 marked=1",
            "PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK sha256="+"0".repeat(64),
            "PF435_PRODUCTION_PFA4_ADAPTIVE_FRAME_BOUND",
            "PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720",
            "PF418_WINE_UID_SHM_ATTACH_DENIED errno=13",
            "PF418_ROOT_LIVE_SEGMENT_PERMISSION_NEGATIVE_VERIFIED",
            "PF416_GUEST_SCREEN_PARENT_FDS_CLOSED",
            "PF435_SELECTED_WINEDEBUG_QUIET=-all",
            "PF416_SELECTED_WINE_EXEC_READY",
            "PF416_SELECTED_WINE_RETURNED",
            "PF435_MODE_COUNTS "+names.zip(counts.modes()).joinToString(" "){(n,v)->"$n=$v"}+" payload_bytes=$payload",
            "PF425_DIRTY_ROWS row0=0 row1_63=0 row64_127=4 row128_255=0 row256_511=0 row512_719=0"
        )
        for(n in listOf("capture","compare","hash","send","ack","pace")+names){
            val c=when(n){"pace"->6L;in names->counts.modes()[names.indexOf(n)];else->7L}
            lines.add("PF435_STAGE $n n=$c sum_ns=${c*10} min_ns=10 max_ns=10")
        }
        lines.addAll(listOf(
            "PF435_CAPTURE_PACING frames=7 min_start_gap_ns=50000000 backend=shm",
            "PF418_SHM_DETACHED_AND_REMOVED",
            "PF416_GUEST_SCREEN_STREAM_DONE frames=7 taps=1 stop=1 keys=1 deltas=6 payload_bytes=$payload",
            "PF418_ROOT_SHM_ID_GONE","PF416_GUEST_SCREEN_STREAM_CLEAN"))
        return lines.joinToString("\n")
    }
    @Test fun actualQualifiedHostTerminal435(){
        val dir=checkNotNull(System.getenv("PF435_HOST_PROOF_DIR"))
        val raw=java.io.File(dir,"guest.log").readText()
        AdaptiveScreenEvidence435.verify(raw,227,AdaptiveScreenEvidence435.Counts(34,12,36,5,57,83,98539008))
    }
    @Test fun exactAckedSixModesAndPayload(){
        val a=AdaptiveScreenEvidence435.AckCounts()
        a.accept(0,0,rgb);a.accept(1,1,12292);a.accept(1,1,12292);a.accept(1,0,0)
        a.accept(3,1,12292);a.accept(2,1,12292);a.accept(2,0,0)
        assertEquals(counts,a.snapshot());AdaptiveScreenEvidence435.verify(report(),7,a.snapshot())
    }
    @Test fun rejectAllTerminalMutations(){
        val r=report()
        for(x in listOf(
            r.replace("PF435_PRODUCTION_PFA4_ADAPTIVE_FRAME_BOUND","PF433_EXPERIMENT_ONLY_PFA4_ADAPTIVE_FRAME_BOUND"),
            r.replace("PF435_SELECTED_WINEDEBUG_QUIET=-all","PF435_SELECTED_WINEDEBUG_QUIET=+relay"),
            r+"\nPF432_FRAME_COST test",
            r+"\nPF435_PRODUCTION_PFA4_ADAPTIVE_FRAME_BOUND",
            r.replace("flat_dynamic=2","flat_dynamic=3"),
            r.replace("payload_bytes=$payload","payload_bytes=0"),
            r.replace("PF435_STAGE hash n=7 sum_ns=70","PF435_STAGE hash n=7 sum_ns=69"),
            r.replace("PF435_STAGE tree_rebuild n=1","PF435_STAGE tree_rebuild n=2"),
            r.replace("row64_127=4","row64_127=3"),
            r.replace("min_start_gap_ns=50000000","min_start_gap_ns=49999999"),
            r.replace("PF418_ROOT_SHM_ID_GONE","PF418_ROOT_SHM_ID_NOT_GONE"),
            r.replace("PF435_STAGE pace n=6","PF435_STAGE pace n=7")
        )) assertTrue(runCatching{AdaptiveScreenEvidence435.verify(x,7,counts)}.isFailure)
    }
    @Test fun rejectNonCanonicalAckClass(){
        val a=AdaptiveScreenEvidence435.AckCounts()
        for(v in listOf(intArrayOf(0,1,rgb),intArrayOf(1,0,1),intArrayOf(2,96,12292),intArrayOf(3,0,0),intArrayOf(3,17,12292),intArrayOf(4,1,1)))
            assertTrue(runCatching{a.accept(v[0],v[1],v[2])}.isFailure)
        assertEquals(0L,a.snapshot().modes().sum())
    }
}
