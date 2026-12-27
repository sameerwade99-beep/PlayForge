package com.playforge.playforge

/** Explicit opaque palette independent of Android Activity/Dialog night theme.
 * No mode selection or launch logic in this UI-only helper. */
internal object DirectChoiceStyle394 {
    val background=0xff101827.toInt()
    val foreground=0xfff4f8ff.toInt()
    val selected=0xff78dcff.toInt()
    val unselected=0xffd2e4fb.toInt()
    val disabled=0xffa0aec2.toInt()
    fun contrast(a:Int,b:Int):Double {
        fun linear(c:Int):Double {
            val v=c/255.0
            return if(v<=0.04045)v/12.92 else Math.pow((v+0.055)/1.055,2.4)
        }
        fun luminance(c:Int)=0.2126*linear((c ushr 16) and 255)+0.7152*linear((c ushr 8) and 255)+0.0722*linear(c and 255)
        val x=luminance(a); val y=luminance(b)
        return (maxOf(x,y)+0.05)/(minOf(x,y)+0.05)
    }
    fun content(group:android.widget.RadioGroup,buttons:List<android.widget.RadioButton>):android.widget.ScrollView {
        check(buttons.size in 4..10 && buttons.all{it.parent===group} && buttons.map{it.id}.distinct().size==buttons.size)
        fun dp(n:Int)=(n*group.resources.displayMetrics.density+0.5f).toInt()
        group.setBackgroundColor(background)
        group.setPadding(dp(12),dp(8),dp(12),dp(8))
        val tint=android.content.res.ColorStateList(
            arrayOf(intArrayOf(-android.R.attr.state_enabled),intArrayOf(android.R.attr.state_checked),intArrayOf()),
            intArrayOf(disabled,selected,unselected))
        buttons.forEach { button->
            button.setTextColor(foreground)
            button.buttonTintList=tint
            button.textSize=16f
            button.isSingleLine=false
            button.minHeight=dp(48)
            button.setPadding(dp(4),dp(6),dp(4),dp(6))
        }
        return android.widget.ScrollView(group.context).apply {
            setBackgroundColor(DirectChoiceStyle394.background)
            isFillViewport=false
            addView(group,android.widget.FrameLayout.LayoutParams(
                android.view.ViewGroup.LayoutParams.MATCH_PARENT,android.view.ViewGroup.LayoutParams.WRAP_CONTENT))
        }
    }
}
