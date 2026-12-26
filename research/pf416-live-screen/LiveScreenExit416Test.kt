package com.playforge.playforge
import org.junit.Assert.*
import org.junit.Test

class LiveScreenExit416Test {
    private val raw="""PF416_SCREEN_HELPER_STAGED
PF315_GUEST_EXEC_BEGIN
PF416_SCREEN_WINE_UID_RAW_PORT_OPEN_DENIED
PF416_GUEST_SCREEN_PORT_READY
PF416_SCREEN_PRIVATE_NAMESPACE_ISOLATED
PF416_SCREEN_DEDICATED_UID_INHERITED_CHAR_FD_OK
PF416_CAPTURE_ROOT=1280x720 VIEWPORT=1280x720 XTEST=2.2
PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720
PF416_GUEST_SCREEN_PARENT_FDS_CLOSED
PF416_SELECTED_WINE_EXEC_READY
PF315_GUEST_PROCESS_EXIT=5
PF416_SELECTED_WINE_RETURNED
PF416_GUEST_SCREEN_STREAM_DONE frames=10 taps=1 stop=1 keys=2 deltas=8 payload_bytes=6000000
PF416_GUEST_SCREEN_STREAM_CLEAN
PF315_GUEST_WINESERVER_DRAINED
PF355_DIRECT_SOURCE_UNMOUNTED
PF315_GUEST_SESSION_COMPLETE
"""
    private fun parser(s:String):LiveScreenExit416 {
        val p=LiveScreenExit416();val b=s.toByteArray()
        for(i in b.indices)p.observe(byteArrayOf(b[i]),1)
        return p
    }
    @Test fun fragmentedActualExitAndCounterReconciliation() {
        val p=parser(raw.replace("\n","\r\n"));assertEquals(5,p.exitCode())
        p.verify(raw,10,1)
    }
    @Test fun noForgerOrPartialExit() {
        assertNull(parser("PF318_APP_LOG: PF315_GUEST_PROCESS_EXIT=0\n").exitCode())
        assertNull(parser("PF315_GUEST_PROCESS_EXIT=0").exitCode())
        assertNull(parser("X".repeat(1024)+"PF315_GUEST_PROCESS_EXIT=0\n").exitCode())
    }
    @Test fun malformedAndDuplicateExitFailClosed() {
        for(s in listOf("PF315_GUEST_PROCESS_EXIT=256\n","PF315_GUEST_PROCESS_EXIT=00\n","PF315_GUEST_PROCESS_EXIT=-1\n",
            "PF315_GUEST_PROCESS_EXIT=5 extra\n","PF315_GUEST_PROCESS_EXIT=5\nPF315_GUEST_PROCESS_EXIT=0\n"))
            assertThrows(IllegalStateException::class.java){parser(s)}
    }
    @Test fun wrongCountersOrNoStopFailClosed() {
        val p=parser(raw)
        for(s in listOf(raw.replace("frames=10","frames=11"),raw.replace("taps=1","taps=2"),raw.replace("stop=1","stop=0"),
            raw.replace("keys=2 deltas=8","keys=1 deltas=8"),raw.replace("payload_bytes=6000000","payload_bytes=1"),
            raw.replace("payload_bytes=6000000","payload_bytes=99999999999"),
            raw.replace("PF416_GUEST_SCREEN_STREAM_CLEAN",""),raw+"PF416_GUEST_SCREEN_STREAM_CLEAN\n"))
            assertThrows(IllegalStateException::class.java){p.verify(s,10,1)}
    }
    @Test fun earlyCleanupOrFakeDimensionsRejected() {
        val p=parser(raw)
        assertThrows(IllegalStateException::class.java){p.verify(raw.replace("PF416_SELECTED_WINE_RETURNED\n","")
            .replace("PF416_GUEST_SCREEN_STREAM_CLEAN","PF416_SELECTED_WINE_RETURNED\nPF416_GUEST_SCREEN_STREAM_CLEAN"),10,1)}
        assertThrows(IllegalStateException::class.java){p.verify(raw.replace("VIEWPORT=1280x720","VIEWPORT=256x144"),10,1)}
        assertThrows(IllegalStateException::class.java){p.verify(raw.replace("PF355_DIRECT_SOURCE_UNMOUNTED",""),10,1)}
        assertThrows(IllegalStateException::class.java){p.verify(raw.replace("PF416_SCREEN_WINE_UID_RAW_PORT_OPEN_DENIED",""),10,1)}
    }
}
