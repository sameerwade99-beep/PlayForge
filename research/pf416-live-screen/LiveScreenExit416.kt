package com.playforge.playforge

import java.io.ByteArrayOutputStream
import java.util.concurrent.atomic.AtomicInteger

/** Only complete trusted serial markers, never selected application log text.
 * The trusted guest collector prefixes application output, so it cannot supply
 * these exact unprefixed markers. All counters are bounded and reconciled. */
internal class LiveScreenExit416 {
    private val exit=AtomicInteger(-1)
    private val line=ByteArrayOutputStream(128)
    private var skipping=false
    private val exitPrefix="PF315_GUEST_PROCESS_EXIT="
    fun exitCode():Int?=exit.get().let{if(it<0)null else it}
    @Synchronized fun observe(b:ByteArray,n:Int){
        require(n in 0..b.size)
        for(i in 0 until n){
            val c=b[i].toInt() and 255
            if(skipping){if(c==10)skipping=false;continue}
            if(c==10){
                val s=line.toString("US-ASCII").removeSuffix("\r");line.reset()
                if(s.startsWith(exitPrefix)){
                    val x=s.substring(exitPrefix.length)
                    check(x.matches(Regex("[0-9]{1,3}"))&&x.toInt() in 0..255&&x==x.toInt().toString())
                    check(exit.compareAndSet(-1,x.toInt())){"Duplicate selected Wine terminal"}
                }
            }else{
                if(line.size()>=512){line.reset();skipping=true}
                else line.write(c)
            }
        }
    }
    fun verify(raw:String,frames:Long,taps:Long){
        check(raw.length<=16*1024*1024)
        check(frames in 1..1_000_000L&&taps in 0..frames)
        val ls=raw.lines().map{it.removeSuffix("\r")}
        fun one(m:String):Int{
            val p=ls.indices.filter{ls[it]==m}
            check(p.size==1){"Missing/duplicate live screen proof marker"}
            return p.single()
        }
        fun pref(p:String):Pair<Int,String>{
            val ix=ls.indices.filter{ls[it].startsWith(p)}
            check(ix.size==1){"Missing/duplicate live screen proof field"}
            return ix.single() to ls[ix.single()]
        }
        val guestExit=checkNotNull(exitCode()){"Missing selected Wine exit"}
        val e=pref(exitPrefix);check(e.second==exitPrefix+guestExit)
        val staged=one("PF416_SCREEN_HELPER_STAGED")
        val exec=one("PF315_GUEST_EXEC_BEGIN")
        val rawDenied=one("PF416_SCREEN_WINE_UID_RAW_PORT_OPEN_DENIED")
        val port=one("PF416_GUEST_SCREEN_PORT_READY")
        val isolated=one("PF416_SCREEN_PRIVATE_NAMESPACE_ISOLATED")
        val ready=one("PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720")
        val fdsClosed=one("PF416_GUEST_SCREEN_PARENT_FDS_CLOSED")
        val launch=one("PF416_SELECTED_WINE_EXEC_READY")
        val uid=one("PF416_SCREEN_DEDICATED_UID_INHERITED_CHAR_FD_OK")
        val root=pref("PF416_CAPTURE_ROOT=")
        check(root.second.matches(Regex("PF416_CAPTURE_ROOT=1280x720 VIEWPORT=1280x720 XTEST=[0-9]+[.][0-9]+")))
        val returned=one("PF416_SELECTED_WINE_RETURNED")
        val done=pref("PF416_GUEST_SCREEN_STREAM_DONE ")
        val match=checkNotNull(Regex("PF416_GUEST_SCREEN_STREAM_DONE frames=([0-9]{1,7}) taps=([0-9]{1,7}) stop=1 keys=([0-9]{1,7}) deltas=([0-9]{1,7}) payload_bytes=([0-9]{1,13})").matchEntire(done.second))
        val (gf,gt,gk,gd,gb)=match.destructured
        val f=gf.toLong();val t=gt.toLong();val k=gk.toLong();val d=gd.toLong();val bytes=gb.toLong()
        check(f==frames&&t==taps&&k in 1..f&&d==f-k)
        check(bytes in k*LiveFrame414.RGB_BYTES.toLong()..f*LiveFrame414.RGB_BYTES.toLong())
        val clean=one("PF416_GUEST_SCREEN_STREAM_CLEAN")
        val wine=one("PF315_GUEST_WINESERVER_DRAINED")
        val source=one("PF355_DIRECT_SOURCE_UNMOUNTED")
        val end=one("PF315_GUEST_SESSION_COMPLETE")
        val order=listOf(staged,exec,rawDenied,port,isolated,uid,root.first,ready,fdsClosed,launch,e.first,returned,done.first,clean,wine,source,end)
        check(order.zipWithNext().all{(a,b)->a<b}){"Live screen guest terminal ordering"}
    }
}
