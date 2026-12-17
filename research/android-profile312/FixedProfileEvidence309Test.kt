package com.playforge.playforge

import org.junit.Assert.assertThrows
import org.junit.Test

class FixedProfileEvidence309Test {
    private val good = listOf(
        "PLAYFORGE_184_FIXED_MAX_TRANSFER bytes=1048576", "PLAYFORGE_184_FIXED_MAX_TRANSFER bytes=1048576",
        "PLAYFORGE_311_SCRATCH_SYNC_IO_ACTIVE",
        "PF309_DATA_DISK_READ_ONLY_OK", "PF309_RAW_DISK_HASH_OK",
        "PF309B_SCRATCH_FORMATTED_IN_GUEST", "PF309_DISPOSABLE_GAME_STORAGE_OK", "PF309_GAME_FILES_VERIFIED",
        "PLAYFORGE_VM_ROOT_DISK_MOUNT_OK", "wine-11.0", "PLAYFORGE_VM_WINE_VERSION_OK",
        "PLAYFORGE_VM_WINE_PREFIX_OK", "PLAYFORGE_VM_WINDOWS_CMD_OK",
        "PLAYFORGE_VM_PE64_ARITHMETIC_OK", "PLAYFORGE_VM_PE32_ARITHMETIC_OK",
        "PF309_GUEST_PROFILE_OK", "PF307B_WINE_EXTERNAL_OK", "PF309_SELECTED_EXE_AND_SIBLINGS_OK",
        "PLAYFORGE_VM_WINE_FIXED_TESTS_OK", "[ 100.0] reboot: Power down"
    ).joinToString("\n")
    @Test fun validatesActualScratchHeaderAndSize() {
        val scratch = java.io.File.createTempFile("pf310-test", ".raw")
        try {
            java.io.RandomAccessFile(scratch, "rw").use { file ->
                file.setLength(4096)
                assertThrows(Exception::class.java) { FixedProfileEvidence309.requireFormattedScratch(file, 4096) }
                file.seek(1080)
                file.write(byteArrayOf(0x53, 0xef.toByte()))
                FixedProfileEvidence309.requireFormattedScratch(file, 4096)
                assertThrows(Exception::class.java) { FixedProfileEvidence309.requireFormattedScratch(file, 8192) }
            }
        } finally {
            scratch.delete()
        }
    }
    @Test fun acceptsCompleteOrderedGuestEvidence() {
        FixedProfileEvidence309.requireSuccess(good)
    }
    @Test fun rejectsMissingDuplicateReorderedOrFailedEvidence() {
        for (bad in listOf(
            good.replace("PF307B_WINE_EXTERNAL_OK\n", ""),
            good + "\nPF307B_WINE_EXTERNAL_OK",
            good.replace("PF309_GUEST_PROFILE_OK\nPF307B_WINE_EXTERNAL_OK", "PF307B_WINE_EXTERNAL_OK\nPF309_GUEST_PROFILE_OK"),
            good + "\nPLAYFORGE_VM_WINE_FAILED",
            good.replace("PLAYFORGE_311_SCRATCH_SYNC_IO_ACTIVE\n", ""),
            good + "\nPLAYFORGE_CONTEXT_OWNERSHIP_REJECTED",
            good + "\nPLAYFORGE_183_RAW_REQUEST seq=3 file_bytes=3221225472 same_inode=0",
            good + "\nPF309_TAMPER_REJECTED_BEFORE_EXTRACT",
            good.replace("reboot: Power down", "unexpected exit"),
            good.replace("wine-11.0", "wine-10.0"))) {
            assertThrows(Exception::class.java) { FixedProfileEvidence309.requireSuccess(bad) }
        }
    }
    @Test fun largeDataRequiresExactBoundedReadEvidence() {
        val big = good + "\nPLAYFORGE_312_DATA_SYNC_IO_ACTIVE\nPLAYFORGE_184_FIXED_MAX_TRANSFER bytes=1048576"
        FixedProfileEvidence309.requireSuccess(big, 2156093440L)
        for (bad in listOf(good, big + "\nPLAYFORGE_183_RAW_REQUEST seq=3 file_bytes=2156093440 same_inode=0", big + "\nPLAYFORGE_312_DATA_SYNC_IO_ACTIVE")) {
            assertThrows(Exception::class.java) { FixedProfileEvidence309.requireSuccess(bad, 2156093440L) }
        }
    }
}
