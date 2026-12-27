package com.playforge.playforge

import java.io.File
import org.junit.Assert.*
import org.junit.Test

class Optimization443Test {
    private fun log():String=File(checkNotNull(System.getenv("PF443_HOST_PROOF_DIR")),"guest.log").readText()
    private val modes=AdaptiveScreenEvidence435.Counts(32,16,44,7,166,60,92616004)
    private val keys=KeyboardEvidence439.Snapshot(96,1,1,1)
    @Test fun exactHostedRawAndEscapeMarkers(){
        RawEvidence443.verify(log(),325,modes,337)
        KeyboardEvidence439.verify(log(),325,1,keys)
        PrivateUser438.verify(log(),2)
    }
    @Test fun rawCountsFailClosed(){
        val s=log()
        for(t in listOf(s.replace("raw_static=104","raw_static=105"),s.replace("raw_padding_only=0","raw_padding_only=1"),s.replace("converted_tiles=8017","converted_tiles=8016"),s.replace("converted_tiles=8017","converted_tiles=99999999"),s.replace("frames=325 raw_static","frames=324 raw_static")))
            assertTrue(runCatching{RawEvidence443.verify(t,325,modes,337)}.isFailure)
    }
    @Test fun stageCountsAndSumsFailClosed(){
        val s=log()
        for(t in listOf(s.replace("PF443_STAGE commit n=324","PF443_STAGE commit n=325"),s.replace("sum_ns=6013762205","sum_ns=6013762204"),s.replace("min_ns=11370611","min_ns=6013762206"),s.replace("PF443_STAGE snapshot ","PF443_STAGE transfer ")))
            assertTrue(runCatching{RawEvidence443.verify(t,325,modes,337)}.isFailure)
    }
    @Test fun rawMarkerAndOrderingFailClosed(){
        val s=log()
        for(t in listOf(s.replace("PF443_RAW_ACKED_BGRX_CHANGED_RGB","PF443_WRONG"),s+"\nPF443_RAW_ACKED_BGRX_CHANGED_RGB\n",s.replace("PF443_RAW_ACKED_BGRX_CHANGED_RGB","").replace("PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720","PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720\nPF443_RAW_ACKED_BGRX_CHANGED_RGB")))
            assertTrue(runCatching{RawEvidence443.verify(t,325,modes,337)}.isFailure)
    }
    @Test fun escapeCountsOnlyExplicitAllowedKeys(){
        val c=KeyboardEvidence439.Counts()
        c.accept(65);c.accept(8);c.accept(13);c.accept(27)
        assertEquals(KeyboardEvidence439.Snapshot(1,1,1,1),c.snapshot())
        assertTrue(runCatching{c.accept(9)}.isFailure)
        for(t in listOf(log().replace("escape=1","escape=0"),log().replace("PF439_KEYBOARD_CONTROL_PFK3_ASCII_ESCAPE_ONLY","PF436_KEYBOARD_CONTROL_PFK2_ASCII_ONLY"),log()+"\nPF439_KEYBOARD_COUNTS keys=99 printable=96 backspace=1 enter=1 escape=1\n"))
            assertTrue(runCatching{KeyboardEvidence439.verify(t,325,1,keys)}.isFailure)
    }
}
