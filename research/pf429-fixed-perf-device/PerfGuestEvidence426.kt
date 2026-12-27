package com.playforge.playforge

/** Fixed fixture-only terminal evidence. No caller-selected source, game,
 * display integrity or FPS certification for the PFP2 experiment. */
internal object PerfGuestEvidence426 {
    fun verify(raw:String,mode:PerfAggregate426.Mode,frames:Long,keys:Long,dynamic:Long,zero:Long,payload:Long,taps:Long){
        check(raw.length<=16*1024*1024&&frames in 1L..48000L&&keys in 1L..frames&&dynamic>=0&&zero>=0&&keys+dynamic+zero==frames&&taps==1L)
        val ls=raw.lines().map{it.removeSuffix("\r")}
        fun one(prefix:String,re:Regex):Pair<Int,MatchResult>{
            val i=ls.indices.filter{ls[it].startsWith(prefix)}
            check(i.size==1){"Missing or duplicate fixed diagnostic marker"}
            return i.single() to checkNotNull(re.matchEntire(ls[i.single()])){"Invalid fixed diagnostic marker"}
        }
        fun exact(s:String)=one(s,Regex(Regex.escape(s))).first
        fun MatchResult.num()=groupValues.drop(1).map{checkNotNull(it.toLongOrNull())}
        val (done,_)=one("PF416_GUEST_SCREEN_STREAM_DONE ",Regex("PF416_GUEST_SCREEN_STREAM_DONE frames=$frames taps=1 stop=1 keys=$keys deltas=${dynamic+zero} payload_bytes=$payload"))
        if(mode==PerfAggregate426.Mode.PFS2_CALIBRATION){
            check(ls.none{it.startsWith("PF427_EXPERIMENT_ONLY_PFP2")||it.startsWith("PF427_NOHASH_FRAME_COUNTS ")})
            ProductionScreen425.verify(raw,frames)
        }else{
            val ready=one("PF418_SHM_READY ",Regex("PF418_SHM_READY version=[0-9]+[.][0-9]+ size=3686400 mode=0600 owner=1001 marked=1")).first
            val experiment=exact("PF427_EXPERIMENT_ONLY_PFP2_NO_FRAME_DIGEST")
            val equal=exact("PF427_INITIAL_DUAL_RGB_EQUAL_NO_DIGEST")
            val deny=exact("PF418_WINE_UID_SHM_ATTACH_DENIED errno=13")
            val root=exact("PF418_ROOT_LIVE_SEGMENT_PERMISSION_NEGATIVE_VERIFIED")
            val (counts,_)=one("PF427_NOHASH_FRAME_COUNTS ",Regex("PF427_NOHASH_FRAME_COUNTS nonzero_or_key=${keys+dynamic} zero=$zero key=$keys dynamic=$dynamic"))
            val names=listOf("capture","compare","nohash","nohash_nonzero_or_key","nohash_zero","send","ack","pace")
            check(ls.count{it.startsWith("PF425_STAGE ")}==names.size)
            val order=mutableListOf(ready,experiment,equal,deny,root,counts)
            val values=linkedMapOf<String,List<Long>>()
            for(n in names){
                val (i,m)=one("PF425_STAGE $n ",Regex("PF425_STAGE $n n=([0-9]{1,7}) sum_ns=([0-9]{1,13}) min_ns=([0-9]{1,13}) max_ns=([0-9]{1,13})"))
                val v=m.num();val (count,sum,min,max)=v
                val expected=when(n){"nohash_nonzero_or_key"->keys+dynamic;"nohash_zero"->zero;"pace"->frames-1;else->frames}
                check(count==expected&&sum in 0L..3_600_000_000_000L&&min in 0L..max&&max<=3_600_000_000_000L)
                check(if(count==0L)sum==0L&&min==0L&&max==0L else sum in count*min..count*max&&sum>=max)
                values[n]=v;order.add(i)
            }
            val a=values.getValue("nohash");val b=values.getValue("nohash_nonzero_or_key");val c=values.getValue("nohash_zero")
            check(a[0]==b[0]+c[0]&&a[1]==b[1]+c[1]&&a[2]==(if(c[0]==0L)b[2] else minOf(b[2],c[2])))
            check(a[3]==maxOf(b[3],c[3]))
            val (pacing,m)=one("PF427_CAPTURE_PACING ",Regex("PF427_CAPTURE_PACING frames=$frames min_start_gap_ns=([0-9]{1,19}) backend=shm nohash=1"))
            val gap=m.num().single();check(if(frames==1L)gap==0L else gap>=50_000_000L)
            check(ls.none{it.startsWith("PF425_SHA_FRAME_COUNTS ")||it.startsWith("PF420_CAPTURE_PACING ")||it.startsWith("PF418_INITIAL_STABLE_DUAL_RGB_SHA_OK ")})
            order.addAll(listOf(pacing,exact("PF418_SHM_DETACHED_AND_REMOVED"),done,exact("PF418_ROOT_SHM_ID_GONE"),exact("PF416_GUEST_SCREEN_STREAM_CLEAN")))
            check(order.zipWithNext().all{(x,y)->x<y})
        }
        val re=Regex("PF417_BENCHMARK_PASS schema=1 completed=([0-9]{1,7}) presents=([0-9]{1,7}) elapsed_us=([0-9]{1,10}) warmup_us=([0-9]{1,10}) fps_x1000=[0-9]{1,10} min_us=[0-9]{1,10} p50_us=[0-9]{1,10} p95_us=[0-9]{1,10} max_us=[0-9]{1,10} mean_us=[0-9]{1,10} gpu_event=1 present_interval=0")
        val a=ls.filter{it.startsWith("PF318_APP_LOG: PF417_BENCHMARK_PASS ")};val b=ls.filter{it.startsWith("PF325_APP_TRACE: PF417_BENCHMARK_PASS ")}
        check(a.size==1&&b.size==1)
        val line=a.single().removePrefix("PF318_APP_LOG: ");check(line==b.single().removePrefix("PF325_APP_TRACE: "))
        val (completed,presents,elapsed,warmup)=checkNotNull(re.matchEntire(line)).num()
        check(completed>0&&completed==presents&&elapsed>=12_000_000L&&warmup>=2_000_000L)
    }
}
