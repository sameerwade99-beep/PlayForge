package com.playforge.playforge

/** Exact new desktop route, not a substitute for the original GLES checks.
 * All markers emitted by pinned native engine and fixed app-owned Wine fixture. */
internal object DesktopRoute393 {
    const val host="PF251_ANDROID_QEMU_RENDERER=zink Vulkan 1.3(Adreno (TM) 830 (QUALCOMM_PROPRIETARY))"
    const val version="PF251_ANDROID_QEMU_GL_VERSION=4.6 (Core Profile) Mesa 25.2.8"
    const val pixel="PF392_ANDROID_DESKTOP_DERIVATIVE_PIXEL_OK green=196 other=0"
    const val desktop="PF392_ANDROID_DESKTOP_GL_VERIFIED glsl=4.60 profile=core actual_arb_derivative=1"
    const val callback="PF392_ANDROID_VIRGL_DESKTOP_CALLBACK_SELECTED"
    private const val guestRenderer="OpenGL renderer string: virgl (zink Vulkan 1.3(Adreno (TM) 830 (QUALCOMM_PROPRIETARY)))"
    private const val allPixels="PF360_D3D_MATRIX b000:00000000/b000/R/00000000/16 a100:00000000/a100/R/00000000/16 a000:00000000/a000/R/00000000/16 9300:00000000/9300/R/00000000/16"
    private val nativeStages=listOf(host,version,desktop,"PF256B_NATIVE_CAPABILITY_POLICY=upstream_no_forced_bits","PF251_ANDROID_QEMU_EGL_PIXEL_OK",pixel,callback,"PF251C_VIRGL_CALLBACK_INIT_RESULT=0")
    private val guestStages=listOf("PF353_SOFTWARE_XVFB_STOPPED_AFTER_ORIGINAL_PREFLIGHT","PF250C_GLX_VIRGL_OK","PF353_NATIVE_X11_REFERENCE_PASS","PF353_GAME_ACCELERATED_READY","PF315_GUEST_EXEC_BEGIN")
    private val sync=listOf("PLAYFORGE_FIXED_SYNC_IO_ACTIVE","PLAYFORGE_LARGE_BASE_SYNC_IO_ACTIVE","PLAYFORGE_312_DATA_SYNC_IO_ACTIVE","PLAYFORGE_311_SCRATCH_SYNC_IO_ACTIVE")
    private fun region(lines:List<String>,name:String):List<String>{
        val begin="PF360_${name}_BEGIN";val end="PF360_${name}_END"
        check(lines.count{it==begin}==1 && lines.count{it==end}==1) {"Desktop evidence block missing or duplicate: $name"}
        val a=lines.indexOf(begin);val b=lines.indexOf(end)
        check(a>=0 && b>a) {"Desktop evidence block out of order: $name"}
        return lines.subList(a+1,b)
    }
    fun requireRoute(serial:String) {
        val scope=GraphicsRoute391.scope(serial,true)
        val lines=scope.replace("\r","").lines()
        check(lines.none{it.contains("PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED")}) {"Desktop context ownership rejected"}
        check((nativeStages+guestStages+sync+guestRenderer+"PF353_NATIVE_X11_WINDOW mapped=1 child=1 root_blue=1").all{m->lines.count{it==m}==1}) {"Desktop native/synchronous/guest GPU proof missing or duplicate"}
        check(lines.count{it.startsWith("PF251_ANDROID_QEMU_RENDERER=")}==1 && lines.count{it.startsWith("PF251_ANDROID_QEMU_GL_VERSION=")}==1) {"Conflicting desktop host identity"}
        check(nativeStages.map{lines.indexOf(it)}.let{it==it.sorted()} && guestStages.map{lines.indexOf(it)}.let{it==it.sorted()} && lines.indexOf(nativeStages.last())<lines.indexOf(guestStages.first())) {"Desktop GPU proof order rejected"}
        check(region(lines,"GL_EXTENSIONS").count{it=="GL_ARB_derivative_control"}==1) {"Guest real derivative capability absent"}
    }
    fun requireMatrix(serial:String) {
        check(GraphicsInventory360.report(serial).startsWith("PF360_GRAPHICS_INVENTORY status=COMPLETE ")) {"Bounded graphics inventory incomplete"}
        val lines=serial.replace("\r","").lines()
        check(region(lines,"D3D_MATRIX")==listOf(allPixels)) {"FL11_0 or lower feature level pixel readback not complete"}
    }
    // Only existing reviewed paired args, no arbitrary user command.
    fun displayArgs(old:List<String>):List<String> {
        check(old==listOf("-device","virtio-vga-gl","-display","egl-headless,gl=es")) {"Unexpected original display configuration"}
        return listOf("-device","virtio-vga-gl","-display","egl-headless,gl=core")
    }
    fun report(raw:String):String {
        val lines=raw.replace("\r","").lines()
        return (listOf("PF393 explicit desktop synthetic evidence (not game certification)")+
            lines.filter{it.startsWith("PF392_ANDROID_")||it==host||it==version||it==pixel||it==callback||it=="PF251C_VIRGL_CALLBACK_INIT_RESULT=0"||it=="GL_ARB_derivative_control"||it.startsWith("PF360_D3D_MATRIX ")}.take(32)).joinToString("\n")
    }
}
