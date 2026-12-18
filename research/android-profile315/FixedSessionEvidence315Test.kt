package com.playforge.playforge

import org.junit.Test
import org.junit.Assert.fail

class FixedSessionEvidence315Test {
    private val bytes = 67108864L + 512
    private fun log(code: Int): String = listOf(
        "PLAYFORGE_184_FIXED_MAX_TRANSFER bytes=1048576",
        "PLAYFORGE_184_FIXED_MAX_TRANSFER bytes=1048576",
        "PLAYFORGE_184_FIXED_MAX_TRANSFER bytes=1048576",
        "PLAYFORGE_311_SCRATCH_SYNC_IO_ACTIVE",
        "PLAYFORGE_312_DATA_SYNC_IO_ACTIVE",
        "PF309_DATA_DISK_READ_ONLY_OK", "PF309_RAW_DISK_HASH_OK",
        "PF309B_SCRATCH_FORMATTED_IN_GUEST", "PF309_DISPOSABLE_GAME_STORAGE_OK", "PF309_GAME_FILES_VERIFIED",
        "PLAYFORGE_VM_ROOT_DISK_MOUNT_OK", "wine-11.0", "PLAYFORGE_VM_WINE_VERSION_OK",
        "PLAYFORGE_VM_WINE_PREFIX_OK", "PLAYFORGE_VM_WINDOWS_CMD_OK",
        "PLAYFORGE_VM_PE64_ARITHMETIC_OK", "PLAYFORGE_VM_PE32_ARITHMETIC_OK",
        "PF309_GUEST_PROFILE_OK", "PF315_GUEST_EXEC_BEGIN", "PF315_GUEST_PROCESS_EXIT=$code",
        "PF315_GUEST_WINESERVER_DRAINED", "PF315_GUEST_SESSION_COMPLETE", "reboot: Power down"
    ).joinToString("\n")
    private fun rejects(s: String, code: Int) {
        try {
            FixedSessionEvidence315.requireSuccess(s, code, bytes)
            fail("Invalid evidence accepted")
        } catch (_: IllegalStateException) {}
    }
    @Test fun acceptsExactExit() {
        FixedSessionEvidence315.requireSuccess(log(0), 0, bytes)
        FixedSessionEvidence315.requireSuccess(log(23), 23, bytes)
    }
    @Test fun rejectsMissingWrongOrDuplicateStatus() {
        rejects(log(0), 23)
        rejects(log(0).replace("PF315_GUEST_PROCESS_EXIT=0", ""), 0)
        rejects(log(0) + "\nPF315_GUEST_PROCESS_EXIT=0", 0)
        rejects(log(0).replace("PF315_GUEST_EXEC_BEGIN\nPF315_GUEST_PROCESS_EXIT=0", "PF315_GUEST_PROCESS_EXIT=0\nPF315_GUEST_EXEC_BEGIN"), 0)
    }
    @Test fun rejectsUnsafeOrIncompleteStorageEvidence() {
        rejects(log(0).replace("PLAYFORGE_312_DATA_SYNC_IO_ACTIVE", ""), 0)
        rejects(log(0) + "\nPLAYFORGE_CONTEXT_OWNERSHIP_REJECTED", 0)
        rejects(log(0).replace("reboot: Power down", ""), 0)
    }
}
