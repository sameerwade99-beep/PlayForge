package com.playforge.playforge

import org.junit.Assert.*
import org.junit.Test

class ZinkModule389Test {
    private val raw = listOf(
        "PF251_ANDROID_QEMU_RENDERER=zink Vulkan 1.3(Adreno (TM) 830 (QUALCOMM_PROPRIETARY))",
        "PF251_ANDROID_QEMU_GL_VERSION=OpenGL ES 3.2 Mesa 25.2.8",
        "PF251_ANDROID_QEMU_EGL_PIXEL_OK",
        "PLAYFORGE_FIXED_SYNC_IO_ACTIVE",
        "PLAYFORGE_LARGE_BASE_SYNC_IO_ACTIVE",
        "PLAYFORGE_312_DATA_SYNC_IO_ACTIVE",
        "PLAYFORGE_311_SCRATCH_SYNC_IO_ACTIVE"
    ).joinToString("\n")
    private val guest="OpenGL renderer string: virgl (zink Vulkan 1.3(Adreno (TM) 830 (QUALCOMM_PROPRIETARY)))"
    @Test fun authenticHardwareAndAllStorageEvidence() { assertTrue(ZinkModule389.actualHardware(raw,guest)) }
    @Test fun sameRendererDuplicateAllowedNotConflicting() {
        assertTrue(ZinkModule389.actualHardware(raw+"\n"+raw.lineSequence().first(),guest))
        assertFalse(ZinkModule389.actualHardware(raw+"\nPF251_ANDROID_QEMU_RENDERER=llvmpipe",guest))
    }
    @Test fun cpuZinkIsNotAdreno() {
        assertFalse(ZinkModule389.actualHardware(raw.replace("Adreno (TM) 830","LLVMPIPE"),guest))
        assertFalse(ZinkModule389.actualHardware(raw,guest.replace("Adreno (TM) 830","LLVMPIPE")))
    }
    @Test fun noContextGuardFailureAccepted() {
        assertFalse(ZinkModule389.actualHardware(raw+"\nPLAYFORGE_CONTEXT_OWNERSHIP_REJECTED",guest))
    }
    @Test fun eachSyncAndEglMarkerRequired() {
        for (marker in raw.lineSequence().drop(2)) assertFalse(ZinkModule389.actualHardware(raw.replace(marker,""),guest))
    }
    @Test fun noVersionOverrideOrOldRendererAccepted() {
        assertFalse(ZinkModule389.actualHardware(raw.replace("25.2.8","22.3.6"),guest))
        assertFalse(ZinkModule389.actualHardware(raw,guest.replace("zink Vulkan","Adreno GLES")))
    }
}
