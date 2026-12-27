package com.playforge.playforge

/** Correctness-only: observe actual reconstructed RGB after successful ACK,
 * never hold ACK waiting for a changed scene. Gate starts at first actual blue
 * selected-fixture frame. One fixed TAP only; no arbitrary input. */
internal class PerfCorrectness426 {
    private data class Sample(val sequence:Long,val parsedNs:Long,val rgbSha:String)
    private val first4=ArrayList<Sample>(4)
    private var firstBlueNs:Long?=null
    private var firstBlueHash:String?=null
    private var firstGreenHash:String?=null
    private var distinctBlue=false;private var distinctGreen=false
    private var lastBlueHash="NONE"
    private var blue=0L;private var green=0L
    private var frames=0L;private var tapSent=false
    private var failed:String?=null
    fun needsObserver(sequence:Long,tag:Int,selectedReady:Boolean)=sequence<=4||(selectedReady&&((tag==PerfWire426.BLUE&&!tapSent)||(tag==PerfWire426.GREEN&&tapSent)))
    fun observeAfterResponse(sequence:Long,tag:Int,selectedReady:Boolean,parsedNs:Long,ackDoneNs:Long,observerDoneNs:Long,digest:ByteArray?) {
        check(sequence==frames+1&&sequence in 1L..48000L&&parsedNs<=ackDoneNs&&ackDoneNs<=observerDoneNs)
        check(needsObserver(sequence,tag,selectedReady)==(digest!=null))
        val value=digest?.also{check(it.size==32)}?.joinToString(""){"%02x".format(it.toInt() and 255)}
        if(sequence<=4)first4.add(Sample(sequence,parsedNs,checkNotNull(value)))
        frames=sequence
        if(selectedReady&&tag==PerfWire426.BLUE&&!tapSent){
            val h=checkNotNull(value);blue++
            if(firstBlueNs==null)firstBlueNs=ackDoneNs
            if(firstBlueHash==null)firstBlueHash=h else if(h!=firstBlueHash)distinctBlue=true
            lastBlueHash=h
            expireReadIfWaiting(observerDoneNs)
        }
        if(selectedReady&&tag==PerfWire426.GREEN&&tapSent){
            val h=checkNotNull(value);green++
            if(firstGreenHash==null)firstGreenHash=h else if(h!=firstGreenHash)distinctGreen=true
        }
    }
    fun expireReadIfWaiting(nowNs:Long):Boolean {
        val start=firstBlueNs?:return false
        if(tapSent||failed!=null)return false
        if(nowNs-start<5_000_000_000L)return false
        failed=if(distinctBlue)"CORRECTNESS_TAP_GATE_DEADLINE" else "NO_SECOND_FINGERPRINT_BEFORE_TAP"
        return true
    }
    fun permitFixedTap()=first4.size==4&&blue>=3&&distinctBlue&&!tapSent&&failed==null
    fun noteFixedTapSent(){check(permitFixedTap());tapSent=true}
    fun requireComplete(){check(failed==null&&tapSent&&blue>=3&&distinctBlue&&green>=5&&distinctGreen&&first4.size==4){"Fixed correctness admission incomplete"}}
    fun failure():String?=failed
    fun report():String{
        val lines=ArrayList<String>()
        lines.add("PF426_CORRECTNESS_ONLY frames="+frames+" blue_pre_tap="+blue+" distinct_blue="+distinctBlue+" green_post_tap="+green+" distinct_green="+distinctGreen+
            " first4="+first4.size+" fixed_tap_sent="+tapSent+" failure="+(failed?:"NONE")+" last_blue_rgb_sha256="+lastBlueHash+" not_sender_integrity=1 not_scanout=1 no_timing_aggregate=1")
        first4.forEach{lines.add("PF426_CORRECTNESS_OBSERVER seq="+it.sequence+" parsed_monotonic_ns="+it.parsedNs+" actual_reconstructed_rgb_sha256="+it.rgbSha)}
        return lines.joinToString("\n")
    }
}
