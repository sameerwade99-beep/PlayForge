package com.playforge.playforge

/** Aggregate fragmented reads without holding a complete frame for the next read. */
internal class ReadAhead283(private val trace: Trace283, consume: (ByteArray, Int) -> Unit) : java.io.Closeable {
    private val ring = ReadAhead281(consume)
    private val block = ByteArray(Binary279.SIZE / 2)
    private var used = 0
    private var prefix = 0
    private var remaining = Binary279.TOTAL
    private var reads = 0
    private var submissions = 0
    private var dataBlocks = 0
    private var done = false
    val waitNs get() = ring.waitNs

    private fun flushBlock() {
        if (used == 0) return
        ring.offer(block, used)
        submissions++
        used = 0
    }

    fun offer(bytes: ByteArray, n: Int) {
        check(!done)
        require(n in 1..8192 && n <= bytes.size)
        reads++
        var i = 0
        while (i < n) {
            if (prefix < Binary279.START.length) {
                val b = bytes[i++]
                block[used++] = b
                prefix = when (b.toInt()) {
                    Binary279.START[prefix].code -> prefix + 1
                    Binary279.START[0].code -> 1
                    else -> 0
                }
                if (used == block.size || prefix == Binary279.START.length) flushBlock()
            } else if (remaining > 0) {
                val take = minOf(n-i, block.size-used, remaining)
                bytes.copyInto(block, used, i, i+take)
                i += take
                used += take
                remaining -= take
                if (remaining % Binary279.SIZE == 0) trace.ready((Binary279.TOTAL - remaining) / Binary279.SIZE - 1)
                if (used == block.size || remaining == 0) {
                    flushBlock()
                    dataBlocks++
                }
            } else {
                // Forward trailer and postamble immediately, including malformed input.
                val take = n-i
                bytes.copyInto(block, 0, i, n)
                used = take
                flushBlock()
                i = n
            }
        }
    }

    fun drain() {
        check(!done)
        done = true
        flushBlock()
        ring.drain()
    }

    fun summary() = "Batch283 input_reads=$reads submissions=$submissions data_blocks=$dataBlocks block_bytes=${block.size} " + ring.summary()

    override fun close() {
        done = true
        ring.close()
    }
}
