package com.playforge.playforge

/** Mode-exact adaptive reporter evidence; never claims gameplay FPS or
 * old PFS2 scalar-hash evidence. Only ACKed frames enter these counters. */
internal object AdaptiveScreenEvidence435 {
    private const val MAX_FRAMES=48_000L
    private const val MAX_NS=2_400_000_000_000L
    private val modeNames=listOf("flat_key","flat_dynamic","flat_static","tree_rebuild","tree_dynamic","tree_static")
    private val stageNames=listOf("capture","compare","hash","send","ack","pace")+modeNames
    data class Counts(val flatKey:Long,val flatDynamic:Long,val flatStatic:Long,val treeRebuild:Long,val treeDynamic:Long,val treeStatic:Long,val payload:Long){
        fun modes()=listOf(flatKey,flatDynamic,flatStatic,treeRebuild,treeDynamic,treeStatic)
        fun report()="PF435_ANDROID_ACKED_MODE_COUNTS "+modeNames.zip(modes()).joinToString(" "){(k,v)->"$k=$v"}+" payload_bytes=$payload no_game_fps_claim=1"
    }
    class AckCounts {
        private val modes=LongArray(6)
        private var bytes=0L
        @Synchronized fun accept(kind:Int,changed:Int,payload:Int){
            check(changed in 0..240&&payload in 0..LiveFrame414.RGB_BYTES)
            val index=when(kind){
                0->{check(changed==0&&payload==LiveFrame414.RGB_BYTES);0}
                1->{check((changed==0)==(payload==0)&&payload<LiveFrame414.RGB_BYTES);if(changed==0)2 else 1}
                2->{check((changed==0)==(payload==0)&&changed<=95&&payload<LiveFrame414.RGB_BYTES);if(changed==0)5 else 4}
                3->{check(changed in 1..16&&payload in 1 until LiveFrame414.RGB_BYTES);3}
                else->error("Unexpected adaptive mode")
            }
            check(modes.sum()<MAX_FRAMES)
            modes[index]++;bytes+=payload
        }
        @Synchronized fun snapshot()=Counts(modes[0],modes[1],modes[2],modes[3],modes[4],modes[5],bytes)
    }
    private data class Stage(val n:Long,val sum:Long,val min:Long,val max:Long)
    fun verify(raw:String,frames:Long,actual:Counts){
        check(raw.length<=16*1024*1024&&frames in 1..MAX_FRAMES)
        check(actual.modes().all{it in 0..frames}&&actual.flatKey>=1&&actual.modes().sum()==frames)
        val lines=raw.lines().map{it.removeSuffix("\r")}
        fun one(prefix:String,pattern:Regex):Pair<Int,MatchResult>{
            val p=lines.indices.filter{lines[it].startsWith(prefix)}
            check(p.size==1){"Missing/duplicate PF435 adaptive evidence $prefix"}
            return p.single() to checkNotNull(pattern.matchEntire(lines[p.single()])){"Malformed PF435 adaptive evidence $prefix"}
        }
        fun exact(s:String)=one(s,Regex(Regex.escape(s))).first
        fun MatchResult.numbers()=groupValues.drop(1).map{checkNotNull(it.toLongOrNull())}
        val ready=one("PF418_SHM_READY ",Regex("PF418_SHM_READY version=[0-9]+[.][0-9]+ size=3686400 mode=0600 owner=1001 marked=1")).first
        val dual=one("PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK ",Regex("PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK sha256=[0-9a-f]{64}")).first
        val mode=exact("PF435_PRODUCTION_PFA4_ADAPTIVE_FRAME_BOUND")
        val capture=exact("PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720")
        val deny=exact("PF418_WINE_UID_SHM_ATTACH_DENIED errno=13")
        val root=exact("PF418_ROOT_LIVE_SEGMENT_PERMISSION_NEGATIVE_VERIFIED")
        val fds=exact("PF416_GUEST_SCREEN_PARENT_FDS_CLOSED")
        val quiet=exact("PF435_SELECTED_WINEDEBUG_QUIET=-all")
        val launch=exact("PF416_SELECTED_WINE_EXEC_READY")
        val returned=exact("PF416_SELECTED_WINE_RETURNED")
        // The authenticated production marker cannot coexist with a test mode.
        check(lines.none{it.startsWith("PF433_EXPERIMENT_ONLY_")||it.startsWith("PF427_EXPERIMENT_ONLY_")||it.startsWith("PF432_FRAME_COST ")||it.startsWith("PF429_ANDROID_")||it.startsWith("PF425_SHA_FRAME_COUNTS ")})
        val countRx=Regex("PF435_MODE_COUNTS "+modeNames.joinToString(" "){"$it=([0-9]{1,7})"}+" payload_bytes=([0-9]{1,13})")
        val (countIndex,count)=one("PF435_MODE_COUNTS ",countRx)
        check(count.numbers()==actual.modes()+listOf(actual.payload)){"Guest/ACKed adaptive counts or payload mismatch"}
        val dynamic=actual.flatDynamic+actual.treeRebuild+actual.treeDynamic
        val (dirtyIndex,dirty)=one("PF425_DIRTY_ROWS ",Regex("PF425_DIRTY_ROWS row0=([0-9]{1,7}) row1_63=([0-9]{1,7}) row64_127=([0-9]{1,7}) row128_255=([0-9]{1,7}) row256_511=([0-9]{1,7}) row512_719=([0-9]{1,7})"))
        check(dirty.numbers().all{it in 0..dynamic}&&dirty.numbers().sum()==dynamic){"Adaptive dirty rows mismatch"}
        val indexes=mutableListOf(ready,dual,mode,capture,deny,root,fds,quiet,launch,returned,countIndex,dirtyIndex)
        val stages=linkedMapOf<String,Stage>()
        check(lines.count{it.startsWith("PF435_STAGE ")}==stageNames.size)
        for(name in stageNames){
            val (i,m)=one("PF435_STAGE $name ",Regex("PF435_STAGE $name n=([0-9]{1,7}) sum_ns=([0-9]{1,13}) min_ns=([0-9]{1,13}) max_ns=([0-9]{1,13})"))
            val(n,sum,min,max)=m.numbers()
            val expected=if(name=="pace")frames-1 else if(name in modeNames)actual.modes()[modeNames.indexOf(name)] else frames
            check(n==expected&&sum in 0..MAX_NS&&min in 0..MAX_NS&&max in min..MAX_NS)
            check(if(n==0L)sum==0L&&min==0L&&max==0L else sum>=n*min&&sum<=n*max&&sum>=max)
            stages[name]=Stage(n,sum,min,max);indexes.add(i)
        }
        val hashes=modeNames.map{stages.getValue(it)}
        val combined=stages.getValue("hash")
        check(combined.n==hashes.sumOf{it.n}&&combined.sum==hashes.sumOf{it.sum}&&combined.min==hashes.filter{it.n>0}.minOf{it.min}&&combined.max==hashes.maxOf{it.max}){"Adaptive hash stage reconciliation failed"}
        val(paceIndex,pacing)=one("PF435_CAPTURE_PACING ",Regex("PF435_CAPTURE_PACING frames=([0-9]{1,7}) min_start_gap_ns=([0-9]{1,19}) backend=shm"))
        val (pf,gap)=pacing.numbers();check(pf==frames&&if(frames==1L)gap==0L else gap in 50_000_000L..MAX_NS)
        val detach=exact("PF418_SHM_DETACHED_AND_REMOVED")
        val(doneIndex,done)=one("PF416_GUEST_SCREEN_STREAM_DONE ",Regex("PF416_GUEST_SCREEN_STREAM_DONE frames=([0-9]{1,7}) taps=([0-9]{1,7}) stop=1 keys=([0-9]{1,7}) deltas=([0-9]{1,7}) payload_bytes=([0-9]{1,13})"))
        val (doneFrames,taps,keys,deltas,payload)=done.numbers()
        check(doneFrames==frames&&taps in 0..frames&&keys==actual.flatKey&&deltas==frames-keys&&payload==actual.payload)
        val gone=exact("PF418_ROOT_SHM_ID_GONE")
        val clean=exact("PF416_GUEST_SCREEN_STREAM_CLEAN")
        indexes.addAll(listOf(paceIndex,detach,doneIndex,gone,clean))
        check(indexes.zipWithNext().all{(a,b)->a<b}){"Adaptive marker ordering mismatch"}
    }
}
