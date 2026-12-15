package playforge.research

/** Standalone display timing collector; does not change frame acceptance. */
class FrameTiming275(private val expected: Int = 32, private val clock: () -> Long = System::nanoTime) {
    data class Sample(val frame: Int, val decodeNs: Long, val verifyNs: Long, val ackNs: Long)
    private val samples = ArrayList<Sample>()
    private var rejected = false
    init { require(expected in 1..128) }
    fun record(frame: Int, decodeNs: Long, verify: () -> Boolean, publish: () -> Boolean): Boolean {
        check(!rejected && samples.size < expected && frame == samples.size)
        require(decodeNs >= 0)
        val start = clock()
        if (!verify()) { rejected = true; return false }
        val verified = clock()
        if (!publish()) { rejected = true; return false }
        val acknowledged = clock()
        check(verified >= start && acknowledged >= verified)
        samples.add(Sample(frame, decodeNs, verified - start, acknowledged - verified))
        return true
    }
    val complete: Boolean get() = !rejected && samples.size == expected
    fun snapshot(): List<Sample> = samples.toList()
    fun summary(): String = "frames=${samples.size}/$expected decode_us=${samples.sumOf { it.decodeNs } / 1000} verify_us=${samples.sumOf { it.verifyNs } / 1000} ack_us=${samples.sumOf { it.ackNs } / 1000} complete=$complete"
}
