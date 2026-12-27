package com.playforge.playforge

/** Research-only aggregates for one fixed fixture, not integrity/scanout FPS.
 * Record only after the exact frame's actual successful response write.
 * Timing session computes no observer SHA; correctness runs separately. */
internal class PerfAggregate426(private val mode:Mode) {
    enum class Mode{PFS2_CALIBRATION,PFP2_NOHASH}
    enum class Kind{KEY,DYNAMIC,STATIC}
    private class Stats {
        var n=0L;var payload=0L;var firstWait=0L;var transfer=0L;var reconstruct=0L
        var verify=0L;var verifyN=0L;var overhead=0L;var present=0L;var ackWrite=0L
        var convert=0L;var canvas=0L;var fallback=0L;var pixels=0L;var regions=0L
        fun add(t:PerfReadTiming426.Snapshot,wire:Int,returned:Long,ackStart:Long,ackDone:Long,convertNs:Long,canvasNs:Long,fallbackFull:Long,convertedPixels:Long,bitmapRegions:Long){
            n=Math.addExact(n,1);payload=Math.addExact(payload,wire.toLong())
            firstWait=Math.addExact(firstWait,t.waitFirstNs);transfer=Math.addExact(transfer,t.transferNs)
            reconstruct=Math.addExact(reconstruct,t.reconstructNs);verify=Math.addExact(verify,t.senderVerifyNs)
            verifyN=Math.addExact(verifyN,t.senderVerifyCalls.toLong())
            overhead=Math.addExact(overhead,Math.addExact(t.overheadNs,returned-t.endNs))
            present=Math.addExact(present,ackDone-returned);ackWrite=Math.addExact(ackWrite,ackDone-ackStart)
            convert=Math.addExact(convert,convertNs);canvas=Math.addExact(canvas,canvasNs);fallback=Math.addExact(fallback,fallbackFull);pixels=Math.addExact(pixels,convertedPixels);regions=Math.addExact(regions,bitmapRegions)
        }
    }
    private val stats=Kind.values().associateWith{Stats()}
    private var bootFirstPositiveWait=0L
    private var accepted=0L
    private var measured=0L
    private var sealed=false
    fun record(sequence:Long,kind:Kind,payload:Int,t:PerfReadTiming426.Snapshot,returnedNs:Long,ackStartNs:Long,ackDoneNs:Long,activeGreen:Boolean,convertNs:Long,canvasNs:Long,fallbackFull:Long,convertedPixels:Long,bitmapRegions:Long) {
        check(!sealed&&sequence==accepted+1&&sequence in 1L..48000L)
        check(when(kind){Kind.KEY->payload==2_764_800;Kind.DYNAMIC->payload in 1 until 2_764_800;Kind.STATIC->payload==0})
        check(t.startNs<=t.firstByteNs&&t.firstByteNs<=t.endNs&&t.endNs<=returnedNs&&returnedNs<=ackStartNs&&ackStartNs<=ackDoneNs)
        val checks=if(mode==Mode.PFS2_CALIBRATION&&kind!=Kind.STATIC)1 else 0
        check(t.senderVerifyCalls==checks&&t.senderVerifyNs>=0&&(checks!=0||t.senderVerifyNs==0L))
        check(t.positiveReads>0&&t.waitFirstNs>=0&&t.transferNs>=0&&t.reconstructNs>=0&&t.overheadNs>=0)
        check(t.waitFirstNs+t.transferNs+t.reconstructNs+t.senderVerifyNs+t.overheadNs==t.endNs-t.startNs)
        check(convertNs>=0&&canvasNs>=0&&fallbackFull in 0L..1L&&convertedPixels in 0L..921600L&&bitmapRegions in 0L..64L&&convertNs+canvasNs<=ackDoneNs-returnedNs)
        if(sequence==1L)bootFirstPositiveWait=t.waitFirstNs
        if(sequence>1L&&activeGreen){stats.getValue(kind).add(t,payload,returnedNs,ackStartNs,ackDoneNs,convertNs,canvasNs,fallbackFull,convertedPixels,bitmapRegions);measured++}
        accepted=sequence
    }
    /** Call for a final report only, after actual peer/EOF/cleanup checks;
     * terminal failure reports may use partial=false wording separately. */
    fun seal():String {
        check(!sealed);sealed=true
        check(accepted>0L&&measured>0L&&stats.values.sumOf{it.n}==measured)
        val lines=ArrayList<String>()
        lines.add("PF426_ANDROID_FIXED_DIAGNOSTIC mode="+mode.name+" parsed_acknowledged="+accepted+" measured_active_green="+measured+" observer_calls=0 first_read_one_byte=1 boot_first_excluded=1 boot_first_positive_wait_ns="+bootFirstPositiveWait+" no_game_fps_claim=1 no_frame_integrity="+(if(mode==Mode.PFP2_NOHASH)1 else 0))
        for((kind,s) in stats){
            lines.add("PF426_ANDROID_PARSE_STAGE kind="+kind.name+" n="+s.n+" wire_payload_bytes="+s.payload+
                " wait_first_positive_sum_ns="+s.firstWait+" transfer_subsequent_reads_sum_ns="+s.transfer+
                " reconstruct_sum_ns="+s.reconstruct+" sender_verify_n="+s.verifyN+" sender_verify_sum_ns="+s.verify+
                " parser_other_sum_ns="+s.overhead+" present_to_ack_sum_ns="+s.present+
                " ack_write_subset_sum_ns="+s.ackWrite+" convert_bitmap_subset_sum_ns="+s.convert+" canvas_subset_sum_ns="+s.canvas+" fallback_full="+s.fallback+" converted_pixels="+s.pixels+" bitmap_regions="+s.regions+" observer_calls=0 no_game_fps_claim=1")
        }
        return lines.joinToString("\n")
    }
}
