package com.playforge.playforge
/** Count only successfully written KEY responses, never entered characters. */
internal object KeyboardEvidence436 {
    data class Snapshot(val printable:Long,val backspace:Long,val enter:Long){
        val total:Long get()=printable+backspace+enter
        fun report()="PF436_ANDROID_KEYBOARD_SENT_COUNTS keys=$total printable=$printable backspace=$backspace enter=$enter no_text_logged=1"
    }
    class Counts{
        private var printable=0L
        private var backspace=0L
        private var enter=0L
        @Synchronized fun accept(code:Int){
            check(KeyboardQueue436.allowed(code)&&printable+backspace+enter<48000)
            when(code){8->backspace++;13->enter++;else->printable++}
        }
        @Synchronized fun snapshot()=Snapshot(printable,backspace,enter)
    }
    fun verify(raw:String,frames:Long,taps:Long,actual:Snapshot){
        check(raw.length<=16*1024*1024&&frames in 1..48000&&taps in 0..frames)
        check(listOf(actual.printable,actual.backspace,actual.enter).all{it in 0..frames}&&actual.total+taps<frames)
        val lines=raw.lines().map{it.removeSuffix("\r")}
        fun one(prefix:String):Int{
            val indexes=lines.indices.filter{lines[it].startsWith(prefix)}
            check(indexes.size==1){"Missing/duplicate keyboard proof"}
            return indexes.single()
        }
        val production=one("PF435_PRODUCTION_PFA4_ADAPTIVE_FRAME_BOUND")
        val marker=one("PF436_KEYBOARD_CONTROL_PFK2_ASCII_ONLY")
        check(lines[marker]=="PF436_KEYBOARD_CONTROL_PFK2_ASCII_ONLY")
        val ready=one("PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720")
        val modes=one("PF435_MODE_COUNTS ")
        val count=one("PF436_KEYBOARD_COUNTS ")
        val rows=one("PF425_DIRTY_ROWS ")
        check(listOf(production,marker,ready,modes,count,rows).zipWithNext().all{(a,b)->a<b})
        val match=checkNotNull(Regex("PF436_KEYBOARD_COUNTS keys=([0-9]{1,7}) printable=([0-9]{1,7}) backspace=([0-9]{1,7}) enter=([0-9]{1,7})").matchEntire(lines[count]))
        val (keys,printable,backspace,enter)=match.groupValues.drop(1).map{it.toLong()}
        check(keys==actual.total&&printable==actual.printable&&backspace==actual.backspace&&enter==actual.enter){"Guest/ACKed keyboard counts mismatch"}
    }
}
