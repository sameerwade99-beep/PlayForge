package com.playforge.playforge

import org.junit.Assert.*
import org.junit.Test
import java.security.MessageDigest

class DesktopRoute393Test {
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

    private val exts=listOf("GL_ARB_base_instance","GL_ARB_derivative_control","GL_ARB_texture_storage")
    private val matrix="PF360_D3D_MATRIX b000:00000000/b000/R/00000000/16 a100:00000000/a100/R/00000000/16 a000:00000000/a000/R/00000000/16 9300:00000000/9300/R/00000000/16"
    private val native=listOf(DesktopRoute393.host,DesktopRoute393.version,DesktopRoute393.desktop,
        "PF256B_NATIVE_CAPABILITY_POLICY=upstream_no_forced_bits","PF251_ANDROID_QEMU_EGL_PIXEL_OK",
        DesktopRoute393.pixel,DesktopRoute393.callback,"PF251C_VIRGL_CALLBACK_INIT_RESULT=0")
    private val stages=listOf("PLAYFORGE_FIXED_SYNC_IO_ACTIVE","PLAYFORGE_LARGE_BASE_SYNC_IO_ACTIVE","PLAYFORGE_312_DATA_SYNC_IO_ACTIVE","PLAYFORGE_311_SCRATCH_SYNC_IO_ACTIVE",
        "PF353_SOFTWARE_XVFB_STOPPED_AFTER_ORIGINAL_PREFLIGHT","PF250C_GLX_VIRGL_OK","PF353_NATIVE_X11_WINDOW mapped=1 child=1 root_blue=1","PF353_NATIVE_X11_REFERENCE_PASS","PF353_GAME_ACCELERATED_READY","PF315_GUEST_EXEC_BEGIN")
    private fun report(block:String=deviceBlock,ext:List<String> = exts):String {
        val sha=MessageDigest.getInstance("SHA-256").digest(ext.joinToString("\n",postfix="\n").toByteArray()).joinToString(""){"%02x".format(it.toInt() and 255)}
        return (native+stages).joinToString("\n")+"\n"+deviceBlock+"PF360_GLXINFO_B_BEGIN\n"+block+"PF360_GLXINFO_B_END\n"+
            "PF360_GLSL_GLES_BEGIN\nOpenGL core profile shading language version string: 4.30\nOpenGL shading language version string: 4.30\nOpenGL ES profile version string: OpenGL ES 3.2 Mesa 22.3.6\nOpenGL ES profile shading language version string: OpenGL ES GLSL ES 3.20\nPF360_GLSL_GLES_END\n"+
            "PF360_GL_EXTENSIONS_META count=${ext.size} sha256=$sha\nPF360_GL_EXTENSIONS_BEGIN\n"+ext.joinToString("\n")+"\nPF360_GL_EXTENSIONS_END\nPF360_ONLY_FIXED_SYNTHETIC_EXECUTABLE\nPF360_D3D_MATRIX_BEGIN\n"+matrix+"\nPF360_D3D_MATRIX_END\n"
    }
    private fun reject(raw:String){assertThrows(IllegalStateException::class.java){DesktopRoute393.requireRoute(raw)}}
    @Test fun syntheticDesktopProofComplete(){DesktopRoute393.requireRoute(report());DesktopRoute393.requireMatrix(report())}
    @Test fun onlyExactDesktopArgs(){assertEquals(listOf("-device","virtio-vga-gl","-display","egl-headless,gl=core"),DesktopRoute393.displayArgs(LibraryVirgl353.displayArgs(true)));assertThrows(IllegalStateException::class.java){DesktopRoute393.displayArgs(LibraryVirgl353.displayArgs(false))}}
    @Test fun retainOriginalGlesGate(){assertThrows(IllegalStateException::class.java){LibraryVirgl353.requireRoute(GraphicsRoute391.scope(report(),true))};reject(report().replace(DesktopRoute393.version,"PF251_ANDROID_QEMU_GL_VERSION=OpenGL ES 3.2 Mesa 25.2.8"))}
    @Test fun nativeEvidenceRequired(){native.forEach{reject(report().replace(it,""))}}
    @Test fun actualSyncAndX11Required(){stages.forEach{reject(report().replace(it,""))}}
    @Test fun duplicateAndConflictFailClosed(){reject(report()+DesktopRoute393.host+"\n");reject(report()+"PF251_ANDROID_QEMU_GL_VERSION=4.5\n");reject(report(deviceBlock.replace("direct rendering: Yes","direct rendering: No")))}
    @Test fun guardAndOrderRequired(){reject(report()+"PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED\n");val raw=report().replace(DesktopRoute393.pixel,"PLACEHOLDER").replace(DesktopRoute393.callback,DesktopRoute393.pixel).replace("PLACEHOLDER",DesktopRoute393.callback);reject(raw)}
    @Test fun derivativeAbsentRejected(){reject(report(ext=exts.filterNot{it=="GL_ARB_derivative_control"}))}
    @Test fun failedFeatureLevelNotSuccessful(){assertThrows(IllegalStateException::class.java){DesktopRoute393.requireMatrix(report().replace("b000:00000000/b000/R/00000000/16","b000:80004005/0000/C/00000000/00"))}}
    @Test fun incorrectPixelsAndInvalidDigestRejected(){assertThrows(IllegalStateException::class.java){DesktopRoute393.requireMatrix(report().replace("b000:00000000/b000/R/00000000/16","b000:00000000/b000/R/00000000/15"))};assertThrows(IllegalStateException::class.java){DesktopRoute393.requireMatrix(report().replace("GL_ARB_texture_storage","GL_ARB_not_real"))}}
}
