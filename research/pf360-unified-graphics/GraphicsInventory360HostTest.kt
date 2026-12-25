package com.playforge.playforge
import org.junit.Assert.*
import org.junit.Test
import java.io.File

class GraphicsInventory360HostTest {
    @Test fun capturesExactRetainedUnifiedHostedGuest() {
        val p=checkNotNull(System.getenv("PF360_HOST_SERIAL_LOG"))
        val raw=File(p).readText()
        val report=GraphicsInventory360.report(raw)
        assertTrue(report.startsWith("PF360_GRAPHICS_INVENTORY status=COMPLETE synthetic_only=true no_game_or_fps=true"))
        assertTrue(report.contains("PF360_GL_EXTENSIONS_META count=274 sha256="))
        assertTrue(report.contains("OpenGL core profile shading language version string: 4.30"))
        assertTrue(report.contains("OpenGL ES profile shading language version string: OpenGL ES GLSL ES 3.20"))
        assertTrue(report.contains("PF360_D3D_MATRIX b000:80004005/0000/C/00000000/00"))
        assertTrue(report.contains("9300:00000000/9300/R/00000000/16"))
        assertFalse(report.contains("PF360_FORBIDDEN_SELECTED_EXEC"))
    }
}
