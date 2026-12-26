package com.playforge.playforge

/** Scoped trusted reporter aggregate validation; not measured game or scanout FPS.
 * The old production isolation, pacing, result and cleanup gates remain mandatory. */
internal object ProductionScreen425 {
    private const val MAX_NS=3_600_000_000_000L
    private val stageNames=listOf("capture","compare","hash","hash_fresh","hash_reuse","send","ack","pace")
    private data class Stage(val n:Long,val sum:Long,val min:Long,val max:Long)
    fun verify(raw:String,frames:Long) {
        check(frames in 1L..48_000L){"PF425 frame cap exceeded"}
        ProductionScreen421.verify(raw,frames)
        val lines=raw.lines()
        fun unique(prefix:String,re:Regex):Pair<Int,MatchResult> {
            val matches=lines.indices.filter{lines[it].startsWith(prefix)}
            check(matches.size==1){"Missing/duplicate PF425 aggregate marker"}
            val index=matches.single()
            return index to checkNotNull(re.matchEntire(lines[index])){"Invalid PF425 aggregate marker"}
        }
        fun MatchResult.numbers()=groupValues.drop(1).map{checkNotNull(it.toLongOrNull())}
        val (countIndex,countMatch)=unique("PF425_SHA_FRAME_COUNTS ",Regex("PF425_SHA_FRAME_COUNTS fresh=([0-9]{1,7}) reused_zero=([0-9]{1,7}) key=([0-9]{1,7}) dynamic=([0-9]{1,7})"))
        val (fresh,reused,key,dynamic)=countMatch.numbers()
        check(listOf(fresh,reused,key,dynamic).all{it in 0..frames} && key>=1L && fresh==key+dynamic && fresh+reused==frames){"PF425 frame counts inconsistent"}
        val (_,done)=unique("PF416_GUEST_SCREEN_STREAM_DONE ",Regex("PF416_GUEST_SCREEN_STREAM_DONE frames=([0-9]{1,7}) taps=([0-9]{1,7}) stop=1 keys=([0-9]{1,7}) deltas=([0-9]{1,7}) payload_bytes=([0-9]{1,13})"))
        val (doneFrames,_,doneKeys,doneDeltas)=done.numbers()
        check(doneFrames==frames&&doneKeys==key&&doneDeltas==dynamic+reused){"PF425 terminal frame counts inconsistent"}
        val (rowIndex,rowMatch)=unique("PF425_DIRTY_ROWS ",Regex("PF425_DIRTY_ROWS row0=([0-9]{1,7}) row1_63=([0-9]{1,7}) row64_127=([0-9]{1,7}) row128_255=([0-9]{1,7}) row256_511=([0-9]{1,7}) row512_719=([0-9]{1,7})"))
        val rows=rowMatch.numbers()
        check(rows.all{it in 0..dynamic}&&rows.sum()==dynamic){"PF425 dirty row counts inconsistent"}
        val stages=linkedMapOf<String,Stage>()
        val indexes=mutableListOf(countIndex,rowIndex)
        check(lines.count{it.startsWith("PF425_STAGE ")}==stageNames.size){"Unexpected PF425 stage count"}
        for(name in stageNames){
            val (index,m)=unique("PF425_STAGE $name ",Regex("PF425_STAGE $name n=([0-9]{1,7}) sum_ns=([0-9]{1,13}) min_ns=([0-9]{1,13}) max_ns=([0-9]{1,13})"))
            val (n,sum,min,max)=m.numbers()
            val expected=when(name){"hash_fresh"->fresh;"hash_reuse"->reused;"pace"->frames-1;else->frames}
            check(n==expected&&sum in 0..MAX_NS&&min in 0..MAX_NS&&max in min..MAX_NS){"PF425 timing range/count invalid"}
            check(if(n==0L)sum==0L&&min==0L&&max==0L else sum>=n*min&&sum<=n*max&&sum>=max){"PF425 invalid timing aggregate"}
            stages[name]=Stage(n,sum,min,max);indexes.add(index)
        }
        val h=stages.getValue("hash");val f=stages.getValue("hash_fresh");val r=stages.getValue("hash_reuse")
        check(h.sum==f.sum+r.sum&&h.n==f.n+r.n&&h.min==(if(r.n==0L)f.min else minOf(f.min,r.min))&&h.max==maxOf(f.max,r.max)){"PF425 hash stage reconciliation failed"}
        val (pacingIndex,_)=unique("PF420_CAPTURE_PACING ",Regex("PF420_CAPTURE_PACING frames=[0-9]{1,7} min_start_gap_ns=[0-9]{1,19} backend=shm scalar_sha=1"))
        indexes.add(pacingIndex)
        check(indexes.zipWithNext().all{(a,b)->a<b}){"PF425 aggregate marker ordering invalid"}
    }
}
