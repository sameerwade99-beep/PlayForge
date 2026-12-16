package com.playforge.playforge

/** One Android monotonic clock. Each interval starts at the previous successful paint ACK. */
internal class Trace283(private val clock: () -> Long = System::nanoTime) {
    private val ready = LongArray(64)
    private val sent = LongArray(64)
    private val ack = LongArray(64)
    private var arrivals = 0
    private var count = 0

    @Synchronized fun ready(i: Int) {
        check(i == arrivals && i in ready.indices)
        ready[i] = clock()
        arrivals++
    }

    fun publish(i: Int, send: () -> Boolean): Boolean {
        synchronized(this) {
            check(i == count && i < arrivals)
            sent[i] = clock()
        }
        if (!send()) return false
        synchronized(this) {
            ack[i] = clock()
            count++
        }
        return true
    }

    @Synchronized fun complete() = arrivals == 64 && count == 64

    @Synchronized fun summary(): String {
        if (!complete()) return "Trace283 arrivals=$arrivals ACK=$count incomplete"
        var pending = 0L
        var dispatch = 0L
        var paint = 0L
        var buffered = 0
        val delay = (0..63).map { (sent[it]-ready[it])/1000 }.sorted()
        val gaps = (1..63).map { i ->
            val available = maxOf(ready[i],ack[i-1])
            if (ready[i] <= ack[i-1]) buffered++
            pending += available - ack[i-1]
            dispatch += sent[i] - available
            paint += ack[i] - sent[i]
            (ready[i]-ready[i-1])/1000
        }.sorted()
        val window = ack.last()-ack.first()
        check(pending + dispatch + paint == window)
        return "Trace283 intervals=63 buffered=$buffered window_us=${window/1000} awaiting_bytes_us=${pending/1000} dispatch_us=${dispatch/1000} paint_ack_us=${paint/1000}\n" +
            "Arrival283 span_us=${(ready.last()-ready.first())/1000} gap_p50_us=${gaps[31]} gap_p95_us=${gaps[59]} ready_to_send_p95_us=${delay[60]} max_us=${delay.last()}"
    }
}
