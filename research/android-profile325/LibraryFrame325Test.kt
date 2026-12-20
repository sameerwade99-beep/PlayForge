package com.playforge.playforge

import org.junit.Assert.*
import org.junit.Test

class LibraryFrame325Test {
    private val bytes=ByteArray(18432) { if(it%2==0) 0xe0.toByte() else 0x07.toByte() }
    private val hash=LibraryFrame325.fingerprint(bytes)
    private val obs="PF324_GUEST_X11_OBSERVATION=4 x11=ok root=1280x720 children=12 scanned=12 mapped=1 samples=576 fnv64=4e68d57a68c1e636 green=144 red=0 comm_matches=1 comm_ticks=3473 tck=100"
    private val frameRows=(0 until 72).map { y ->
        "PF325_GUEST_FRAME_ROW=4:$y:"+"e007".repeat(128)
    }
    private val begin="PF325_GUEST_FRAME_BEGIN=4 size=128x72 format=rgb565le fnv64=$hash"
    private val end="PF325_GUEST_FRAME_END=4 fnv64=$hash"
    private val body=(listOf(obs,begin)+frameRows+end).joinToString("\n")
    private val trace="0001:trace:loaddll:loaded fixture.dll"
    private fun log(body: String = this.body): String = listOf(
        "PF315_GUEST_EXEC_BEGIN",
        "PF322_GUEST_LAUNCH_PROFILE=godot-gl-compatibility",
        LibraryFrame325.POLICY,
        body,
        "PF323_GUEST_OBSERVATION_COMPLETE",
        "PF315_GUEST_PROCESS_EXIT=124",
        "PF315_GUEST_WINESERVER_DRAINED",
        "PF325_GUEST_TRACE_BYTES="+(trace.length+1),
        "PF325_APP_TRACE: "+trace,
        "PF315_GUEST_SESSION_COMPLETE"
    ).joinToString("\n")

    @Test fun decodesActualRgb565AndPreservesTrace() {
        val result=checkNotNull(LibraryFrame325.parse(log()))
        assertEquals(1,result.frames.size)
        assertEquals(4,result.frames.single().sequence)
        assertArrayEquals(bytes,result.frames.single().rgb565)
        assertTrue(result.frames.single().argb().all { it==0xff00ff00.toInt() })
        assertEquals(trace,result.trace)
        assertTrue(LibraryFrame325.report(log(),result).contains("PF325_ANDROID_ROOT_SNAPSHOTS_VERIFIED=1"))
        assertFalse(LibraryOutput318.evidence(log()).contains("PF325_GUEST_FRAME_ROW="))
        assertFalse(LibraryOutput318.evidence(log()).contains("PF325_APP_TRACE: "))
    }

    @Test fun rejectsUnboundedDamagedDuplicateUnmappedAndSpoofedFrames() {
        val bad = listOf(
            log(body.replace(frameRows[1]+"\n","")),
            log(body.replace(frameRows[2],frameRows[1])),
            log(body.replace(frameRows[2],frameRows[2].dropLast(1)+"8")),
            log(body+"\n"+body),
            log(body.replace("mapped=1","mapped=0")),
            log(body.replace("PF325_GUEST_FRAME_END=4","PF325_GUEST_FRAME_END=5")),
            log(body.replace(begin,"PF318_APP_LOG: "+begin)),
            log().replace("PF325_GUEST_TRACE_BYTES="+(trace.length+1),"PF325_GUEST_TRACE_BYTES=16385"),
            log().replace("PF315_GUEST_SESSION_COMPLETE",""),
            log().replace(LibraryFrame325.POLICY,"")
        )
        for (x in bad) assertNull(LibraryFrame325.parse(x))
        val zero=checkNotNull(LibraryFrame325.parse(log(obs)))
        assertTrue(zero.frames.isEmpty())
        val spoof=log(body.lines().joinToString("\n") { "PF318_APP_LOG: "+it })
        assertTrue(checkNotNull(LibraryFrame325.parse(spoof)).frames.isEmpty())
    }
    @Test fun decodesPinnedActualHostFixtureEvidence() {
        val stream=checkNotNull(javaClass.classLoader?.getResourceAsStream("pf325-godot.log"))
        val actual=stream.bufferedReader().use { it.readText() }
        val result=checkNotNull(LibraryFrame325.parse(actual))
        assertEquals(listOf(2,3,6),result.frames.map { it.sequence })
        assertTrue(result.frames[1].argb().count { it==0xff00ff00.toInt() }>=2304)
        assertTrue(result.frames[2].argb().count { it==0xffff0000.toInt() }>=2304)
        assertTrue(result.trace.contains(":trace:loaddll:"))
    }
}
