package com.playforge.playforge

import java.io.File

fun main(args: Array<String>) {
    var now = 0L
    val t = Trace300 { now }
    check(runCatching { t.ready(1) }.isFailure)
    t.ready(0)
    repeat(64) { i ->
        if (i > 0 && i%2 == 0) { now += 3000; t.ready(i) }
        now += 1000
        check(t.publish(i) {
            if (i%2 == 0) t.ready(i+1)
            now += 2000
            true
        })
    }
    check("buffered=32 window_us=282 awaiting_bytes_us=93 dispatch_us=63 paint_ack_us=126" in t.summary())
    val paired = Trace300 { now }
    repeat(32) { i ->
        paired.ready(i*2)
        paired.ready(i*2+1)
        check(paired.publish(i*2) { now += (i+1)*1000L; true })
        check(paired.publish(i*2+1) { now += 100000L; true })
    }
    check("p50=32 p95=129 max=132 pair_first_p95=31 pair_second_p95=131 frames=64" in paired.summary())
    val gaps = Trace300 { now }
    repeat(64) { i ->
        if (i == 12) now += 16_000_000
        gaps.ready(i)
        now += 500_000
        check(gaps.publish(i) { now += if (i == 12) 24_416_000 else 19_500_000; true })
    }
    check("Gap300 frame=13 gap_us=40916 awaiting_bytes_us=16000 dispatch_us=500 paint_ack_us=24416 gaps_ge_30ms=1" in gaps.summary())
    check("Gap300 frame=3 gap_us=6 awaiting_bytes_us=3 dispatch_us=1 paint_ack_us=2" in t.summary())
    check("Queue300 prior_ack_p95_us=29 pair_first_p95_us=0 pair_second_p95_us=31 processing_p95_us=0" in paired.summary())
    check("Queue300 prior_ack_p95_us=0 pair_first_p95_us=0 pair_second_p95_us=0 processing_p95_us=500" in gaps.summary())
    check("Pairs300 spacing_p50_us=0 spacing_p95_us=0 first_ready_to_second_ack_p95_us=131" in paired.summary())
    check("Pairs300 spacing_p50_us=20000 spacing_p95_us=20000 first_ready_to_second_ack_p95_us=40000" in gaps.summary())
    check("Trend300 prior_ack_p50_us=[0, 0, 0, 0] ready_to_ack_p50_us=[8, 16, 24, 32] frames_per_window=16" in paired.summary())
    check("Trend300 prior_ack_p50_us=[0, 0, 0, 0] ready_to_ack_p50_us=[20000, 20000, 20000, 20000]" in gaps.summary())
    check("Around300 gap_frame=13 before pairs=6 first_wait_p50_us=0 second_wait_p50_us=0 pair_span_p50_us=40000 after pairs=8" in gaps.summary())
    check("Around300 gap_frame=2 before pairs=0 after pairs=8 first_wait_p50_us=0 second_wait_p50_us=5 pair_span_p50_us=105" in paired.summary())
    val raw = File(args[0]).readBytes()
    val wire = Binary285.START.toByteArray()+File(args[1]).readBytes()+Binary285.END.toByteArray()
    check(Binary285.extract(wire).contentEquals(raw))
    check(Binary285.extract(wire+wire).isEmpty())
    check(Binary285.extract(wire.copyOf(wire.size-1)).isEmpty())
    val damaged = wire.clone()
    val offset = Binary285.START.length
    damaged[offset] = (damaged[offset].toInt() xor 1).toByte()
    val corrupt = Binary290(raw.copyOf(16384)) { _, _ -> error("published corrupt data") }
    corrupt.observe(damaged, damaged.size)
    check(!corrupt.complete && "mismatch" in corrupt.error)
    val reject = Binary290(raw.copyOf(16384)) { _, _ -> false }
    reject.observe(wire, wire.size)
    check(!reject.complete && reject.accepted == 0 && "ACK" in reject.error)
    for (size in listOf(1,137,4096,8192)) {
        val trace = Trace300()
        val stream = Binary290(raw.copyOf(16384)) { i, frame ->
            trace.publish(i) { frame.contentEquals(raw.copyOfRange(i*16384,(i+1)*16384)) }
        }
        ReadAhead300(trace,stream::observe).use { pipe ->
            val scratch = ByteArray(size)
            for (i in wire.indices step size) {
                val n = minOf(size,wire.size-i)
                wire.copyInto(scratch,0,i,i+n)
                pipe.offer(scratch,n)
            }
            pipe.drain()
            check(stream.complete && trace.complete() && "intervals=63" in trace.summary())
        }
    }
    val all = ByteArray(256) { it.toByte() }
    val expanded = Binary290.expand(all)
    for (i in expanded.indices)
        check(expanded[i].toInt() == if ((i / 8) and (1 shl (i % 8)) == 0) 0 else -1)
    val late = wire.clone()
    late[offset + Binary285.TOTAL - 1] = (late[offset + Binary285.TOTAL - 1].toInt() xor 128).toByte()
    val last = Binary290(raw.copyOf(16384)) { i, _ -> check(i < 63); true }
    last.observe(late, late.size)
    check(!last.complete && last.accepted == 63 && "mismatch" in last.error)
    for (length in listOf(0,1,2,31,32,33,63,64,65,2048)) {
        for (v in 0..255) {
            val input = ByteArray(length) { v.toByte() }
            val output = Binary290.expand(input)
            check(output.size == length * 8)
            for (i in output.indices)
                check(output[i].toInt() == -((v ushr (i % 8)) and 1))
        }
    }
    val bad = Trace300()
    bad.ready(0)
    check(!bad.publish(0) { false } && !bad.complete() && "incomplete" in bad.summary())
    println("300 paired latency, timing partition, overlap, rejection and 64-frame delivery passed")
}
