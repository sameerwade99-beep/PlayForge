package com.playforge.playforge

internal class Binary290(private val ref: ByteArray, private val send: (Int, ByteArray) -> Boolean) {
    companion object {
        const val START = Binary285.START
        const val END = Binary285.END
        const val SIZE = Binary285.SIZE
        const val TOTAL = Binary285.TOTAL
        // Each entry expands 32 identical packed bytes, independent of the reference.
        private const val RUN = 32
        private val lut = Array(256) { v ->
            ByteArray(RUN * 8) { bit -> (-((v ushr (bit and 7)) and 1)).toByte() }
        }

        fun expand(data: ByteArray): ByteArray {
            val out = ByteArray(data.size * 8)
            var i = 0
            while (i < data.size) {
                val value = data[i]
                val limit = minOf(i + RUN, data.size)
                var j = i + 1
                while (j < limit && data[j] == value) j++
                System.arraycopy(lut[value.toInt() and 255], 0, out, i * 8, (j - i) * 8)
                i = j
            }
            return out
        }
    }

    init { require(ref.size == 16384) }
    private val shifts = intArrayOf(0,3,6,4,1,-2,-5,-3)
    // Rotate reference rows once. Only the actual wire data reaches send().
    private val expected = Array(shifts.size) { index ->
        val split = ((64 - shifts[index]) % 64) * 4
        val row = 256
        ByteArray(ref.size).also { result ->
            for (base in ref.indices step row) {
                System.arraycopy(ref, base + split, result, base, row - split)
                System.arraycopy(ref, base, result, base + row - split, split)
            }
        }
    }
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
        val current = expand(frame)
        val elapsed = copyNs + (System.nanoTime() - begin)
        decodeNs += elapsed
        if (!timing.record(accepted, elapsed, verify = verifyPixels@{
            if (!current.contentEquals(expected[accepted % expected.size])) {
                error = "pixel mismatch at frame $accepted"
                return@verifyPixels false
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
