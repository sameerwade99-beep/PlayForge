package com.playforge.playforge

/** Display-only route choice. Never rewrites a stored path or selects a file. */
internal object SelectedLaunch422 {
    enum class Mode(val graphicsOnly:Boolean,val zinkOnly:Boolean,val desktopOnly:Boolean,val liveOnly:Boolean) {
        SELECTED_ORIGINAL(false,false,false,false),
        GRAPHICS_ORIGINAL(true,false,false,false),
        GRAPHICS_ZINK(true,true,false,false),
        GRAPHICS_DESKTOP(true,false,true,false),
        SELECTED_DESKTOP(false,false,true,false),
        SELECTED_LIVE(false,false,true,true),
        SELECTED_LIVE_ADAPTIVE(false,false,true,true),
        SELECTED_LIVE_KEYBOARD(false,false,true,true),
        SELECTED_LIVE_KEYBOARD_PRIVATE_USER(false,false,true,true),
        SELECTED_LIVE_OPTIMIZED443(false,false,true,true);
        val adaptive435:Boolean get()=this==SELECTED_LIVE_ADAPTIVE||keyboard436
        val keyboard436:Boolean get()=this==SELECTED_LIVE_KEYBOARD||privateUser438
        val privateUser438:Boolean get()=this==SELECTED_LIVE_KEYBOARD_PRIVATE_USER||optimized443
        val optimized443:Boolean get()=this==SELECTED_LIVE_OPTIMIZED443
        fun button():String=if(graphicsOnly)
            "Run graphics test only / فحص الرسوم فقط"
        else "Run selected game / تشغيل اللعبة المختارة"
        fun detail(name:String):String=if(graphicsOnly)
            "Graphics test only: the selected game will NOT run. / اختبار رسومي فقط، لن تعمل اللعبة المختارة."
        else "Selected executable (read-only, offline) / الملف التنفيذي المختار:\n"+name
    }
    fun mode(id:Int,ids:List<Int>):Mode? {
        require(ids.size==Mode.entries.size&&ids.distinct().size==ids.size)
        return Mode.entries.getOrNull(ids.indexOf(id))
    }
    fun basename(path:String):String {
        require(GameStage306.relative(path)==path)
        val leaf=path.substringAfterLast('/')
        require(leaf.endsWith(".exe",ignoreCase=true))
        // Preserve the basename as-is except visibly escape invisible/control
        // characters. Never render directory/URI or alter the execution path.
        val out=StringBuilder()
        var i=0
        while(i<leaf.length){
            val cp=leaf.codePointAt(i)
            val type=Character.getType(cp)
            if(type in setOf(Character.CONTROL.toInt(),Character.FORMAT.toInt(),
                Character.LINE_SEPARATOR.toInt(),Character.PARAGRAPH_SEPARATOR.toInt(),
                Character.SURROGATE.toInt())){
                out.append("[U+").append(cp.toString(16).uppercase(java.util.Locale.ROOT).padStart(4,'0')).append("]")
            }else out.appendCodePoint(cp)
            i+=Character.charCount(cp)
        }
        return out.toString()
    }
}

/** Main-thread-only holder bookkeeping. Android makes keep-screen-on apply
 * only while the Surface is displayed; no wake lock/background service. */
internal class LiveAwake422<T:Any>(private val set:(T,Boolean)->Unit) {
    private var held:T?=null
    fun update(holder:T?,active:Boolean) {
        val next=if(active)holder else null
        if(held===next)return
        val previous=held
        held=null
        if(previous!=null)set(previous,false)
        if(next!=null){set(next,true);held=next}
    }
    fun destroyed(holder:T){
        if(held===holder)held=null
        set(holder,false)
    }
    fun clear(){update(null,false)}
}
