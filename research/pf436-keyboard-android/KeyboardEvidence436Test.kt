package com.playforge.playforge
import org.junit.Assert.*
import org.junit.Test

class KeyboardEvidence436Test{
    private val good=listOf(
        "PF435_PRODUCTION_PFA4_ADAPTIVE_FRAME_BOUND",
        "PF436_KEYBOARD_CONTROL_PFK2_ASCII_ONLY",
        "PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720",
        "PF435_MODE_COUNTS fake-fixture-for-scoped-validator",
        "PF436_KEYBOARD_COUNTS keys=3 printable=1 backspace=1 enter=1",
        "PF425_DIRTY_ROWS fake-fixture-for-scoped-validator"
    ).joinToString("\n")
    @Test fun realQualifiedHostKeyboardProof(){
        val dir=checkNotNull(System.getenv("PF436_HOST_PROOF_DIR"))
        val raw=java.io.File(dir,"guest.log").readText()
        AdaptiveScreenEvidence435.verify(raw,358,AdaptiveScreenEvidence435.Counts(40,16,50,7,155,90,114783572))
        KeyboardEvidence436.verify(raw,358,1,KeyboardEvidence436.Snapshot(96,1,1))
    }
    @Test fun categoriesAndBounds(){
        val c=KeyboardEvidence436.Counts()
        c.accept(65);c.accept(8);c.accept(13)
        assertEquals(KeyboardEvidence436.Snapshot(1,1,1),c.snapshot())
        KeyboardEvidence436.verify(good,5,1,c.snapshot())
        assertTrue(runCatching{c.accept(9)}.isFailure)
    }
    @Test fun malformedOrMissingCannotCertify(){
        for(raw in listOf(
            good.replace("keys=3","keys=4"),
            good.replace("printable=1","printable=2"),
            good.replace("backspace=1","backspace=0"),
            good.replace("PF436_KEYBOARD_CONTROL_PFK2_ASCII_ONLY","PF435_OLD_PFA1"),
            good+"\nPF436_KEYBOARD_COUNTS keys=3 printable=1 backspace=1 enter=1",
            good.replace("PF425_DIRTY_ROWS fake-fixture-for-scoped-validator",""),
            good.replace("PF436_KEYBOARD_CONTROL_PFK2_ASCII_ONLY\nPF416_GUEST_SCREEN_CAPTURE_READY size=1280x720","PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720\nPF436_KEYBOARD_CONTROL_PFK2_ASCII_ONLY")
        ))assertTrue(runCatching{KeyboardEvidence436.verify(raw,5,1,KeyboardEvidence436.Snapshot(1,1,1))}.isFailure)
        assertTrue(runCatching{KeyboardEvidence436.verify(good,4,1,KeyboardEvidence436.Snapshot(1,1,1))}.isFailure)
    }
    @Test fun zeroKeyboardAllowedWithoutClaim(){
        KeyboardEvidence436.verify(good.replace("keys=3 printable=1 backspace=1 enter=1","keys=0 printable=0 backspace=0 enter=0"),2,0,KeyboardEvidence436.Snapshot(0,0,0))
    }
}
