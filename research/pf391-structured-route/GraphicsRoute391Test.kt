package com.playforge.playforge

import org.junit.Assert.*
import org.junit.Test

class GraphicsRoute391Test {
    // Exact PF390 tablet GLXINFO_B body, retained in the device report at 19:01 Jordan.
    private val deviceBlock="""name of display: :99
display: :99  screen: 0
direct rendering: Yes
Extended renderer info (GLX_MESA_query_renderer):
    Vendor: Mesa/X.org (0x1af4)
    Device: virgl (zink Vulkan 1.3(Adreno (TM) 830 (QUALCOMM_PROPRIETARY))) (0x1010)
    Version: 22.3.6
    Accelerated: yes
    Video memory: 0MB
    Unified memory: no
    Preferred profile: core (0x1)
    Max core profile version: 4.3
    Max compat profile version: 4.3
    Max GLES1 profile version: 1.1
    Max GLES[23] profile version: 3.2
OpenGL vendor string: Mesa/X.org
OpenGL renderer string: virgl (zink Vulkan 1.3(Adreno (TM) 830 (QUALCOMM_PROPRIETARY)))
OpenGL core profile version string: 4.3 (Core Profile) Mesa 22.3.6
OpenGL core profile shading language version string: 4.30
OpenGL core profile context flags: (none)
OpenGL core profile profile mask: core profile

OpenGL version string: 4.3 (Compatibility Profile) Mesa 22.3.6
OpenGL shading language version string: 4.30
OpenGL context flags: (none)
OpenGL profile mask: compatibility profile

OpenGL ES profile version string: OpenGL ES 3.2 Mesa 22.3.6
OpenGL ES profile shading language version string: OpenGL ES GLSL ES 3.20
"""
    private val host="""PF251_ANDROID_QEMU_RENDERER=zink Vulkan 1.3(Adreno (TM) 830 (QUALCOMM_PROPRIETARY))
PF251_ANDROID_QEMU_GL_VERSION=OpenGL ES 3.2 Mesa 25.2.8
PF251_ANDROID_QEMU_EGL_PIXEL_OK
PF251C_VIRGL_CALLBACK_INIT_RESULT=0
PF353_SOFTWARE_XVFB_STOPPED_AFTER_ORIGINAL_PREFLIGHT
"""
    private val stages="""PF250C_GLX_VIRGL_OK
PF353_NATIVE_X11_WINDOW mapped=1 child=1 root_blue=1
PF353_NATIVE_X11_REFERENCE_PASS
PF353_GAME_ACCELERATED_READY
PF315_GUEST_EXEC_BEGIN
"""
    private fun report(block:String=deviceBlock,copy:String=deviceBlock)=host+copy+stages+
        "PF360_GLXINFO_B_BEGIN\n"+block+"PF360_GLXINFO_B_END\n"+
        "PF360_GLSL_GLES_BEGIN\nOpenGL core profile shading language version string: 4.30\nOpenGL shading language version string: 4.30\nOpenGL ES profile version string: OpenGL ES 3.2 Mesa 22.3.6\nOpenGL ES profile shading language version string: OpenGL ES GLSL ES 3.20\nPF360_GLSL_GLES_END\n"
    private fun reject(raw:String,zink:Boolean=true){assertThrows(IllegalStateException::class.java){GraphicsRoute391.scope(raw,zink)}}
    @Test fun actualDeviceDuplicateGlxLegacyFalseNegativeFixed() {
        val raw=report()
        assertThrows(IllegalStateException::class.java){LibraryVirgl353.requireRoute(raw)}
        val scoped=GraphicsRoute391.scope(raw,true)
        LibraryVirgl353.requireRoute(scoped)
        assertEquals(1,scoped.lineSequence().count{it.startsWith("OpenGL renderer string: ")})
        assertTrue(scoped.contains("PF360_GLXINFO_B_BEGIN\n"+deviceBlock+"PF360_GLXINFO_B_END"))
        assertEquals(raw.lineSequence().filterNot{it.startsWith("OpenGL renderer string: ")}.toList(),
            scoped.lineSequence().filterNot{it.startsWith("OpenGL renderer string: ")}.toList())
    }
    @Test fun authoritativeBlockUniqueEvenOutsideDuplicate() {
        reject(report()+ "PF360_GLXINFO_B_BEGIN\n"+deviceBlock+"PF360_GLXINFO_B_END\n")
        reject(report().replace("PF360_GLXINFO_B_END",""))
    }
    @Test fun duplicateWithinStructuredBlockRejected() {
        reject(report(deviceBlock+"OpenGL renderer string: virgl (zink Vulkan 1.3(Adreno (TM) 830 (QUALCOMM_PROPRIETARY)))\n"))
    }
    @Test fun conflictingUnscopedRendererRejected() {
        reject(report(copy=deviceBlock.replace("Adreno (TM) 830","Other")))
    }
    @Test fun conflictingUnscopedVersionOrProfileRejected() {
        reject(report(copy=deviceBlock.replace("4.3 (Compatibility Profile)","4.5 (Compatibility Profile)")))
        reject(report(copy=deviceBlock.replace("Max core profile version: 4.3","Max core profile version: 4.5")))
    }
    @Test fun tooManyExactUnscopedCopiesRejected() { reject(report(copy=deviceBlock+deviceBlock)) }
    @Test fun noOutsideOnlyProofAccepted() { reject(host+deviceBlock+stages) }
    @Test fun notActualHardwareOrDirectRejected() {
        for ((old,new) in listOf("direct rendering: Yes" to "direct rendering: No","Accelerated: yes" to "Accelerated: no",
            "Adreno (TM) 830" to "llvmpipe","Adreno (TM) 830" to "Adreno (TM) 740",
            "4.3 (Core Profile)" to "4.5 (Core Profile)")) {
            val bad=deviceBlock.replace(old,new); reject(report(bad,bad))
        }
    }
    @Test fun nativeAndGuestMarkersStillMandatory() {
        for (marker in listOf("PF251_ANDROID_QEMU_EGL_PIXEL_OK","PF251C_VIRGL_CALLBACK_INIT_RESULT=0","PF353_NATIVE_X11_REFERENCE_PASS","PF315_GUEST_EXEC_BEGIN")){
            val scoped=GraphicsRoute391.scope(report().replace(marker,""),true)
            assertThrows(IllegalStateException::class.java){LibraryVirgl353.requireRoute(scoped)}
        }
    }
    @Test fun originalSyntheticVirgl2_1RemainsTruthful() {
        val original=deviceBlock.lines().filterNot{it.startsWith("OpenGL core profile")}.joinToString("\n")
            .replace("virgl (zink Vulkan 1.3(Adreno (TM) 830 (QUALCOMM_PROPRIETARY)))","virgl (Adreno (TM) 830)")
            .replace("Max core profile version: 4.3","Max core profile version: 0.0")
            .replace("Max compat profile version: 4.3","Max compat profile version: 2.1")
            .replace("4.3 (Compatibility Profile) Mesa 22.3.6","2.1 Mesa 22.3.6").replace("OpenGL shading language version string: 4.30","OpenGL shading language version string: 1.20")
        val raw=host+original+stages+"PF360_GLXINFO_B_BEGIN\n"+original+"PF360_GLXINFO_B_END\n"
        LibraryVirgl353.requireRoute(GraphicsRoute391.scope(raw,false))
        reject(raw,true)
    }
    @Test fun boundedBlockAndRawRejected() {
        reject(report(deviceBlock+("\n".repeat(70))))
        reject(report()+"x".repeat(4*1024*1024))
    }
}
