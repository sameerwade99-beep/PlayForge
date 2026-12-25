package com.playforge.playforge

import java.security.MessageDigest

/** PF360 research report only; never claims game or device compatibility. */
internal object GraphicsInventory360 {
    private const val MAX_RAW=4*1024*1024
    private val extension=Regex("""GL_(ARB|EXT|NV)_[A-Za-z0-9_]{1,112}""")
    private val extMeta=Regex("""PF360_GL_EXTENSIONS_META count=([1-9][0-9]{0,3}) sha256=([0-9a-f]{64})""")
    private val requested=listOf("b000","a100","a000","9300")
    private val part=Regex("""([0-9a-f]{4}):([0-9a-f]{8})/([0-9a-f]{4})/([CFTVSMR])/([0-9a-f]{8})/([0-9]{2})""")
    private val link=Regex("""PF348_LINK seq=([0-9]{1,10}) status=([01]) program=([0-9]{1,10}) egl_client=(-1|[0-3]) desktop=([01]) version=([0-9]{1,3}) draw=(-1|[0-9]{1,3}) attach=(-1|[0-9]{1,3}) dual_ext=([01]) dual=(-1|[0-9]{1,3}) gl=([ -~]{1,112}) glsl=([ -~]{1,96})""")
    private val basicPrefixes=listOf("name of display: ","display: ","direct rendering: ","Extended renderer info (GLX_MESA_query_renderer):",
        "    Vendor: ","    Device: ","    Version: ","    Accelerated: ","    Video memory: ","    Unified memory: ","    Preferred profile: ",
        "    Max core profile version: ","    Max compat profile version: ","    Max GLES1 profile version: ","    Max GLES[23] profile version: ",
        "OpenGL vendor string: ","OpenGL renderer string: ","OpenGL core profile version string: ","OpenGL core profile shading language version string: ",
        "OpenGL core profile context flags: ","OpenGL core profile profile mask: ","OpenGL version string: ","OpenGL shading language version string: ",
        "OpenGL context flags: ","OpenGL profile mask: ","OpenGL ES profile version string: ","OpenGL ES profile shading language version string: ")
    private val glslPrefixes=listOf("OpenGL core profile shading language version string: ","OpenGL shading language version string: ",
        "OpenGL ES profile version string: ","OpenGL ES profile shading language version string: ","OpenGL ES profile extensions:")
    // Explicit known capability warnings only; not general Wine/shader log forwarding.
    private val graphicsWarning=Regex("""PF354_GRAPHICS_ERROR: *[0-9]+\.[0-9]+:[0-9a-fA-F]+:(?:warn|err):(?:wgl|d3d):(?:egldrv_context_create Context creation failed \(error 0x[0-9a-fA-F]+\)\.|context_create_wgl_attribs Failed to create a WGL context with wglCreateContextAttribsARB, last error 0x[0-9a-fA-F]+\.|wined3d_adapter_gl_init Couldn't create an OpenGL [0-9]+\.[0-9]+ context, trying fallback to a lower version\.|wined3d_adapter_init_(?:gl_caps|limits) Disabling [A-Z]+_[a-zA-Z0-9_]+(?: because [A-Z]+_[a-zA-Z0-9_]+ is not supported)?\.)""")
    private fun asciiSafe(s:String,limit:Int=320):Boolean=s.length<=limit && s.all { it in ' '..'~' } &&
        !s.contains("/data/") && !s.contains("/home/") && !s.contains("/mnt/") && !s.contains("\\")
    private fun digest(text:String):String=MessageDigest.getInstance("SHA-256").digest(text.toByteArray(Charsets.UTF_8))
        .joinToString("") { "%02x".format(it.toInt() and 255) }
    private data class Region(val start:Int,val end:Int,val lines:List<String>)
    private fun region(lines:List<String>,name:String,maxLines:Int,maxBytes:Int):Region? {
        val first="PF360_${name}_BEGIN";val last="PF360_${name}_END"
        if(lines.count { it==first }!=1 || lines.count { it==last }!=1)return null
        val a=lines.indexOf(first);val b=lines.indexOf(last)
        if(a>=b || b-a-1>maxLines)return null
        val region=lines.subList(a+1,b)
        if(region.sumOf { it.length+1 }>maxBytes)return null
        return Region(a,b,region)
    }
    private fun validMatrix(s:String):Boolean {
        if(!s.startsWith("PF360_D3D_MATRIX ") || s.length>255)return false
        val rows=s.substringAfter(' ').split(' ')
        if(rows.size!=requested.size)return false
        return rows.zip(requested).all { (row,req)->
            val m=part.matchEntire(row) ?: return@all false
            if(m.groupValues[1]!=req)return@all false
            val hr=m.groupValues[2].toLong(16);val actual=m.groupValues[3];val stage=m.groupValues[4]
            val read=m.groupValues[5].toLong(16);val green=m.groupValues[6].toInt()
            if(green !in 0..16)return@all false
            when {
                hr>=0x80000000L -> stage=="C" && read==0L && green==0
                hr==0L && stage=="F" && actual!=req -> read==0L && green==0
                hr==0L && actual==req -> if(stage=="R") read==0L else stage in listOf("T","V","S","M") && read>=0x80000000L && green==0
                else -> false
            }
        }
    }
    fun report(raw:String):String {
        if(raw.length>MAX_RAW)return "PF360_GRAPHICS_INVENTORY status=INCOMPLETE reason=RAW_LIMIT\nPF360_NATIVE_LINK_TRACE status=INCOMPLETE"
        val lines=raw.replace("\r","").split('\n')
        val b=region(lines,"GLXINFO_B",64,8192)
        val g=region(lines,"GLSL_GLES",24,4096)
        val e=region(lines,"GL_EXTENSIONS",1024,65536)
        val m=region(lines,"D3D_MATRIX",1,512)
        val reasons=mutableListOf<String>()
        val basicOk=b!=null && b.lines.all { it.isEmpty() || (asciiSafe(it)&&basicPrefixes.any { prefix -> it.startsWith(prefix) }) } &&
            b.lines.any { it.startsWith("OpenGL renderer string: virgl") } && b.lines.any { it.startsWith("OpenGL version string: ") }
        if(!basicOk)reasons.add("GLX_BASIC")
        val glslOk=g!=null && g.lines.isNotEmpty() && g.lines.all { asciiSafe(it)&&glslPrefixes.any { prefix -> it.startsWith(prefix) } }
        if(!glslOk)reasons.add("GLSL_GLES")
        val metas=lines.filter { it.startsWith("PF360_GL_EXTENSIONS_META ") }
        val meta=metas.singleOrNull()?.let(extMeta::matchEntire)
        val extOk=e!=null && meta!=null && e.lines.isNotEmpty() &&
            e.lines.all { extension.matches(it) } && e.lines==e.lines.distinct().sorted() &&
            e.lines.size==meta.groupValues[1].toInt() &&
            digest(e.lines.joinToString("\n",postfix="\n"))==meta.groupValues[2] &&
            lines.indexOf(metas.single())<e.start
        if(!extOk)reasons.add("EXTENSIONS_HASH_COUNT")
        val matrixOk=m!=null && m.lines.size==1 && validMatrix(m.lines.single())
        if(!matrixOk)reasons.add("D3D_MATRIX")
        if(b!=null&&g!=null&&e!=null&&m!=null&&!(b.end<g.start&&g.end<e.start&&e.end<m.start))reasons.add("ORDER")
        val fixed=lines.count { it=="PF360_ONLY_FIXED_SYNTHETIC_EXECUTABLE" }==1
        if(!fixed)reasons.add("SYNTHETIC_ENTRY")
        val nativeRaw=lines.filter { it.startsWith("PF348_LINK ") }
        val matched=nativeRaw.mapNotNull { line ->
            if(!asciiSafe(line,420))null else link.matchEntire(line)
        }
        val nativeComplete=nativeRaw.isNotEmpty() && nativeRaw.size<=48 && matched.size==nativeRaw.size &&
            matched.all { (it.groupValues[1].toIntOrNull() ?: -1) in 0..23 } &&
            matched.map { it.groupValues[2]+":"+it.groupValues[1] }.distinct().size==matched.size &&
            matched.groupBy { it.groupValues[2] }.values.all { it.size<=24 }
        val errors=lines.count { it.startsWith("PF351_LINK_ERROR") }
        val warn=lines.filter { it.length<=320 && graphicsWarning.matches(it) }.distinct()
        val result=mutableListOf("PF360_GRAPHICS_INVENTORY status=${if(reasons.isEmpty()) "COMPLETE" else "INCOMPLETE"}"+
            if(reasons.isEmpty()) " synthetic_only=true no_game_or_fps=true" else " reason="+reasons.joinToString(","))
        result.add("PF360_NATIVE_LINK_TRACE status=${when { nativeComplete -> "OBSERVED"; nativeRaw.isEmpty() -> "UNAVAILABLE"; else -> "INCOMPLETE" }} records=${nativeRaw.size} link_error_records=$errors")
        if(nativeComplete)result.addAll(nativeRaw)
        if(basicOk){result.add("PF360_GLXINFO_B_BEGIN");result.addAll(checkNotNull(b).lines);result.add("PF360_GLXINFO_B_END")}
        if(glslOk){result.add("PF360_GLSL_GLES_BEGIN");result.addAll(checkNotNull(g).lines);result.add("PF360_GLSL_GLES_END")}
        if(extOk){result.add(metas.single());result.add("PF360_GL_EXTENSIONS_BEGIN");result.addAll(checkNotNull(e).lines);result.add("PF360_GL_EXTENSIONS_END")}
        if(matrixOk){result.add("PF360_D3D_MATRIX_BEGIN");result.addAll(checkNotNull(m).lines);result.add("PF360_D3D_MATRIX_END")}
        result.add("PF360_GRAPHICS_WARNING_COUNT observed=${warn.size} retained=${minOf(warn.size,24)}")
        result.addAll(warn.take(24))
        return result.joinToString("\n")
    }
}
