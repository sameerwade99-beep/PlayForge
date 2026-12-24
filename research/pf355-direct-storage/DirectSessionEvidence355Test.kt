package com.playforge.playforge
import org.junit.Test
import org.junit.Assert.*

class DirectSessionEvidence355Test {
    private val lines=listOf(
        "PF309_GAME_FILES_VERIFIED",
        "PF355_CONTROL_METADATA_ONLY",
        "PF355_DIRECT_SOURCE_MOUNT_READY",
        "PF355_DIRECT_ENTRY_READY",
        "PF315_GUEST_EXEC_BEGIN",
        "PF315_GUEST_WINESERVER_DRAINED",
        "PF355_DIRECT_SOURCE_UNMOUNTED",
        "PF315_GUEST_SESSION_COMPLETE")
    @Test fun exactOrderedSeparateDirectEvidence(){
        DirectSessionEvidence355.requireSuccess(lines.joinToString("\r\n"))
    }
    @Test fun rejectMissingDuplicateAndOutOfOrderMarkers(){
        for(i in lines.indices){
            assertTrue(runCatching {DirectSessionEvidence355.requireSuccess(lines.filterIndexed{j,_->j!=i}.joinToString("\n"))}.isFailure)
            assertTrue(runCatching {DirectSessionEvidence355.requireSuccess((lines+lines[i]).joinToString("\n"))}.isFailure)
        }
        assertTrue(runCatching {DirectSessionEvidence355.requireSuccess(lines.reversed().joinToString("\n"))}.isFailure)
    }
}
