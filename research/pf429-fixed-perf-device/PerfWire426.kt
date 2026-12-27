package com.playforge.playforge

import java.io.InputStream
import java.io.OutputStream

/** Fixed mode selected once before boot. No magic probing or fallback.
 * Frame wrapper holds exact parser/frame identity; parser enforces one ACK.
 * Observer SHA is explicit correctness-only operation, never called timing. */
internal class PerfWire426(mode:PerfAggregate426.Mode) {
    data class Region(val x:Int,val y:Int,val width:Int,val height:Int)
    data class Update(val convertedPixels:Int,val full:Boolean,val fallbackFull:Boolean,val regions:List<Region>)
    class Frame internal constructor(
        val sequence:Long,val kind:Int,val changedTiles:Int,val payload:Int,val timing:PerfReadTiming426.Snapshot,
        private val observer:()->ByteArray,private val tag:()->Int,private val update:(IntArray,Long,Boolean)->Update,
        private val response:(OutputStream,Int,Int,Int)->Unit
    ) {
        fun observerSha():ByteArray=observer()
        fun centerTag():Int=tag()
        fun updateArgb(pixels:IntArray,prior:Long,reset:Boolean)=update(pixels,prior,reset)
        fun respond(out:OutputStream,op:Int,x:Int,y:Int)=response(out,op,x,y)
        fun category()=when{kind==KEY->PerfAggregate426.Kind.KEY;changedTiles>0->PerfAggregate426.Kind.DYNAMIC;else->PerfAggregate426.Kind.STATIC}
    }
    private val cal=if(mode==PerfAggregate426.Mode.PFS2_CALIBRATION)LiveDeltaCalTimed426() else null
    private val perf=if(mode==PerfAggregate426.Mode.PFP2_NOHASH)LiveDeltaPerfTimed426() else null
    fun read(input:InputStream):Frame {
        if(cal!=null){
            val f=cal.read(input)
            return Frame(f.sequence,f.kind,f.changedTiles,f.wirePayload,f.timing,{f.observerSha()},{f.centerTag()},
                {pixels,prior,reset->val u=f.updateArgb(pixels,prior,reset);Update(u.convertedPixels,u.full,u.fallbackFull,List(u.regionCount()){val r=u.region(it);Region(r.x,r.y,r.width,r.height)})},
                {out,op,x,y->cal.respond(out,f,op,x,y)})
        }
        val p=checkNotNull(perf);val f=p.read(input)
        return Frame(f.sequence,f.kind,f.changedTiles,f.wirePayload,f.timing,{f.observerSha()},{f.centerTag()},
            {pixels,prior,reset->val u=f.updateArgb(pixels,prior,reset);Update(u.convertedPixels,u.full,u.fallbackFull,List(u.regionCount()){val r=u.region(it);Region(r.x,r.y,r.width,r.height)})},
            {out,op,x,y->p.respond(out,f,op,x,y)})
    }
    companion object{
        const val WIDTH=1280;const val HEIGHT=720;const val CONTROL=24
        const val BLUE=1;const val GREEN=2
        const val KEY=0;const val DELTA=1;const val ACK=0;const val TAP=1;const val STOP=2
    }
}
