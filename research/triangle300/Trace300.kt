package com.playforge.playforge

/** One Android monotonic clock. Each interval starts at the previous successful paint ACK. */
internal class Trace300(private val clock: () -> Long = System::nanoTime) {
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
        if (!complete()) return "Trace300 arrivals=$arrivals ACK=$count incomplete"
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
        // Nearest-rank percentiles. For each pair compare its first and second frames.
        val latency = ready.indices.map { i ->
            check(sent[i] >= ready[i] && ack[i] >= sent[i])
            (ack[i] - ready[i]) / 1000
        }
        val sorted = latency.sorted()
        val first = latency.filterIndexed { i, _ -> i % 2 == 0 }.sorted()
        val second = latency.filterIndexed { i, _ -> i % 2 == 1 }.sorted()
        // Compute after capture. Each gap ends at the indicated one-based frame.
        val worst = (1..63).maxByOrNull { ack[it] - ack[it-1] }!!
        val baseline = ack[worst-1]
        val available = maxOf(ready[worst], baseline)
        val longGaps = (1..63).count { ack[it] - ack[it-1] >= 30_000_000L }
        val detail = "Gap300 frame=${worst+1} gap_us=${(ack[worst]-baseline)/1000} " +
            "awaiting_bytes_us=${(available-baseline)/1000} dispatch_us=${(sent[worst]-available)/1000} " +
            "paint_ack_us=${(ack[worst]-sent[worst])/1000} gaps_ge_30ms=$longGaps"
        val blocked = ready.indices.map { i -> if (i == 0) 0L else maxOf(0L,ack[i-1]-ready[i]) }
        val processing = ready.indices.map { i -> (sent[i]-ready[i]-blocked[i]).also { check(it >= 0) } }
        val odd = blocked.filterIndexed { i, _ -> i % 2 == 0 }.sorted()[30]/1000
        val even = blocked.filterIndexed { i, _ -> i % 2 == 1 }.sorted()[30]/1000
        val queue = "Queue300 prior_ack_p95_us=${blocked.sorted()[60]/1000} pair_first_p95_us=$odd pair_second_p95_us=$even processing_p95_us=${processing.sorted()[60]/1000}"
        val intra = (0..31).map { (ready[it*2+1]-ready[it*2])/1000 }.sorted()
        val span = (0..31).map { (ack[it*2+1]-ready[it*2])/1000 }.sorted()
        val pairs = "Pairs300 spacing_p50_us=${intra[15]} spacing_p95_us=${intra[30]} first_ready_to_second_ack_p95_us=${span[30]}"
        // Four equal windows of eight complete pairs. Include the first frame.
        val waits = blocked.chunked(16).map { it.sorted()[7]/1000 }
        val ages = latency.chunked(16).map { it.sorted()[7] }
        val trend = "Trend300 prior_ack_p50_us=$waits ready_to_ack_p50_us=$ages frames_per_window=16"
        // Match pair position across the gap. Exclude the affected pair.
        val pivot = worst / 2
        fun group(indices: IntRange): String {
            val ids = indices.toList()
            if (ids.isEmpty()) return "pairs=0"
            fun median(values: List<Long>) = values.sorted()[(ids.size-1)/2]
            return "pairs=${ids.size} first_wait_p50_us=${median(ids.map { blocked[2*it]/1000 })} " +
                "second_wait_p50_us=${median(ids.map { blocked[2*it+1]/1000 })} " +
                "pair_span_p50_us=${median(ids.map { (ack[2*it+1]-ready[2*it])/1000 })}"
        }
        val comparison = "Around300 gap_frame=${worst+1} before ${group(maxOf(0,pivot-8) until pivot)} " +
            "after ${group(pivot+1 until minOf(32,pivot+9))}"
        return "Trace300 intervals=63 buffered=$buffered window_us=${window/1000} awaiting_bytes_us=${pending/1000} dispatch_us=${dispatch/1000} paint_ack_us=${paint/1000}\n" +
            "Arrival283 span_us=${(ready.last()-ready.first())/1000} gap_p50_us=${gaps[31]} gap_p95_us=${gaps[59]} ready_to_send_p95_us=${delay[60]} max_us=${delay.last()}\n" +
            "Latency300 ready_to_ack_us p50=${sorted[31]} p95=${sorted[60]} max=${sorted.last()} " +
            "pair_first_p95=${first[30]} pair_second_p95=${second[30]} frames=64\n$detail\n$queue\n$pairs\n$trend\n$comparison"
    }
}
