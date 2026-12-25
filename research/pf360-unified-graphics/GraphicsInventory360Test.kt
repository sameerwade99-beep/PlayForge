package com.playforge.playforge
import org.junit.Assert.*
import org.junit.Test
import java.security.MessageDigest

class GraphicsInventory360Test {
    private val exts=listOf("GL_ARB_base_instance","GL_EXT_texture_sRGB","GL_NV_fog_distance")
    private fun hash(s:String)=MessageDigest.getInstance("SHA-256").digest(s.toByteArray(Charsets.UTF_8)).joinToString("") { "%02x".format(it.toInt() and 255) }
    private val matrix="PF360_D3D_MATRIX b000:80004005/0000/C/00000000/00 a100:00000000/a100/R/00000000/16 a000:00000000/a000/R/00000000/16 9300:00000000/9300/R/00000000/16"
    private fun link(seq:Int,client:Int=3,status:Int=1)="PF348_LINK seq=$seq status=$status program=14 egl_client=$client desktop=0 version=32 draw=8 attach=8 dual_ext=1 dual=1 gl=OpenGL ES 3.2 V@0800.80.1 glsl=OpenGL ES GLSL ES 3.20"
    private val good=(listOf(
        "PF251_ANDROID_QEMU_GL_VERSION=OpenGL ES 3.2",
        "PF360_GLXINFO_B_BEGIN",
        "name of display: :99","display: :99  screen: 0","direct rendering: Yes",
        "Extended renderer info (GLX_MESA_query_renderer):","    Max core profile version: 0.0",
        "    Max compat profile version: 2.1","OpenGL renderer string: virgl (Adreno (TM) 830)",
        "OpenGL version string: 2.1 Mesa 22.3.6","OpenGL shading language version string: 1.20",
        "OpenGL ES profile version string: OpenGL ES 3.2 Mesa 22.3.6","OpenGL ES profile shading language version string: OpenGL ES GLSL ES 3.20",
        "PF360_GLXINFO_B_END","PF360_GLSL_GLES_BEGIN","OpenGL shading language version string: 1.20","OpenGL ES profile version string: OpenGL ES 3.2 Mesa 22.3.6","OpenGL ES profile extensions:","PF360_GLSL_GLES_END",
        "PF360_GL_EXTENSIONS_META count=3 sha256="+hash(exts.joinToString("\n",postfix="\n")),"PF360_GL_EXTENSIONS_BEGIN")+
        exts+listOf("PF360_GL_EXTENSIONS_END","PF360_ONLY_FIXED_SYNTHETIC_EXECUTABLE","PF360_D3D_MATRIX_BEGIN",matrix,"PF360_D3D_MATRIX_END")).joinToString("\n")
    @Test fun exactSuccessfulInventoryAndActualLink() {
        val result=GraphicsInventory360.report(good+"\n"+link(0)+"\n"+link(0,-1,0))
        assertTrue(result.startsWith("PF360_GRAPHICS_INVENTORY status=COMPLETE"))
        assertTrue(result.contains("PF360_NATIVE_LINK_TRACE status=OBSERVED records=2"))
        assertTrue(result.contains("egl_client=-1"))
        val actual="PF348_LINK seq=0 status=1 program=9 egl_client=3 desktop=0 version=32 draw=8 attach=8 dual_ext=1 dual=1 gl=OpenGL ES 3.2 V@0800.80.1 (GIT@53a40df626, I4a8465d626, 1790589655) (Date:09/28/26) glsl=OpenGL ES GLSL ES 3.20"
        assertTrue(GraphicsInventory360.report(good+"\n"+actual).contains(actual))
        val unavailable=link(0,-1,0).replace("draw=8 attach=8","draw=-1 attach=-1").replace("dual=1","dual=-1")
        assertTrue(GraphicsInventory360.report(good+"\n"+unavailable).contains(unavailable))
        assertTrue(result.contains(matrix))
        exts.forEach { assertTrue(result.contains(it)) }
    }
    @Test fun extensionDigestMismatchFailsClosed() {
        val result=GraphicsInventory360.report(good.replace("GL_NV_fog_distance","GL_NV_fake"))
        assertTrue(result.contains("reason=EXTENSIONS_HASH_COUNT"))
        assertFalse(result.contains("GL_NV_fake"))
        assertFalse(result.contains("PF360_GL_EXTENSIONS_BEGIN"))
    }
    @Test fun sourceAndSectionOrderRequired() {
        assertTrue(GraphicsInventory360.report(good.replace("PF360_ONLY_FIXED_SYNTHETIC_EXECUTABLE","")).contains("reason=SYNTHETIC_ENTRY"))
        val dup=good+"\nPF360_GLXINFO_B_BEGIN"
        assertTrue(GraphicsInventory360.report(dup).contains("reason=GLX_BASIC"))
        assertFalse(GraphicsInventory360.report(dup).contains("PF360_GLXINFO_B_BEGIN"))
    }
    @Test fun invalidMatrixNotForwarded() {
        val result=GraphicsInventory360.report(good.replace("/R/00000000/16","/R/00000000/99"))
        assertTrue(result.contains("reason=D3D_MATRIX"))
        assertFalse(result.contains("PF360_D3D_MATRIX_BEGIN"))
    }
    @Test fun preliminaryAndMalformedTracesNeverCount() {
        assertTrue(GraphicsInventory360.report(good).contains("PF360_NATIVE_LINK_TRACE status=UNAVAILABLE records=0"))
        val wrong=GraphicsInventory360.report(good+"\n"+link(0).replace("egl_client=3","egl_client=7"))
        assertTrue(wrong.contains("PF360_NATIVE_LINK_TRACE status=INCOMPLETE"))
        assertFalse(wrong.contains("egl_client=7"))
        assertTrue(GraphicsInventory360.report(good+"\n"+link(0)+"\n"+link(0)).contains("status=INCOMPLETE records=2"))
    }
    @Test fun oversizedRawAndPrivatePathsRejected() {
        assertEquals("PF360_GRAPHICS_INVENTORY status=INCOMPLETE reason=RAW_LIMIT\nPF360_NATIVE_LINK_TRACE status=INCOMPLETE",GraphicsInventory360.report("x".repeat(4*1024*1024+1)))
        val result=GraphicsInventory360.report(good.replace("Adreno (TM) 830","/data/private/game"))
        assertTrue(result.contains("reason=GLX_BASIC"))
        assertFalse(result.contains("/data/private/game"))
    }
    @Test fun knownWarningsOnly() {
        val allowed="PF354_GRAPHICS_ERROR: 158.407:0134:warn:d3d:wined3d_adapter_gl_init Couldn't create an OpenGL 4.4 context, trying fallback to a lower version."
        val privateLine="PF354_GRAPHICS_ERROR: 158.407:0134:warn:d3d:private /home/pfprobe/secret"
        val result=GraphicsInventory360.report(good+"\n"+allowed+"\n"+privateLine+"\nPF351_LINK_ERROR arbitrary shader text")
        assertTrue(result.contains(allowed));assertFalse(result.contains(privateLine));assertFalse(result.contains("arbitrary shader text"))
        assertTrue(result.contains("link_error_records=1"))
    }
}
