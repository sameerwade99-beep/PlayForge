package com.playforge.playforge
import org.junit.Assert.*
import org.junit.Test
class MemoryPolicy448Test {
    @Test fun exactModesAndAllOtherModesRejected() {
        for(m in 0..4095){
            assertEquals(m==448||m==1472,MemoryPolicy444.privateModeAccepted(m,true,true,true))
            assertEquals(m==448,MemoryPolicy444.normalizedModeAccepted(m,true,true,true))
            assertEquals(m==1472,MemoryPolicy444.clearInheritedSetgid(m))
        }
    }
    @Test fun groupOtherSetuidStickyAndMixedSpecialBitsRejected() {
        for(octal in listOf("2770","2701","4700","1700","6700","3700","0701","0770","0000")){
            val mode=octal.toInt(8)
            assertFalse(MemoryPolicy444.privateModeAccepted(mode,true,true,true))
            assertFalse(MemoryPolicy444.normalizedModeAccepted(mode,true,true,true))
        }
    }
    @Test fun wrongUidSymlinkAndIdentityMismatchAlwaysReject() {
        for(m in listOf(448,1472)){
            assertFalse(MemoryPolicy444.privateModeAccepted(m,false,true,true))
            assertFalse(MemoryPolicy444.privateModeAccepted(m,true,false,true))
            assertFalse(MemoryPolicy444.privateModeAccepted(m,true,true,false))
            assertFalse(MemoryPolicy444.normalizedModeAccepted(m,false,true,true))
            assertFalse(MemoryPolicy444.normalizedModeAccepted(m,true,false,true))
            assertFalse(MemoryPolicy444.normalizedModeAccepted(m,true,true,false))
        }
    }
    @Test fun childAdmissionRequiresExactPostNormalization0700() {
        assertTrue(MemoryPolicy444.privateModeAccepted(1472,true,true,true))
        assertFalse(MemoryPolicy444.normalizedModeAccepted(1472,true,true,true))
        assertTrue(MemoryPolicy444.normalizedModeAccepted(448,true,true,true))
        assertEquals(1024,1472 xor 448)
    }
}
