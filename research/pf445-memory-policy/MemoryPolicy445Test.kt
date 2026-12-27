package com.playforge.playforge
import org.junit.Test
import org.junit.Assert.*

class MemoryPolicy445Test {
    private fun report():String=buildString{
        appendLine("PF444_POLICY_RESEARCH_ONLY_NO_WINE_NO_MAPPED_BYTE_EXECUTION page=4096 bytes=466944 uid=10123")
        appendLine("PF444_CONTEXT status=unavailable")
        appendLine("PF444_FILE_METADATA dev_major=fe dev_minor=53 inode=123 mode=0600 noexec=0")
        for((i,c) in listOf("FILE_CLEAN_R_TO_RX","FILE_DIRTY_RW_TO_RX","ANON_DIRTY_RW_TO_RX").withIndex()){
            val before=if(i==0)"r--p" else "rw-p"
            val allowed=i==2
            appendLine("PF444_MAP case=$c phase=before status=observed permissions=$before may_exec=1")
            appendLine("PF444_CASE name=$c mmap_rc=0 mmap_errno=0 mprotect_rc=${if(allowed)0 else -1} mprotect_errno=${if(allowed)0 else 13} bytes_never_executed=1")
            appendLine("PF444_MAP case=$c phase=after status=observed permissions=${if(allowed)"r-xp" else before} may_exec=1")
            appendLine("PF444_UNMAP case=$c rc=0 errno=0")
        }
        appendLine("PF444_SYNTHETIC_FILE_BYTES_UNCHANGED")
        appendLine("PF444_SYNTHETIC_FILE_REMOVED")
        appendLine("PF444_POLICY_CLASSIFICATION_COMPLETE_NOT_GAME_OR_SELINUX_ATTRIBUTION")
    }.trimEnd()
    @Test fun acceptsIndependentRefusalsAndObservedAnonymousWithoutMakingItAWorkaround(){
        assertTrue(MemoryPolicy444.validate(report(),10123))
    }
    @Test fun failsClosedOnMissingOrWrongOrderOrWrongUid(){
        val x=report()
        assertFalse(MemoryPolicy444.validate(x,10124))
        assertFalse(MemoryPolicy444.validate(x.replace("PF444_SYNTHETIC_FILE_REMOVED\n",""),10123))
        assertFalse(MemoryPolicy444.validate(x.replace("FILE_CLEAN_R_TO_RX","ANON_DIRTY_RW_TO_RX"),10123))
        assertFalse(MemoryPolicy444.validate(x+"\nextra",10123))
    }
    @Test fun rejectsForgedErrnoRwxExecutionAndBadGeometry(){
        val x=report()
        for(y in listOf(
            x.replace("mprotect_rc=-1 mprotect_errno=13","mprotect_rc=-1 mprotect_errno=0"),
            x.replace("permissions=rw-p","permissions=rwxp"),
            x.replace("bytes_never_executed=1","bytes_never_executed=0"),
            x.replace("bytes=466944","bytes=466945"),
            x.replace("PF444_UNMAP case=FILE_CLEAN_R_TO_RX rc=0 errno=0","PF444_UNMAP case=FILE_CLEAN_R_TO_RX rc=-1 errno=22")
        ))assertFalse(MemoryPolicy444.validate(y,10123))
    }
    @Test fun exactSignedBaselineTargetIs36WithoutChangingPolicy(){assertTrue(MemoryPolicy444.targetAccepted(36));assertFalse(MemoryPolicy444.targetAccepted(37));assertFalse(MemoryPolicy444.targetAccepted(28))}
    @Test fun timeoutAndForegroundResourceGates(){
        fun ready(now:Long=1,deadline:Long=2,fg:Boolean=true,low:Boolean=false,avail:Long=268435456L,thermal:Int=0)=
            MemoryPolicy444.shouldContinue(now,deadline,fg,low,avail,thermal)
        assertTrue(ready());assertFalse(ready(now=2));assertFalse(ready(fg=false));assertFalse(ready(low=true))
        assertFalse(ready(avail=268435455L));assertFalse(ready(thermal=3))
    }
    @Test fun partialFailureWhitelistNeverLeaksUnexpectedPathsOrDuplicateCases(){
        val one="PF444_CASE name=FILE_DIRTY_RW_TO_RX mmap_rc=0 mmap_errno=0 mprotect_rc=-1 mprotect_errno=13 bytes_never_executed=1"
        val two="PF444_CASE name=ANON_DIRTY_RW_TO_RX mmap_rc=-1 mmap_errno=12 mprotect=not_attempted"
        val privatePath="CANNOT LINK EXECUTABLE /data/user/0/com.playforge.playforge/cache/secret"
        val x=MemoryPolicy444.partialReport(privatePath+"\n"+one+"\n"+two+"\n"+one,24)
        assertFalse(x.contains("/data/"));assertFalse(x.contains("secret"));assertFalse(x.contains(one))
        assertTrue(x.contains(two));assertTrue(x.contains("PF445_ANDROID_CHILD_EXIT=24"))
        val y=MemoryPolicy444.partialReport(one+" /private/payload",null)
        assertFalse(y.contains("/private/"));assertFalse(y.contains(one));assertTrue(y.contains("unavailable"))
    }
    @Test fun terminalRequiresExitReaderIntegrityAndEmptyTemporaryDirectory(){
        fun good(done:Boolean=true,exit:Int=0,alive:Boolean=false,incomplete:Boolean=false,verified:Boolean=true,empty:Boolean=true)=
            MemoryPolicy444.terminalOkay(done,exit,alive,incomplete,verified,empty)
        assertTrue(good());assertFalse(good(done=false));assertFalse(good(exit=24));assertFalse(good(alive=true))
        assertFalse(good(incomplete=true));assertFalse(good(verified=false));assertFalse(good(empty=false))
    }
}
