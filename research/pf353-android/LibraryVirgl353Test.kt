package com.playforge.playforge

import org.junit.Assert.*
import org.junit.Test

class LibraryVirgl353Test {
    @Test fun explicitRouteAndFixtureProfileMatrix() {
        for (imported in listOf(false,true)) for (worker in listOf(false,true))
            for (accel in listOf(false,true)) for (fixture in listOf(false,true)) {
                val expected = (!accel || (imported && worker)) && (!fixture || accel)
                assertEquals(expected, runCatching { LibraryVirgl353.requireProfile(imported,worker,accel,fixture) }.isSuccess)
            }
        assertEquals(listOf("-display","none"),LibraryVirgl353.displayArgs(false))
        assertEquals(listOf("-device","virtio-vga-gl","-display","egl-headless,gl=es"),LibraryVirgl353.displayArgs(true))
    }
    private val route=listOf(
        "PF251_ANDROID_QEMU_RENDERER=Adreno (TM) 830",
        "PF251_ANDROID_QEMU_GL_VERSION=OpenGL ES 3.2",
        "PF251_ANDROID_QEMU_EGL_PIXEL_OK",
        "PF353_SOFTWARE_XVFB_STOPPED_AFTER_ORIGINAL_PREFLIGHT",
        "PF251C_VIRGL_CALLBACK_INIT_RESULT=0",
        "OpenGL renderer string: virgl (Adreno (TM) 830)",
        "PF250C_GLX_VIRGL_OK",
        "PF353_NATIVE_X11_WINDOW mapped=1 child=1 root_blue=1",
        "PF353_NATIVE_X11_REFERENCE_PASS",
        "PF353_GAME_ACCELERATED_READY",
        "PF315_GUEST_EXEC_BEGIN"
    ).joinToString("\n")
    @Test fun routeEvidenceActualHardwareAndOrderedGuestStages() {
        LibraryVirgl353.requireRoute(route)
        LibraryVirgl353.requireRoute(route.replace("\n","\r\n"))
        for (bad in listOf(
            route.replace("Adreno (TM) 830","llvmpipe"),
            route.replace("PF251_ANDROID_QEMU_EGL_PIXEL_OK","PF318_APP_LOG: PF251_ANDROID_QEMU_EGL_PIXEL_OK"),
            route+"\nPF250C_GLX_VIRGL_OK",
            route.replace("PF353_NATIVE_X11_REFERENCE_PASS","PF353_NATIVE_X11_REFERENCE_FAIL"),
            route.replace("PF353_GAME_ACCELERATED_READY\nPF315_GUEST_EXEC_BEGIN","PF315_GUEST_EXEC_BEGIN\nPF353_GAME_ACCELERATED_READY"),
            route.replace("OpenGL renderer string: virgl","OpenGL renderer string: llvmpipe"),
            route.replace("root_blue=1","root_blue=0")
        )) assertTrue(runCatching { LibraryVirgl353.requireRoute(bad) }.isFailure)
    }
    private val fixture = (listOf(
        "PF324_GUEST_X11_OBSERVATION=5 x11=ok root=1280x800 children=12 scanned=12 mapped=1 samples=576 fnv64=f8aa936a00258169 green=132 red=0 comm_matches=1 comm_ticks=550 tck=100",
        "PF324_GUEST_X11_OBSERVATION=8 x11=ok root=1280x800 children=12 scanned=12 mapped=1 samples=576 fnv64=90003532f503cab1 green=0 red=132 comm_matches=1 comm_ticks=800 tck=100",
        "PF353_FIXTURE_REPORT_BEGIN"
    ) + listOf(
        "PF353_PHASE D3D_CREATE_DEVICE a=0 b=37632",
        "PF353_PHASE D3D_STAGING_READBACK a=0 b=16",
        "PF353_PHASE D3D_PRESENT a=0 b=0",
        "PF353_PHASE D3D_STAGING_READBACK a=1 b=16",
        "PF353_PHASE D3D_PRESENT a=1 b=0",
        "PF353_PHASE D3D_EXIT a=0 b=1",
        "PF353_D3D11_GREEN_READBACK_16_16",
        "PF353_D3D11_RED_READBACK_16_16",
        "PF353_WIN32_LEFT_CLICK_RECEIVED"
    ).map { "PF353_FIXTURE_REPORT: $it" } + listOf("PF353_FIXTURE_REPORT_END")).joinToString("\n")
    @Test fun fixtureRequiresRealPresentPixelsClickAndVisibleColors() {
        LibraryVirgl353.requireFixture(fixture,0)
        assertTrue(runCatching { LibraryVirgl353.requireFixture(fixture,23) }.isFailure)
        val bad=listOf(
            fixture.replace("b=37632","b=40960"),
            fixture.replace("D3D_PRESENT a=1 b=0","D3D_PRESENT a=1 b=-1"),
            fixture.replace("D3D_STAGING_READBACK a=1 b=16","D3D_STAGING_READBACK a=1 b=0"),
            fixture.replace("PF353_WIN32_LEFT_CLICK_RECEIVED","MISSING_CLICK"),
            fixture.replace("green=132","green=0"),
            fixture.replace("red=132","red=0"),
            fixture.replace("mapped=1","mapped=0"),
            fixture.replace("PF353_FIXTURE_REPORT_END","PF353_FIXTURE_REPORT_MISSING=pf353-click.txt\nPF353_FIXTURE_REPORT_END"),
            fixture.replace("PF353_FIXTURE_REPORT: PF353_D3D11_RED_READBACK_16_16","PF318_APP_LOG: PF353_FIXTURE_REPORT: PF353_D3D11_RED_READBACK_16_16")
        )
        for (x in bad) assertTrue(runCatching { LibraryVirgl353.requireFixture(x,0) }.isFailure)
    }
    @Test fun reportingDoesNotPromoteApplicationOutput() {
        val report=LibraryVirgl353.report(route+"\n"+fixture+"\nPF318_APP_LOG: PF353_FIXTURE_REPORT: fake",true)
        assertTrue(report.contains("Adreno"))
        assertTrue(report.contains("PF353_WIN32_LEFT_CLICK_RECEIVED"))
        assertFalse(report.contains("fake"))
        assertFalse(LibraryVirgl353.report(fixture,false).contains("PF353_WIN32_LEFT_CLICK_RECEIVED"))
    }
}
