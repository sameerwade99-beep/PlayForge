package com.playforge.playforge

// Five independent bounded holds. No automatic key-down; early release is queued.
// Integration must stop the session on cancellation, focus loss or timeout.
internal class GameMovement198Gate {
    private class Step {
        var serial=false
        var guest=false
        var frame=false
        var direction:String?=null
        var downSent=false
        var accepted=false
        var downObserved=false
        var releaseRequested=false
        var upSent=false
        var upObserved=false
        var complete=false
    }
    private val steps=Array(5){Step()}
    private var cancelled=false
    private fun eligible(i:Int)=!cancelled && i in steps.indices && (i==0 || steps[i-1].complete)
    private fun step(i:Int):Step { check(eligible(i)); return steps[i] }
    @Synchronized fun markSerialReady(i:Int) { val s=step(i); check(!s.serial); s.serial=true }
    @Synchronized fun markGuestReady(i:Int) { val s=step(i); check(!s.guest); s.guest=true }
    @Synchronized fun markFrameAccepted(i:Int) { val s=step(i); check(!s.frame); s.frame=true }
    @Synchronized fun canRequest(i:Int,running:Boolean,foreground:Boolean):Boolean {
        if(!eligible(i)||!running||!foreground)return false
        val s=steps[i]; return s.serial&&s.guest&&s.frame&&s.direction==null
    }
    @Synchronized fun press(i:Int,d:String,running:Boolean,foreground:Boolean):Boolean {
        if(d !in listOf("FORWARD","BACKWARD","LEFT","RIGHT")||!canRequest(i,running,foreground))return false
        steps[i].direction=d; return true
    }
    @Synchronized fun release(i:Int,d:String):Boolean {
        if(!eligible(i))return false
        val s=steps[i]
        if(s.direction!=d||s.releaseRequested||s.complete)return false
        s.releaseRequested=true; return true
    }
    @Synchronized fun takeDown(i:Int,running:Boolean,foreground:Boolean):ByteArray? {
        if(!eligible(i)||!running||!foreground)return null
        val s=steps[i]; val d=s.direction?:return null
        if(s.downSent)return null
        s.downSent=true
        return ("PF198_"+(i+1)+"_"+d+"_DOWN\n").toByteArray(Charsets.US_ASCII)
    }
    @Synchronized fun markAccepted(i:Int,d:String) {
        val s=step(i); check(s.downSent&&!s.accepted&&s.direction==d); s.accepted=true
    }
    @Synchronized fun markDown(i:Int,d:String) {
        val s=step(i); check(s.accepted&&!s.downObserved&&s.direction==d); s.downObserved=true
    }
    @Synchronized fun takeUp(i:Int,running:Boolean):ByteArray? {
        if(!eligible(i)||!running)return null
        val s=steps[i]; val d=s.direction?:return null
        if(!s.downObserved||!s.releaseRequested||s.upSent)return null
        s.upSent=true
        return ("PF198_"+(i+1)+"_"+d+"_UP\n").toByteArray(Charsets.US_ASCII)
    }
    @Synchronized fun markUp(i:Int,d:String) {
        val s=step(i); check(s.upSent&&!s.upObserved&&s.direction==d); s.upObserved=true
    }
    @Synchronized fun markComplete(i:Int,d:String) {
        val s=step(i); check(s.upObserved&&!s.complete&&s.direction==d); s.complete=true
    }
    @Synchronized fun requestedDirection(i:Int):String?=
        if(!cancelled&&i in steps.indices&&steps[i].downSent)steps[i].direction else null
    @Synchronized fun releaseSent(i:Int):Boolean=!cancelled&&i in steps.indices&&steps[i].upSent
    @Synchronized fun confirmed(i:Int):Boolean=!cancelled&&i in steps.indices&&steps[i].complete
    @Synchronized fun confirmedAll():Boolean=!cancelled&&steps.all{it.complete}
    @Synchronized fun cancel(){cancelled=true}
}
