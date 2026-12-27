package com.playforge.playforge

/** Guest-side raw snapshot counts, reconciled against actual ACKed PFA4 modes.
 * Bounded aggregate evidence only, not display or gameplay FPS. */
internal object RawEvidence443 {
    private const val LIMIT=2_400_000_000_000L
    fun verify(raw:String,frames:Long,actual:AdaptiveScreenEvidence435.Counts,changed:Long) {
        check(raw.length<=16*1024*1024&&frames in 1..48000&&actual.modes().sum()==frames)
        check(changed in 0..(frames-actual.flatKey)*240)
        val lines=raw.lines().map{it.removeSuffix("\r")}
        fun one(prefix:String,rx:Regex):Pair<Int,MatchResult> {
            val ix=lines.indices.filter{lines[it].startsWith(prefix)}
            check(ix.size==1){"Missing/duplicate optimized raw evidence"}
            return ix.single() to checkNotNull(rx.matchEntire(lines[ix.single()])){"Malformed optimized raw evidence"}
        }
        fun exact(s:String)=one(s,Regex(Regex.escape(s))).first
        fun MatchResult.numbers()=groupValues.drop(1).map{checkNotNull(it.toLongOrNull())}
        val key=exact("PF439_KEYBOARD_CONTROL_PFK3_ASCII_ESCAPE_ONLY")
        val marker=exact("PF443_RAW_ACKED_BGRX_CHANGED_RGB")
        val ready=exact("PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720")
        val stageRx=Regex("PF435_STAGE tree_static n=[0-9]{1,7} sum_ns=[0-9]{1,13} min_ns=[0-9]{1,13} max_ns=[0-9]{1,13}")
        val finalMode=one("PF435_STAGE tree_static ",stageRx).first
        val (capIndex,cap)=one("PF435_STAGE capture ",Regex("PF435_STAGE capture n=([0-9]{1,7}) sum_ns=([0-9]{1,13}) min_ns=([0-9]{1,13}) max_ns=([0-9]{1,13})"))
        check(cap.numbers()[0]==frames)
        val (countIndex,c)=one("PF443_RAW_COUNTS ",Regex("PF443_RAW_COUNTS frames=([0-9]{1,7}) raw_static=([0-9]{1,7}) raw_padding_only=([0-9]{1,7}) converted_tiles=([0-9]{1,8})"))
        val(n,static,padding,converted)=c.numbers()
        check(n==frames&&static in 0..frames&&padding in 0..frames)
        check(static+padding==actual.flatStatic+actual.treeStatic)
        check(converted in (240*actual.flatKey+changed+padding)..(240*(frames-static))){"Optimized raw tile counts mismatch"}
        val indexes=mutableListOf(key,marker,ready,capIndex,finalMode,countIndex)
        val names=listOf("transfer","snapshot","prepare","commit")
        val sums=mutableListOf<Long>()
        check(lines.count{it.startsWith("PF443_STAGE ")}==names.size)
        for(name in names){
            val (i,m)=one("PF443_STAGE $name ",Regex("PF443_STAGE $name n=([0-9]{1,7}) sum_ns=([0-9]{1,13}) min_ns=([0-9]{1,13}) max_ns=([0-9]{1,13})"))
            val(num,sum,min,max)=m.numbers()
            check(num==if(name=="commit")frames-1 else frames)
            check(sum in 0..LIMIT&&min in 0..LIMIT&&max in min..LIMIT)
            check(if(num==0L)sum==0L&&min==0L&&max==0L else sum>=num*min&&sum<=num*max&&sum>=max)
            sums.add(sum);indexes.add(i)
        }
        check(sums.take(3).sum()==cap.numbers()[1]){"Raw capture stage sum mismatch"}
        indexes.add(one("PF435_CAPTURE_PACING ",Regex("PF435_CAPTURE_PACING frames=[0-9]{1,7} min_start_gap_ns=[0-9]{1,19} backend=shm")).first)
        check(indexes.zipWithNext().all{(a,b)->a<b}){"Optimized raw marker ordering mismatch"}
    }
}
