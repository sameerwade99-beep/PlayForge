package com.playforge.playforge

import org.junit.Assert.*
import org.junit.Test

/** Synthetic report fixture exercises exact route validation only. The actual
 * hosted selected-folder transport proof is a separate run and no Android game
 * certification is implied. */
class DesktopGameRoute395Test {
    private val callback="""PF394_DESKTOP_OWNER_BOUND tid=30011 api=0x30a2
PF394_DESKTOP_VIRGL_INIT_BEGIN tid=30011
PF394_DESKTOP_CREATE_BEGIN seq=1 major=4 minor=6 allowed=1 owner=30011 current=30011
PF394_DESKTOP_CREATE_RESULT seq=1 result=1 egl=0x3000
PF394_DESKTOP_CURRENT_BEGIN seq=1 nonnull=1 owner=30011 current=30011
PF394_DESKTOP_CURRENT_RESULT seq=1 ret=0 matches=1 desktop=1 gl=46
PF394_DESKTOP_CREATE_BEGIN seq=2 major=4 minor=6 allowed=1 owner=30011 current=30011
PF394_DESKTOP_CREATE_RESULT seq=2 result=1 egl=0x3000
PF394_DESKTOP_CURRENT_BEGIN seq=2 nonnull=1 owner=30011 current=30011
PF394_DESKTOP_CURRENT_RESULT seq=2 ret=0 matches=1 desktop=1 gl=46
PF394_DESKTOP_VIRGL_INIT_RETURN ret=0 tid=30011
"""
    private val native=listOf(DesktopRoute393.host,DesktopRoute393.version,DesktopRoute393.desktop,
        "PF256B_NATIVE_CAPABILITY_POLICY=upstream_no_forced_bits","PF251_ANDROID_QEMU_EGL_PIXEL_OK",
        DesktopRoute393.pixel,DesktopRoute393.callback,"PF251C_VIRGL_CALLBACK_INIT_RESULT=0")
    private val sync=listOf("PLAYFORGE_FIXED_SYNC_IO_ACTIVE","PLAYFORGE_LARGE_BASE_SYNC_IO_ACTIVE","PLAYFORGE_312_DATA_SYNC_IO_ACTIVE","PLAYFORGE_311_SCRATCH_SYNC_IO_ACTIVE")
    private val stages=listOf("PF250C_GLX_VIRGL_OK","PF353_NATIVE_X11_WINDOW mapped=1 child=1 root_blue=1","PF353_NATIVE_X11_REFERENCE_PASS","PF353_GAME_ACCELERATED_READY","PF315_GUEST_EXEC_BEGIN")
    private val gl="""direct rendering: Yes
    Vendor: Mesa/X.org (0x1af4)
    Device: virgl (zink Vulkan 1.3(Adreno (TM) 830 (QUALCOMM_PROPRIETARY))) (0x1010)
    Version: 22.3.6
    Accelerated: yes
    Max core profile version: 4.3
    Max compat profile version: 4.3
OpenGL vendor string: Mesa/X.org
OpenGL renderer string: virgl (zink Vulkan 1.3(Adreno (TM) 830 (QUALCOMM_PROPRIETARY)))
OpenGL core profile version string: 4.3 (Core Profile) Mesa 22.3.6
OpenGL version string: 4.3 (Compatibility Profile) Mesa 22.3.6
OpenGL core profile shading language version string: 4.30
OpenGL shading language version string: 4.30
"""
    private val good=(native+sync).joinToString("\n")+"\n"+callback+"PF353_SOFTWARE_XVFB_STOPPED_AFTER_ORIGINAL_PREFLIGHT\n"+gl+stages.joinToString("\n")+"\nPF315_GUEST_PROCESS_EXIT=5\n"
    private fun reject(s:String){assertThrows(IllegalStateException::class.java){DesktopGameRoute395.requireRoute(s,s)}}
    @Test fun allFiveModesExplicitAndNoSyntheticSourceMixing() {
        for(s in listOf(listOf(false,false,false,true),listOf(true,false,false,false),listOf(true,true,false,false),listOf(true,false,true,false),listOf(false,false,true,true)))
            DesktopGameRoute395.requireSelection(s[0],s[1],s[2],s[3])
        for(s in listOf(listOf(true,false,true,true),listOf(false,false,true,false),listOf(false,true,false,true),listOf(true,true,true,false),listOf(false,false,false,false)))
            assertThrows(IllegalStateException::class.java){DesktopGameRoute395.requireSelection(s[0],s[1],s[2],s[3])}
    }
    @Test fun routeProofNotGameExitOrFpsCertification(){DesktopGameRoute395.requireRoute(good,good)}
    @Test fun strictNativeAndSyncAndTrustedStageOrder(){
        (native+sync+stages).forEach { reject(good.replace(it,"")) }
        reject(good.replace("PF394_DESKTOP_VIRGL_INIT_RETURN ret=0","PF394_DESKTOP_VIRGL_INIT_RETURN ret=-1"))
        reject(good+"PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED\n")
    }
    @Test fun strictHardwareNoSoftwareOrFallback(){
        for(s in listOf(good.replace("direct rendering: Yes","direct rendering: No"),good.replace("    Accelerated: yes","    Accelerated: no"),good.replace("4.3 (Core Profile)","2.1"),good.replace("Adreno (TM) 830 (QUALCOMM_PROPRIETARY)","llvmpipe")))reject(s)
    }
    @Test fun untrustedAppOutputAndSyntheticProofRejected(){
        reject(good+"OpenGL renderer string: virgl (fake)\n")
        reject(good.replace("    Accelerated: yes\n","")+"    Accelerated: yes\n")
        reject(good+"PF360_ONLY_FIXED_SYNTHETIC_EXECUTABLE\n")
        reject(good+"PF360_D3D_MATRIX_BEGIN\n")
        reject(good.replace(callback,"")+callback)
    }
}
