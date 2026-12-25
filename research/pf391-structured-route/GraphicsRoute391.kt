package com.playforge.playforge

/** Only the synthetic PF360 report has a separately bounded, authoritative GLX block.
 * A legacy unscoped GLX copy may agree with it; conflicting or repeated copies fail closed.
 * Legacy normal game/fixture validation remains LibraryVirgl353.requireRoute unchanged. */
internal object GraphicsRoute391 {
    private const val BEGIN="PF360_GLXINFO_B_BEGIN"
    private const val END="PF360_GLXINFO_B_END"
    private const val RENDER="OpenGL renderer string: "
    private const val GL="OpenGL version string: "
    private const val CORE="OpenGL core profile version string: "
    private const val ZINK="virgl (zink Vulkan 1.3(Adreno (TM) 830 (QUALCOMM_PROPRIETARY)))"
    private val mandatory=listOf("direct rendering: ","    Device: ","    Version: ","    Accelerated: ",
        "    Max core profile version: ","    Max compat profile version: ","OpenGL vendor string: ",RENDER,GL)
    private val optional=listOf(CORE,"OpenGL core profile shading language version string: ",
        "OpenGL shading language version string: ","OpenGL ES profile version string: ",
        "OpenGL ES profile shading language version string: ","    Vendor: ","    Max GLES1 profile version: ","    Max GLES[23] profile version: ")
    fun scope(serial:String,zink:Boolean):String {
        check(serial.length<=4*1024*1024) {"Synthetic GPU evidence exceeds reviewed bounds"}
        val lines=serial.replace("\r","").split('\n')
        check(lines.count{it==BEGIN}==1 && lines.count{it==END}==1) {"Missing or duplicate structured GPU block"}
        val a=lines.indexOf(BEGIN);val b=lines.indexOf(END)
        check(a>=0 && b>a && b-a-1 in 1..64) {"Structured GPU block order/size rejected"}
        val block=lines.subList(a+1,b)
        check(block.sumOf{it.length+1}<=8192 && block.all{it.length<=320 && it.all{ch->ch in ' '..'~'}}) {"Structured GPU block bytes rejected"}
        val outside=lines.filterIndexed{i,_->i<a||i>b}
        val found=linkedMapOf<String,String>()
        for(prefix in mandatory+optional) {
            val selected=block.filter{it.startsWith(prefix)}
            check(selected.size<=1 && (prefix !in mandatory || selected.size==1)) {"Missing or duplicate structured GPU evidence: $prefix"}
            val copies=outside.filter{it.startsWith(prefix)}
            // Exact historical glxinfo copy, plus GLSL/GLES summary when applicable.
            val maxCopies=if(prefix.contains("shading language") || prefix=="OpenGL ES profile version string: ")2 else 1
            check(copies.size<=maxCopies && copies.all{selected.singleOrNull()==it}) {"Conflicting or repeated unscoped GPU evidence: $prefix"}
            if(selected.isNotEmpty())found[prefix]=selected.single().substring(prefix.length)
        }
        fun requireField(key:String,value:String){check(found[key]==value){"Unexpected structured GPU value: $key"}}
        val renderer=checkNotNull(found[RENDER])
        check(renderer.startsWith("virgl",ignoreCase=true) && renderer.length<=256 &&
            listOf("llvmpipe","softpipe","swiftshader","software").none{renderer.contains(it,ignoreCase=true)}) {"Structured hardware VirGL renderer not verified"}
        requireField("direct rendering: ","Yes")
        requireField("    Accelerated: ","yes")
        requireField("    Device: ",renderer+" (0x1010)")
        requireField("    Version: ","22.3.6")
        check(found[GL]?.let{Regex("""[0-9]+\.[0-9]+(?: \([ -~]{1,40}\))? Mesa 22\.3\.6""").matches(it)}==true) {"Structured guest GL version rejected"}
        if(zink){
            requireField(RENDER,ZINK)
            requireField("    Vendor: ","Mesa/X.org (0x1af4)")
            requireField("OpenGL vendor string: ","Mesa/X.org")
            requireField(CORE,"4.3 (Core Profile) Mesa 22.3.6")
            requireField(GL,"4.3 (Compatibility Profile) Mesa 22.3.6")
            requireField("    Max core profile version: ","4.3")
            requireField("    Max compat profile version: ","4.3")
            requireField("OpenGL core profile shading language version string: ","4.30")
            requireField("OpenGL shading language version string: ","4.30")
            requireField("    Max GLES[23] profile version: ","3.2")
            requireField("OpenGL ES profile version string: ","OpenGL ES 3.2 Mesa 22.3.6")
        }
        // Old route parser needs one renderer string. Keep the scoped one, every
        // native marker, all guest stage lines and their exact order. Only remove
        // the already checked exact unscoped renderer, never arbitrary evidence.
        return lines.filterIndexed{i,line->(i in a..b)||!line.startsWith(RENDER)}.joinToString("\n")
    }
}
