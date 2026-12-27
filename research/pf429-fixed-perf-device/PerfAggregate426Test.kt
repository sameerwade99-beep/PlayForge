package com.playforge.playforge
import org.junit.Assert.*
import org.junit.Test

class PerfAggregate426Test {
    private fun time(checks:Int=0)=PerfReadTiming426.Snapshot(0L,10L,40L,10L,5L,5L,if(checks==1)10L else 0L,if(checks==1)10L else 20L,2,checks)
    private fun record(a:PerfAggregate426,seq:Long,kind:PerfAggregate426.Kind,payload:Int,checks:Int=0,active:Boolean=true){
        a.record(seq,kind,payload,time(checks),45L,80L,100L,active,3L,4L,0L,1L,1L)
    }
    private fun rejected(f:()->Unit){try{f();fail("Invalid timing accepted")}catch(_:IllegalStateException){}}
    @Test fun bootExcludedAndNoObserver(){
        val a=PerfAggregate426(PerfAggregate426.Mode.PFP2_NOHASH)
        record(a,1,PerfAggregate426.Kind.KEY,2764800);record(a,2,PerfAggregate426.Kind.DYNAMIC,12308);record(a,3,PerfAggregate426.Kind.STATIC,0)
        val s=a.seal();assertTrue(s.contains("parsed_acknowledged=3 measured_active_green=2 observer_calls=0"))
        assertTrue(s.contains("kind=KEY n=0 wire_payload_bytes=0"))
        assertTrue(s.contains("kind=DYNAMIC n=1 wire_payload_bytes=12308 wait_first_positive_sum_ns=10 transfer_subsequent_reads_sum_ns=5 reconstruct_sum_ns=5 sender_verify_n=0 sender_verify_sum_ns=0 parser_other_sum_ns=25 present_to_ack_sum_ns=55 ack_write_subset_sum_ns=20"))
    }
    @Test fun calibrationChecksOnlyKeyAndChanged(){
        val a=PerfAggregate426(PerfAggregate426.Mode.PFS2_CALIBRATION)
        record(a,1,PerfAggregate426.Kind.KEY,2764800,1);record(a,2,PerfAggregate426.Kind.DYNAMIC,12308,1);record(a,3,PerfAggregate426.Kind.KEY,2764800,1);record(a,4,PerfAggregate426.Kind.STATIC,0)
        assertEquals(2,a.seal().lines().count{it.contains("sender_verify_n=1 sender_verify_sum_ns=10")})
    }
    @Test fun rejectsHashClaimInNoHash(){val a=PerfAggregate426(PerfAggregate426.Mode.PFP2_NOHASH);rejected{record(a,1,PerfAggregate426.Kind.KEY,2764800,1)}}
    @Test fun rejectsOutOfOrder(){val a=PerfAggregate426(PerfAggregate426.Mode.PFP2_NOHASH);rejected{record(a,2,PerfAggregate426.Kind.KEY,2764800)}}
    @Test fun rejectsOverlappingTiming(){
        val a=PerfAggregate426(PerfAggregate426.Mode.PFP2_NOHASH)
        val malformed=PerfReadTiming426.Snapshot(0,10,40,10,5,5,0,30,1,0)
        rejected{a.record(1,PerfAggregate426.Kind.KEY,2764800,malformed,45,80,100,true,0,0,0,0,0)}
    }
    @Test fun correctnessOrdinaryAcksThenDistinct(){
        val c=PerfCorrectness426()
        for(i in 1L..3L){c.observeAfterResponse(i,PerfWire426.BLUE,true,i*100,i*100+1,i*100+2,ByteArray(32));assertFalse(c.permitFixedTap())}
        c.observeAfterResponse(4,PerfWire426.BLUE,true,400,401,402,ByteArray(32){1})
        assertTrue(c.permitFixedTap());c.noteFixedTapSent();assertFalse(c.permitFixedTap())
        for(i in 5L..9L)c.observeAfterResponse(i,PerfWire426.GREEN,true,i*100,i*100+1,i*100+2,ByteArray(32){i.toByte()})
        c.requireComplete();assertTrue(c.report().contains("first4=4 fixed_tap_sent=true"))
    }
    @Test fun correctnessTimeoutHasExactFailureAndLastHash(){
        val c=PerfCorrectness426();c.observeAfterResponse(1,PerfWire426.BLUE,true,100,101,102,ByteArray(32))
        assertTrue(c.expireReadIfWaiting(5_000_000_101L));assertFalse(c.permitFixedTap())
        assertTrue(c.report().contains("failure=NO_SECOND_FINGERPRINT_BEFORE_TAP last_blue_rgb_sha256="+"0".repeat(64)))
    }
}
