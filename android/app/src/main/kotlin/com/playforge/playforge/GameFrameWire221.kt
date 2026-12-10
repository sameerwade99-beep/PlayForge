package com.playforge.playforge

import java.io.DataInputStream
import java.io.InputStream
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.security.MessageDigest
import java.util.zip.CRC32
import java.util.zip.Inflater

/** Exact Research 220 PFHD v1 wire format; no Android/UI or socket ownership. */
internal object GameFrameWire221 {
    const val WIDTH = 1280
    const val HEIGHT = 720
    const val RAW_BYTES = WIDTH * HEIGHT * 3
    const val MAX_GZIP = 262144
    internal data class Frame(val index: Int, val rgb: ByteArray)

    fun read(input: InputStream, expectedIndex: Int): Frame {
        require(expectedIndex in 0..63)
        val data = DataInputStream(input)
        val header = ByteArray(53)
        data.readFully(header)
        val h = ByteBuffer.wrap(header).order(ByteOrder.BIG_ENDIAN)
        require(h.int == 0x50464844 && h.get().toInt() == 1)
        require(h.short.toInt() == WIDTH && h.short.toInt() == HEIGHT)
        val index = h.int
        require(index == expectedIndex && h.int == RAW_BYTES)
        val length = h.int
        require(length in 20..MAX_GZIP)
        val hash = ByteArray(32)
        h.get(hash)
        val compressed = ByteArray(length)
        data.readFully(compressed)
        val rgb = inflateExact(compressed)
        require(MessageDigest.isEqual(hash, MessageDigest.getInstance("SHA-256").digest(rgb)))
        return Frame(index, rgb)
    }

    // Guest uses gzip -n: a single member, no optional headers.
    // Reject trailing bytes, concatenated members, bad CRC and expansion beyond RGB.
    private fun inflateExact(gzip: ByteArray): ByteArray {
        require((gzip[0].toInt() and 255) == 31 && (gzip[1].toInt() and 255) == 139)
        require(gzip[2].toInt() == 8 && gzip[3].toInt() == 0)
        val raw = ByteArray(RAW_BYTES)
        val inflater = Inflater(true)
        try {
            val payloadSize = gzip.size - 18
            inflater.setInput(gzip, 10, payloadSize)
            var offset = 0
            while (!inflater.finished() && offset < raw.size) {
                val n = inflater.inflate(raw, offset, raw.size - offset)
                require(n > 0 || inflater.finished()) { "Truncated or stalled deflate stream" }
                offset += n
            }
            if (!inflater.finished()) {
                require(inflater.inflate(ByteArray(1)) == 0 && inflater.finished()) { "RGB expansion limit" }
            }
            require(offset == RAW_BYTES && inflater.remaining == 0)
        } finally {
            inflater.end()
        }
        val trailer = ByteBuffer.wrap(gzip, gzip.size - 8, 8).order(ByteOrder.LITTLE_ENDIAN)
        require(trailer.int == CRC32().apply { update(raw) }.value.toInt())
        require(trailer.int == RAW_BYTES)
        return raw
    }
}
