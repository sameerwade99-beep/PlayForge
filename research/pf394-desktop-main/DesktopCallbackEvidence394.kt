package com.playforge.playforge

/** Gate actual repaired desktop renderer callbacks. These lines come from the
 * exact authenticated PF394 engine, not a capability override or synthetic app claim. */
internal object DesktopCallbackEvidence394 {
    private val owner=Regex("""PF394_DESKTOP_OWNER_BOUND tid=([1-9][0-9]{0,9}) api=0x30a2""")
    private val begin=Regex("""PF394_DESKTOP_VIRGL_INIT_BEGIN tid=([1-9][0-9]{0,9})""")
    private val end=Regex("""PF394_DESKTOP_VIRGL_INIT_RETURN ret=0 tid=([1-9][0-9]{0,9})""")
    private val create=Regex("""PF394_DESKTOP_CREATE_BEGIN seq=([1-9][0-9]{0,2}) major=([0-9]) minor=(-?[0-9]) allowed=([01]) owner=([1-9][0-9]{0,9}) current=([1-9][0-9]{0,9})""")
    private val created=Regex("""PF394_DESKTOP_CREATE_RESULT seq=([1-9][0-9]{0,2}) result=([01]) egl=0x([0-9a-f]+)""")
    private val current=Regex("""PF394_DESKTOP_CURRENT_BEGIN seq=([1-9][0-9]{0,2}) nonnull=1 owner=([1-9][0-9]{0,9}) current=([1-9][0-9]{0,9})""")
    private val madeCurrent=Regex("""PF394_DESKTOP_CURRENT_RESULT seq=([1-9][0-9]{0,2}) ret=0 matches=1 desktop=1 gl=([0-9]{2})""")
    private fun allowed(major:Int,minor:Int)=major==3&&minor==3||major==4&&minor in 0..6
    fun requireProof(raw:String) {
        check(raw.length<=4*1024*1024) {"Desktop callback proof exceeds bounds"}
        val lines=raw.replace("\r","").lines()
        check(lines.none{it.contains("PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED") ||
            (it.contains("PF394_DESKTOP_") && it.contains("REJECT"))}) {"Desktop callback rejected"}
        fun unique(prefix:String,pattern:Regex):Pair<Int,MatchResult> {
            val matches=lines.withIndex().filter{it.value.startsWith(prefix)}
            check(matches.size==1) {"Desktop callback marker missing/duplicate: $prefix"}
            return matches.single().let{it.index to checkNotNull(pattern.matchEntire(it.value)) {"Desktop callback marker malformed: $prefix"}}
        }
        val (oi,om)=unique("PF394_DESKTOP_OWNER_BOUND",owner)
        val (bi,bm)=unique("PF394_DESKTOP_VIRGL_INIT_BEGIN",begin)
        val (ei,em)=unique("PF394_DESKTOP_VIRGL_INIT_RETURN",end)
        val tid=om.groupValues[1]
        check(oi<bi&&bi<ei&&bm.groupValues[1]==tid&&em.groupValues[1]==tid) {"Desktop callback owner or stage order mismatch"}
        val init=lines.subList(bi+1,ei)
        check(init.size in 1..4096) {"Desktop callback init evidence bounds"}
        fun events(prefix:String,pattern:Regex)=init.withIndex().filter{it.value.startsWith(prefix)}.map{
            it.index to checkNotNull(pattern.matchEntire(it.value)) {"Desktop callback event malformed: $prefix"}
        }
        val creates=events("PF394_DESKTOP_CREATE_BEGIN",create)
        val results=events("PF394_DESKTOP_CREATE_RESULT",created)
        val makes=events("PF394_DESKTOP_CURRENT_BEGIN",current)
        val currents=events("PF394_DESKTOP_CURRENT_RESULT",madeCurrent)
        check(creates.size in 2..16 && makes.size in 2..16 && currents.size==makes.size) {"Desktop callback requires two real contexts"}
        val cs=creates.map{it.second.groupValues[1].toInt()}
        val ms=makes.map{it.second.groupValues[1].toInt()}
        check(cs.zipWithNext().all{(a,b)->b==a+1}&&ms.zipWithNext().all{(a,b)->b==a+1}) {"Desktop callback sequence invalid"}
        check(creates.first().second.groupValues[2]=="4"&&creates.first().second.groupValues[3]=="6") {"Renderer initial desktop request missing"}
        val allowedCreates=creates.filter { (_,m)->
            val g=m.groupValues
            check(g[5]==tid&&g[6]==tid) {"Desktop context create owner mismatch"}
            val actual=allowed(g[2].toInt(),g[3].toInt())
            check((g[4]=="1")==actual) {"Desktop context request policy mismatch"}
            actual
        }
        check(results.map{it.second.groupValues[1]}==allowedCreates.map{it.second.groupValues[1]}) {"Desktop allowed callback result missing"}
        check(results.zip(allowedCreates).all{(r,c)->c.first<r.first}) {"Desktop callback result out of order"}
        val success=results.filter{it.second.groupValues[2]=="1"}
        check(success.size>=2 && success.all{it.second.groupValues[3]=="3000"}) {"Desktop callback context creation not proven"}
        check(makes.zip(currents).all{(a,b)->
            val g=a.second.groupValues;val h=b.second.groupValues
            a.first<b.first && g[1]==h[1]&&g[2]==tid&&g[3]==tid&&h[2].toInt() in 45..46
        }) {"Desktop actual current context version or identity mismatch"}
        check(success.first().first < makes.first().first && success[1].first < makes[1].first &&
              currents.first().first < success[1].first) {"Desktop initial and renderer context sequence not proven"}
    }
    fun report(raw:String):String {
        val head=mutableListOf("PF394 desktop callback evidence (not game certification)")
        val essential=raw.replace("\r","").lines().filter { l->
            l.startsWith("PF394_DESKTOP_OWNER_BOUND")||l.startsWith("PF394_DESKTOP_VIRGL_INIT_")||
            l.contains("PF394_DESKTOP_")&&l.contains("REJECT")||l.contains("PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED")
        }.take(8)
        val detail=raw.replace("\r","").lines().filter { l->
            l.startsWith("PF394_DESKTOP_CREATE_")||l.startsWith("PF394_DESKTOP_CURRENT_")
        }.take(16)
        head.addAll(essential.map{it.take(240)});head.addAll(detail.map{it.take(240)})
        return head.joinToString("\n")
    }
}
