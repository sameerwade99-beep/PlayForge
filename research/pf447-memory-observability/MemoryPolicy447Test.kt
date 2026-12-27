package com.playforge.playforge
import org.junit.Assert.*
import org.junit.Test
import java.io.IOException
class MemoryPolicy447Test {
    @Test fun allStagesAlwaysReportWithoutExceptionMessageOrPath() {
        val categories=listOf(SecurityException("/data/private/user-secret"),IOException("/data/private/user-secret"),InterruptedException("/data/private/user-secret"),IllegalStateException("/data/private/user-secret"),IllegalArgumentException("/data/private/user-secret"),UnsupportedOperationException("/data/private/user-secret"),Exception("/data/private/user-secret"))
        for(s in MemoryPolicy444.Stage.values())for(e in categories){
            val line=MemoryPolicy444.failureLine(s,e)
            assertTrue(line.startsWith("PF447_ANDROID_FAILURE stage="+s.name+" category="))
            assertTrue(line.endsWith(" errno=unavailable"));assertFalse(line.contains("/data"));assertFalse(line.contains("user-secret"));assertTrue(line.length<120)
        }
    }
    @Test fun errnoBoundedAndUnknownIsNotAClaim() {
        assertEquals("13",MemoryPolicy444.safeErrno(13))
        for(v in listOf(null,0,-1,4096,Int.MAX_VALUE))assertEquals("unavailable",MemoryPolicy444.safeErrno(v))
        assertNull(MemoryPolicy444.errnoOf(IOException("errno=13 /secret",IOException("untrusted"))))
        assertEquals("IO",MemoryPolicy444.errorCategory(IOException()))
        assertEquals("INVARIANT",MemoryPolicy444.errorCategory(IllegalStateException()))
    }
    @Test fun earlyExceptionAndEmptyChildRetainNonemptyReportAndCleanup() {
        for(s in MemoryPolicy444.Stage.values()){
            val err=MemoryPolicy444.failureLine(s,IllegalStateException("secret"))
            val r=MemoryPolicy444.composeReport("checkpoint",err,null,"",true)
            assertTrue(r.contains(err));assertTrue(r.contains("PF447_ANDROID_NO_CHILD_REPORT"));assertTrue(r.endsWith("PF444_ANDROID_PRIVATE_TEMP_CLEANUP=true"));assertFalse(r.contains("secret"))
        }
    }
    @Test fun cleanupFailureCannotDisappearAndPriorReportRemains() {
        val err=MemoryPolicy444.failureLine(MemoryPolicy444.Stage.CLEANUP,IOException("private"))
        val r=MemoryPolicy444.composeReport("checkpoint",null,err,"child",false)
        assertTrue(r.contains(err));assertTrue(r.contains("child"));assertTrue(r.endsWith("PF444_ANDROID_PRIVATE_TEMP_CLEANUP=false"));assertFalse(r.contains("private"))
    }
}
