package com.playforge.playforge

internal class Binary285(private val ref: ByteArray, private val send: (Int, ByteArray) -> Boolean) {
    companion object {
        const val START = "PF285_BIN:"
        const val END = ":END285"
        const val SIZE = 2048
        const val TOTAL = 64 * SIZE

        // Independent pass over the original bounded capture, before any UTF-8 conversion.
        fun extract(capture: ByteArray): ByteArray {
            val wire = capture.toString(Charsets.ISO_8859_1)
            val start = wire.indexOf(START)
            val end = wire.indexOf(END)
            if (start < 0 || start != wire.lastIndexOf(START) || end != wire.lastIndexOf(END) ||
                end != start + START.length + TOTAL) return ByteArray(0)
            val raw = ByteArray(TOTAL * 8)
            var pos = 0
            for (j in start + START.length until end) {
                var v = capture[j].toInt() and 255
                repeat(8) {
                    raw[pos++] = (-(v and 1)).toByte()
                    v = v ushr 1
                }
            }
            return raw
        }
    }

    init { require(ref.size == 16384) }
    private val shifts = intArrayOf(0,3,6,4,1,-2,-5,-3)
    private var prefix = 0
    private var suffix = 0
    private var frame = ByteArray(SIZE)
    private var offset = 0
    private var first = 0L
    private var copyNs = 0L
    val timing = playforge.research.FrameTiming275(64)
    var accepted = 0
        private set
    var error = ""
        private set
    var spanUs = 0L
        private set
    var decodedBytes = 0
        private set
    var decodeNs = 0L
        private set
    val complete get() = suffix == END.length && error.isEmpty() && timing.complete

    fun observe(bytes: ByteArray, count: Int) {
        require(count in 0..bytes.size)
        var i = 0
        while (i < count && error.isEmpty() && suffix < END.length) {
            if (prefix < START.length) {
                val c = bytes[i++].toInt()
                prefix = when (c) {
                    START[prefix].code -> prefix + 1
                    START[0].code -> 1
                    else -> 0
                }
            } else if (decodedBytes == TOTAL) {
                if (bytes[i++].toInt() != END[suffix].code) error = "invalid binary trailer"
                else suffix++
            } else {
                val n = minOf(count - i, SIZE - offset)
                val start = System.nanoTime()
                bytes.copyInto(frame, offset, i, i+n)
                copyNs += System.nanoTime() - start
                offset += n
                decodedBytes += n
                i += n
                if (offset == SIZE) deliver()
            }
        }
    }

    private fun deliver() {
        val begin = System.nanoTime()
        val current = ByteArray(SIZE * 8) { i ->
            if ((frame[i / 8].toInt() and (1 shl (i % 8))) != 0) (-1).toByte() else 0
        }
        val elapsed = copyNs + (System.nanoTime() - begin)
        decodeNs += elapsed
        if (!timing.record(accepted, elapsed, verify = verifyPixels@{
            for (pixel in 0 until 4096) {
                val x = (pixel%64 - shifts[accepted % shifts.size] + 64)%64
                val source = (pixel/64*64+x)*4
                for (c in 0..3) if (current[pixel*4+c] != ref[source+c]) {
                    error = "pixel mismatch at frame $accepted"
                    return@verifyPixels false
                }
            }
            true
        }, publish = { send(accepted, current) })) {
            if (error.isEmpty()) error = "no live ACK at frame $accepted"
            return
        }
        val now = System.nanoTime()
        if (accepted == 0) first = now
        spanUs = (now-first)/1000
        accepted++
        offset = 0
        copyNs = 0L
        if (accepted < 64) frame = ByteArray(SIZE)
    }
}
