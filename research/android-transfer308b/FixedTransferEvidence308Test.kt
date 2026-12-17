package com.playforge.playforge

import org.junit.Assert.assertThrows
import org.junit.Test

class FixedTransferEvidence308Test {
    private val good = listOf(
        "PF307B_DATA_DISK_READ_ONLY_OK", "PF307B_GUEST_PAYLOAD_HASHES_OK",
        "PLAYFORGE_VM_ROOT_DISK_MOUNT_OK", "wine-11.0", "PLAYFORGE_VM_WINE_VERSION_OK",
        "PLAYFORGE_VM_WINE_PREFIX_OK", "PLAYFORGE_VM_WINDOWS_CMD_OK",
        "PLAYFORGE_VM_PE64_ARITHMETIC_OK", "PLAYFORGE_VM_PE32_ARITHMETIC_OK",
        "PF307B_GUEST_PROFILE_OK", "PF307B_WINE_EXTERNAL_OK", "PF307B_WINE_RESULT_FILE_OK",
        "PLAYFORGE_VM_WINE_FIXED_TESTS_OK", "[ 100.0] reboot: Power down"
    ).joinToString("\n")
    @Test fun acceptsCompleteOrderedGuestEvidence() {
        FixedTransferEvidence308.requireSuccess(good)
    }
    @Test fun rejectsMissingDuplicateReorderedOrFailedEvidence() {
        for (bad in listOf(
            good.replace("PF307B_WINE_EXTERNAL_OK\n", ""),
            good + "\nPF307B_WINE_EXTERNAL_OK",
            good.replace("PF307B_GUEST_PROFILE_OK\nPF307B_WINE_EXTERNAL_OK", "PF307B_WINE_EXTERNAL_OK\nPF307B_GUEST_PROFILE_OK"),
            good + "\nPLAYFORGE_VM_WINE_FAILED",
            good + "\nPF307B_TAMPER_REJECTED_BEFORE_WINE",
            good.replace("reboot: Power down", "unexpected exit"),
            good.replace("wine-11.0", "wine-10.0"))) {
            assertThrows(Exception::class.java) { FixedTransferEvidence308.requireSuccess(bad) }
        }
    }
}
