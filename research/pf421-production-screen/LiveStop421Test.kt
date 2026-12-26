package com.playforge.playforge

import org.junit.Assert.*
import org.junit.Test
import java.io.IOException

class LiveStop421Test {
    private fun observed(l:LiveStop421) {
        try { l.check();fail("typed cancellation missing") }
        catch(e:LiveStopRequested421){l.failure("MAIN",e)}
    }
    @Test fun explicitButtonIsIncompleteNotClean() {
        val l=LiveStop421();l.request(LiveStopCause421.USER_LIVE_BUTTON);observed(l)
        val p=l.snapshot()
        assertEquals("USER_STOP_SESSION_INCOMPLETE",p.label(false))
        assertTrue(p.phase(false).contains("no_clean_exit_claim=true"))
        assertNull(p.fault)
    }
    @Test fun explicitPreflightIsDistinct() {
        val l=LiveStop421();l.request(LiveStopCause421.USER_PREFLIGHT);observed(l)
        assertEquals(LiveStopCause421.USER_PREFLIGHT,l.snapshot().cause)
        assertEquals("USER_STOP_SESSION_INCOMPLETE",l.snapshot().label(false))
    }
    @Test fun lifecycleCausesNeverUser() {
        for(c in listOf(LiveStopCause421.BACKGROUND,LiveStopCause421.SURFACE_LOST,LiveStopCause421.DIALOG_DISMISSED,LiveStopCause421.UNSPECIFIED)){
            val l=LiveStop421();l.request(c);observed(l)
            assertEquals("LIFECYCLE_STOP_SESSION_INCOMPLETE",l.snapshot().label(false))
            assertFalse(l.snapshot().userRequested)
        }
    }
    @Test fun firstRequestWinsAndLaterButtonDoesNotRelabel() {
        val l=LiveStop421();l.request(LiveStopCause421.SURFACE_LOST);l.request(LiveStopCause421.USER_LIVE_BUTTON);observed(l)
        assertEquals(LiveStopCause421.SURFACE_LOST,l.snapshot().cause)
        assertTrue(l.snapshot().userRequested)
        assertEquals("LIFECYCLE_STOP_SESSION_INCOMPLETE",l.snapshot().label(false))
    }
    @Test fun repeatedClickAndBackgroundDoNotEraseInitialClick() {
        val l=LiveStop421();l.request(LiveStopCause421.USER_LIVE_BUTTON);l.request(LiveStopCause421.USER_LIVE_BUTTON);l.request(LiveStopCause421.BACKGROUND);observed(l)
        assertEquals(LiveStopCause421.USER_LIVE_BUTTON,l.snapshot().cause)
    }
    @Test fun failureBeforeAndAfterClickNeverMasked() {
        for(before in listOf(true,false)){
            val l=LiveStop421()
            if(before)l.failure("DIRECT_WORKER",IOException("private path"))
            l.request(LiveStopCause421.USER_LIVE_BUTTON);observed(l)
            if(!before)l.failure("SCREEN_WORKER",IOException("unexpected EOF"))
            val p=l.snapshot()
            assertEquals("STOP_REQUEST_WITH_FAILURE_OR_UNCLASSIFIED_IO",p.label(false))
            assertNotNull(p.fault);assertFalse(p.phase(false).contains("private path"))
        }
    }
    @Test fun firstFaultPersistsAcrossGenericMainFailure() {
        val l=LiveStop421();l.failure("SCREEN_WORKER",IOException("unknown"))
        l.failure("MAIN",IllegalStateException("Check failed."))
        assertEquals("SCREEN_WORKER:IOException",l.snapshot().fault)
    }
    @Test fun noRequestCannotFabricateCancellation() {
        val l=LiveStop421()
        assertFalse(l.observed(LiveStopCause421.USER_LIVE_BUTTON))
        l.failure("MAIN",LiveStopRequested421(LiveStopCause421.USER_LIVE_BUTTON))
        assertEquals("FAILURE",l.snapshot().label(false))
    }
    @Test fun unobservedClickDoesNotClaimCancellation() {
        val l=LiveStop421();l.request(LiveStopCause421.USER_LIVE_BUTTON)
        assertEquals("STOP_REQUEST_UNCONFIRMED_SESSION_INCOMPLETE",l.snapshot().label(false))
    }
    @Test fun naturalExistingCompletionKeepsItsOwnResult() {
        val l=LiveStop421();l.check()
        assertEquals("NATURAL_VERIFIED_COMPLETION",l.snapshot().label(true))
        assertEquals("SESSION_INCOMPLETE_UNCLASSIFIED",l.snapshot().label(false))
    }
    @Test fun cleanupFaultNotHiddenByExistingSuccess() {
        val l=LiveStop421();l.fault("CLEANUP","IncompleteTermination")
        assertEquals("VERIFIED_SESSION_WITH_TERMINATION_FAULT",l.snapshot().label(true))
        assertTrue(l.snapshot().phase(true).contains("no_clean_exit_claim=true"))
    }
    @Test fun ownSignalCancellationCanBeRecordedButWrongCauseCannot() {
        val l=LiveStop421();l.request(LiveStopCause421.USER_PREFLIGHT)
        assertFalse(l.observed(LiveStopCause421.BACKGROUND))
        assertTrue(l.observed(LiveStopCause421.USER_PREFLIGHT))
        assertEquals("USER_STOP_SESSION_INCOMPLETE",l.snapshot().label(false))
    }
    private val production=listOf(
        "PF418_SHM_READY version=1.2 size=3686400 mode=0600 owner=1001 marked=1",
        "PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK sha256="+"a".repeat(64),
        "PF418_WINE_UID_SHM_ATTACH_DENIED errno=13",
        "PF418_ROOT_LIVE_SEGMENT_PERMISSION_NEGATIVE_VERIFIED",
        "PF420_CAPTURE_PACING frames=139 min_start_gap_ns=75093109 backend=shm scalar_sha=1",
        "PF418_SHM_DETACHED_AND_REMOVED",
        "PF416_GUEST_SCREEN_STREAM_DONE frames=139 taps=1 stop=1 keys=7 deltas=132 payload_bytes=24712912",
        "PF418_ROOT_SHM_ID_GONE",
        "PF416_GUEST_SCREEN_STREAM_CLEAN"
    )
    private fun rejected(lines:List<String>,frames:Long=139L){
        try{ProductionScreen421.verify(lines.joinToString("\n"),frames);fail("accepted invalid production proof")}
        catch(_:IllegalStateException){}
    }
    @Test fun productionRealProofAndFrameCount(){
        ProductionScreen421.verify(production.joinToString("\n"),139L)
        rejected(production,138L)
    }
    @Test fun productionMissingOrDuplicateMarker(){
        rejected(production.filterNot{it==production[3]})
        rejected(production+production[3])
    }
    @Test fun productionRejectsWrongPermissionsAndPacing(){
        rejected(production.map{it.replace("mode=0600","mode=0666")})
        rejected(production.map{it.replace("75093109","49999999")})
        rejected(production.map{it.replace("scalar_sha=1","scalar_sha=0")})
    }
    @Test fun productionRejectsWrongCleanupOrder(){
        rejected(production.toMutableList().also{val x=it[7];it[7]=it[8];it[8]=x})
    }
}
