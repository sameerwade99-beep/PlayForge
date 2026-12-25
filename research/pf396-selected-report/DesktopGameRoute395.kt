package com.playforge.playforge

/** Explicit reviewed actual selected-folder desktop path. This is a route
 * proof only, not game/gameplay/FPS or authentication certification. */
internal object DesktopGameRoute395 {
    private const val EXEC="PF315_GUEST_EXEC_BEGIN"
    private const val renderer="virgl (zink Vulkan 1.3(Adreno (TM) 830 (QUALCOMM_PROPRIETARY)))"
    private val native=listOf(DesktopRoute393.host,DesktopRoute393.version,DesktopRoute393.desktop,
        "PF256B_NATIVE_CAPABILITY_POLICY=upstream_no_forced_bits","PF251_ANDROID_QEMU_EGL_PIXEL_OK",
        DesktopRoute393.pixel,DesktopRoute393.callback,"PF251C_VIRGL_CALLBACK_INIT_RESULT=0")
    private val guest=listOf("PF353_SOFTWARE_XVFB_STOPPED_AFTER_ORIGINAL_PREFLIGHT","PF250C_GLX_VIRGL_OK",
        "PF353_NATIVE_X11_WINDOW mapped=1 child=1 root_blue=1","PF353_NATIVE_X11_REFERENCE_PASS","PF353_GAME_ACCELERATED_READY",EXEC)
    private val sync=listOf("PLAYFORGE_FIXED_SYNC_IO_ACTIVE","PLAYFORGE_LARGE_BASE_SYNC_IO_ACTIVE","PLAYFORGE_312_DATA_SYNC_IO_ACTIVE","PLAYFORGE_311_SCRATCH_SYNC_IO_ACTIVE")
    private val gl=linkedMapOf(
        "direct rendering: " to "Yes",
        "    Vendor: " to "Mesa/X.org (0x1af4)",
        "    Device: " to "$renderer (0x1010)",
        "    Version: " to "22.3.6",
        "    Accelerated: " to "yes",
        "    Max core profile version: " to "4.3",
        "    Max compat profile version: " to "4.3",
        "OpenGL vendor string: " to "Mesa/X.org",
        "OpenGL renderer string: " to renderer,
        "OpenGL core profile version string: " to "4.3 (Core Profile) Mesa 22.3.6",
        "OpenGL version string: " to "4.3 (Compatibility Profile) Mesa 22.3.6",
        "OpenGL core profile shading language version string: " to "4.30",
        "OpenGL shading language version string: " to "4.30")
    fun requireSelection(graphics:Boolean,zink:Boolean,desktop:Boolean,selectedSource:Boolean){
        check(!(zink&&desktop) && (!zink||graphics) && (graphics!=selectedSource) &&
            (!desktop||graphics||selectedSource)) { "Unreviewed desktop/direct selection" }
    }
    /** Compact selected-client diagnostic, not trusted game compatibility evidence.
     * Keep original full capture; this is shown before large report sections.
     * Only already separated, printable Wine messagebox traces are surfaced. */
    fun conciseReport(raw:String):String {
        if(raw.length>4*1024*1024)return "PF396_SELECTED_DIAGNOSTIC_OUT_OF_BOUNDS"
        val lines=raw.replace("\r","").lines()
        val markers=listOf("PF315_GUEST_EXEC_BEGIN","PF315_GUEST_WINESERVER_DRAINED")
        val exit=lines.filter { it.startsWith("PF315_GUEST_PROCESS_EXIT=") }.singleOrNull()?.takeIf { Regex("PF315_GUEST_PROCESS_EXIT=[0-9]{1,3}").matches(it) }
        val dialog=lines.filter { it.startsWith("PF354_WINE_DIALOG: ") }
        val dialogText=dialog.filter {
            it.length<=420 && it.all { c->c in ' '..'~' } &&
            Regex("PF354_WINE_DIALOG: [0-9]+[.][0-9]+:[0-9a-fA-F]+:trace:msgbox:MSGBOX_OnInit L\\\".*\\\"").matches(it)
        }.take(12)
        val ordered=(native+guest).map { m->m.substringBefore('=')+":"+lines.indexOf(m)+"x"+lines.count{it==m} }
        return buildString {
            append("PF396_SELECTED_DESKTOP_DIAGNOSTIC_NOT_GAME_CERTIFICATION\n")
            append((exit?:"PF315_GUEST_PROCESS_EXIT=unverified")+"\n")
            append(markers.joinToString(" "){it+"="+(lines.count{l->l==it}==1)}+"\n")
            append("PF396_SELECTED_ROUTE_MARKER_POSITIONS "+ordered.joinToString(" ")+"\n")
            append("PF396_SELECTED_REPORTED_MSGBOX_TEXT count="+dialogText.size+" observed="+dialog.size+"\n")
            dialogText.forEach { append(it+"\n") }
            if(dialogText.isEmpty())append("No captured messagebox text; exit alone does not identify the reason.\n")
        }
    }
    fun requireRoute(raw:String,serial:String) {
        check(raw.length<=4*1024*1024 && serial.length<=4*1024*1024){"Desktop game evidence exceeds reviewed bounds"}
        val lines=serial.replace("\r","").lines()
        check(lines.none { it.contains("PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED") }) {"Desktop ownership rejected"}
        check(lines.none { it=="PF360_ONLY_FIXED_SYNTHETIC_EXECUTABLE" || it=="PF360_D3D_MATRIX_BEGIN" }) {"Synthetic report cannot certify selected-game route"}
        check((native+guest+sync).all { m -> lines.count { it==m }==1 }) {"Desktop game route markers missing or duplicate"}
        check(native.map(lines::indexOf).let{it==it.sorted()} && guest.map(lines::indexOf).let{it==it.sorted()} &&
            lines.indexOf(DesktopRoute393.pixel)<lines.indexOf(guest.first()) &&
            lines.indexOf(native.last())<lines.indexOf("PF250C_GLX_VIRGL_OK")) {"Desktop game route order"}
        // VirGL may initialize eagerly or on the guest DRM/Xorg open after Xvfb stops.
        // Both must complete before actual guest GLX evidence; never reorder raw markers.
        check(lines.count{it.startsWith("PF251_ANDROID_QEMU_RENDERER=")}==1 && lines.count{it.startsWith("PF251_ANDROID_QEMU_GL_VERSION=")}==1) {"Conflicting desktop game host"}
        // Only the trusted guest's pre-execution GLX output is evidence. No
        // executable-supplied renderer strings or arbitrary game log content.
        val start=lines.indexOf(guest.first());val end=lines.indexOf("PF250C_GLX_VIRGL_OK")
        check(start in 0 until end && end<lines.indexOf(EXEC)) {"Desktop game GLX bounds"}
        val region=lines.subList(start+1,end)
        check(region.size<=512 && region.sumOf{it.length+1}<=64*1024) {"Desktop game GLX evidence bounds"}
        for((prefix,value) in gl){
            check(region.filter{it.startsWith(prefix)}==listOf(prefix+value)) {"Unverified desktop guest field: $prefix"}
            check(lines.filter{it.startsWith(prefix)}==listOf(prefix+value)) {"Conflicting desktop guest field: $prefix"}
        }
        val rawLines=raw.replace("\r","").lines()
        val rawExec=rawLines.indexOf(EXEC)
        val rawGlx=rawLines.indexOf("PF250C_GLX_VIRGL_OK")
        check(rawGlx in 1 until rawExec && rawLines.count{it==EXEC}==1 && rawLines.count{it=="PF250C_GLX_VIRGL_OK"}==1) {"Desktop callback pre-execution boundary"}
        for(prefix in listOf("PF394_DESKTOP_OWNER_BOUND","PF394_DESKTOP_VIRGL_INIT_BEGIN","PF394_DESKTOP_VIRGL_INIT_RETURN")) {
            val indices=rawLines.indices.filter{rawLines[it].startsWith(prefix)}
            check(indices.size==1 && indices.single()<rawGlx) {"Desktop callback marker outside trusted pre-execution boundary"}
        }
        DesktopCallbackEvidence394.requireProof(raw)
    }
}
