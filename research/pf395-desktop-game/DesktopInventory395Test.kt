package com.playforge.playforge

import org.junit.Assert.*
import org.junit.Test
import java.security.MessageDigest

/** Source-backed reproducer: exact PF391 desktop GLX memory group format,
 * PF394 observed device Adreno identity and exact matrix. Not raw tablet log. */
class DesktopInventory395Test {
    private val renderer="virgl (zink Vulkan 1.3(Adreno (TM) 830 (QUALCOMM_PROPRIETARY)))"
    private val block="""name of display: :99
display: :99  screen: 0
direct rendering: Yes
Extended renderer info (GLX_MESA_query_renderer):
    Vendor: Mesa/X.org (0x1af4)
    Device: $renderer (0x1010)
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
OpenGL renderer string: $renderer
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
    private val ati="""Memory info (GL_ATI_meminfo):
    VBO free memory - total: 13735 MB, largest block: 13735 MB
    VBO free aux. memory - total: 0 MB, largest block: 0 MB
    Texture free memory - total: 13734 MB, largest block: 13734 MB
    Texture free aux. memory - total: 0 MB, largest block: 0 MB
    Renderbuffer free memory - total: 13734 MB, largest block: 13734 MB
    Renderbuffer free aux. memory - total: 0 MB, largest block: 0 MB
"""
    private val nvx="""Memory info (GL_NVX_gpu_memory_info):
    Dedicated video memory: 15983 MB
    Total available memory: 15983 MB
    Currently available dedicated video memory: 13734 MB
"""
    private fun withMemory(mem:String)=block.replace("OpenGL vendor string:",mem+"OpenGL vendor string:")
    private val exts=listOf("GL_ARB_derivative_control","GL_ARB_texture_storage")
    private val matrix="PF360_D3D_MATRIX b000:00000000/b000/R/00000000/16 a100:00000000/a100/R/00000000/16 a000:00000000/a000/R/00000000/16 9300:00000000/9300/R/00000000/16"
    private fun link(seq:Int=0)="PF348_LINK seq=$seq status=1 program=31 egl_client=4 desktop=1 version=46 draw=8 attach=8 dual_ext=1 dual=1 gl=4.6 (Core Profile) Mesa 25.2.8 glsl=4.60"
    private fun raw(b:String=withMemory(ati+nvx)):String {
        val hash=MessageDigest.getInstance("SHA-256").digest(exts.joinToString("\n",postfix="\n").toByteArray()).joinToString(""){"%02x".format(it.toInt() and 255)}
        return block+"PF360_GLXINFO_B_BEGIN\n"+b+"PF360_GLXINFO_B_END\n"+
            "PF360_GLSL_GLES_BEGIN\nOpenGL core profile shading language version string: 4.30\nOpenGL shading language version string: 4.30\nOpenGL ES profile version string: OpenGL ES 3.2 Mesa 22.3.6\nOpenGL ES profile shading language version string: OpenGL ES GLSL ES 3.20\nPF360_GLSL_GLES_END\n"+
            "PF360_GL_EXTENSIONS_META count=${exts.size} sha256=$hash\nPF360_GL_EXTENSIONS_BEGIN\n"+exts.joinToString("\n")+"\nPF360_GL_EXTENSIONS_END\nPF360_ONLY_FIXED_SYNTHETIC_EXECUTABLE\nPF360_D3D_MATRIX_BEGIN\n"+matrix+"\nPF360_D3D_MATRIX_END\n"
    }
    @Test fun oldRejectsExactHostedMemoryPatternNewAcceptsOnlyDesktop() {
        assertTrue(GraphicsInventory360.report(raw()+link()).contains("reason=GLX_BASIC"))
        val report=GraphicsInventory360.report(raw()+(0..13).joinToString("\n"){link(it)},true)
        assertTrue(report.lines().take(2).joinToString("; "),report.startsWith("PF360_GRAPHICS_INVENTORY status=COMPLETE"))
        assertTrue(report.contains("PF360_NATIVE_LINK_TRACE status=OBSERVED records=14 link_error_records=0"))
        assertTrue(report.contains("PF395_GLX_BASIC_DESKTOP_MEMORY_GROUPS_VERIFIED"))
        assertTrue(report.contains(matrix))
        assertTrue(report.indexOf(matrix)<report.indexOf("PF360_GL_EXTENSIONS_BEGIN"))
    }
    @Test fun optionalGroupsIndividuallyOrAbsent() {
        listOf("",ati,nvx,ati+nvx).forEach {
            val sample=raw(withMemory(it))+link()
            GraphicsRoute391.scope(sample,true)
            val report=GraphicsInventory360.report(sample,true)
            assertTrue(report.lines().take(2).joinToString("; "),report.startsWith("PF360_GRAPHICS_INVENTORY status=COMPLETE"))
        }
    }
    @Test fun malformedDuplicateOutOfOrderOrSensitiveRowsRejected() {
        for(mem in listOf(ati+ati,nvx+ati,ati.replace("13735 MB","/data/private"),ati.replace("VBO free aux. memory","Texture free aux. memory"),ati.replace("13735","12345678901"),"Unknown arbitrary output\n")) {
            val report=GraphicsInventory360.report(raw(withMemory(mem))+link(),true)
            assertTrue(report.contains("reason=GLX_BASIC"));assertFalse(report.contains("/data/private"));assertFalse(report.contains("Unknown arbitrary output"))
        }
    }
    @Test fun strictActualHardwareAndDuplicateScopeRetained() {
        for(s in listOf(raw().replace("direct rendering: Yes","direct rendering: No"),raw().replace("4.3 (Core Profile)","4.2 (Core Profile)"),raw().replace(renderer,"virgl (llvmpipe)"),raw()+"\nPF360_GLXINFO_B_BEGIN\n",raw()+"\nOpenGL renderer string: virgl (other)\n"))
            assertTrue(GraphicsInventory360.report(s,true).contains("reason=GLX_BASIC"))
    }
    @Test fun desktopLinkContextExactlyValidatedNoGlesRelaxation() {
        assertTrue(GraphicsInventory360.report(raw(block)+link()).contains("status=INCOMPLETE records=1"))
        for(s in listOf(link().replace("desktop=1","desktop=0"),link().replace("egl_client=4","egl_client=3"),link().replace("version=46","version=32"),link().replace("4.60","3.20"),link().replace("Mesa 25.2.8","Mesa 25.2.8-0ubuntu0.24.04.5"),link().replace("egl_client=4","egl_client=7"),link()+"\n"+link()))
            assertTrue(GraphicsInventory360.report(raw()+s,true).contains("PF360_NATIVE_LINK_TRACE status=INCOMPLETE"))
    }
    @Test fun matrixAndExtensionDigestStillRequired() {
        val bad=GraphicsInventory360.report(raw().replace("/R/00000000/16","/R/00000000/99"),true)
        assertTrue(bad.lines().take(2).joinToString("; "),bad.contains("reason=D3D_MATRIX"))
        assertTrue(GraphicsInventory360.report(raw().replace("GL_ARB_texture_storage","GL_ARB_fake"),true).contains("reason=EXTENSIONS_HASH_COUNT"))
    }
}
