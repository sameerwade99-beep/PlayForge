package com.playforge.playforge

import java.io.File

fun main(args: Array<String>) {
    var now = 0L
    val t = Trace283 { now }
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
    val raw = File(args.single()).readBytes()
    val wire = Binary279.START.toByteArray()+raw+Binary279.END.toByteArray()
    for (size in listOf(1,137,4096,8192)) {
        val trace = Trace283()
        val stream = Binary279(raw.copyOf(16384)) { i, frame ->
            trace.publish(i) { frame.contentEquals(raw.copyOfRange(i*16384,(i+1)*16384)) }
        }
        ReadAhead283(trace,stream::observe).use { pipe ->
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
    val bad = Trace283()
    bad.ready(0)
    check(!bad.publish(0) { false } && !bad.complete() && "incomplete" in bad.summary())
    println("283 timing partition, overlap, rejection and 64-frame delivery passed")
}
