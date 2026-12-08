package com.playforge.playforge

import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.security.MessageDigest
import java.util.zip.CRC32
import java.util.zip.Inflater

internal object GameFrame189Decoder {
    const val COUNT = 5
    const val WIDTH = 640
    const val HEIGHT = 480
    private const val MAX_GZIP = 98304
    private const val MAX_REPORT = 1048576
    private const val MAX_XWD = 2097152
    private val base64Line = Regex("[A-Za-z0-9+/=]{1,76}")

    fun decode(report: String): List<IntArray> {
        require(report.length <= MAX_REPORT && report.toByteArray(Charsets.UTF_8).size <= MAX_REPORT)
        val lines = report.lineSequence().map { it.trimEnd('\r') }.toList()
        fun unique(s: String): Int {
            require(lines.count { it == s } == 1) { "Missing or duplicate $s" }
            return lines.indexOf(s)
        }
        val windows = lines.filter { it.startsWith("PF189_GAME_WINDOW_OK ") }
        require(windows.size == 1 && Regex("PF189_GAME_WINDOW_OK pid=[1-9][0-9]{0,9}").matches(windows[0]))
        val events = listOf("PF189_ENDOOM_DISABLED_OK", "PF189_SOFTWARE_CONFIG_READY", windows[0]) +
            (0 until COUNT).map { "PF189_GAME_CAPTURE index=$it" } + listOf("PF189_OBSERVER_EXIT rc=0", "PF189_ENDOOM_CONFIG_RETAINED", "PF189_SOFTWARE_CONFIG_RETAINED", "PF189_GAME_DEMO_EXIT_OK") +
            (0 until COUNT).flatMap { listOf("PF189_GAME_FRAME_BEGIN $it", "PF189_GAME_FRAME_END $it") } +
            listOf("PF189_GAME_TRANSPORT_OK", "PLAYFORGE_VM_WINE_FIXED_TESTS_OK")
        require(events.map(::unique).zipWithNext().all { (a,b) -> a < b })
        require(lines.filter { it.startsWith("PF189_GAME_FRAME_") } == (0 until COUNT).flatMap { listOf("PF189_GAME_FRAME_BEGIN $it", "PF189_GAME_FRAME_END $it") })
        require(lines.none { it.contains("LLVM ERROR:") || it.startsWith("PF189_GAME_WAIT_FAILED") || it.startsWith("PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED") })
        val frames = (0 until COUNT).map { i ->
            val body = lines.subList(unique("PF189_GAME_FRAME_BEGIN $i") + 1, unique("PF189_GAME_FRAME_END $i"))
            require(body.isNotEmpty() && body.size <= 1725 && body.all { base64Line.matches(it) })
            val encoded = body.joinToString("")
            require(encoded.length <= 131072)
            val gz = java.util.Base64.getDecoder().decode(encoded)
            require(java.util.Base64.getEncoder().encodeToString(gz) == encoded)
            decodeXwd(inflate(gz))
        }
        require(frames.indices.any { i -> i > 0 && !frames[0].contentEquals(frames[i]) })
        return frames
    }

    private fun inflate(gz: ByteArray): ByteArray {
        require(gz.size in 19..MAX_GZIP)
        require(gz[0].toInt() and 255 == 31 && gz[1].toInt() and 255 == 139 && gz[2].toInt() == 8 && gz[3].toInt() == 0)
        val inflater = Inflater(true)
        val out = ByteArray(MAX_XWD + 1)
        var size = 0
        try {
            inflater.setInput(gz, 10, gz.size - 18)
            while (!inflater.finished()) {
                require(size < out.size)
                val n = inflater.inflate(out, size, out.size - size)
                require(n > 0 || inflater.finished())
                size += n
            }
            require(inflater.remaining == 0 && size <= MAX_XWD)
        } finally { inflater.end() }
        val tail = ByteBuffer.wrap(gz, gz.size - 8, 8).order(ByteOrder.LITTLE_ENDIAN)
        val crc = CRC32().apply { update(out, 0, size) }.value
        require(tail.int.toLong() and 0xffffffffL == crc && tail.int == size)
        return out.copyOf(size)
    }

    private fun decodeXwd(raw: ByteArray): IntArray {
        require(raw.size >= 100)
        val h = ByteBuffer.wrap(raw).order(ByteOrder.BIG_ENDIAN)
        val v = IntArray(25) { h.int }
        require(v[0] in 100..4096 && v[1] == 7 && v[2] == 2 && v[3] == 24 && v[4] == WIDTH && v[5] == HEIGHT && v[6] == 0)
        require(v[7] in 0..1 && v[11] == 32 && v[12] == WIDTH * 4 && v[14] == 0xff0000 && v[15] == 0xff00 && v[16] == 0xff && v[19] in 0..256)
        val start = v[0] + 12 * v[19]
        require(raw.size == start + WIDTH * HEIGHT * 4)
        val data = ByteBuffer.wrap(raw, start, raw.size - start).order(if (v[7] == 0) ByteOrder.LITTLE_ENDIAN else ByteOrder.BIG_ENDIAN)
        val pixels = IntArray(WIDTH * HEIGHT) { data.int or 0xff000000.toInt() }
        val colors = HashSet<Int>()
        for (px in pixels) { colors.add(px); if (colors.size >= 32) break }
        require(colors.size >= 32)
        return pixels
    }

    fun rgbSha256(pixels: IntArray): String {
        require(pixels.size == WIDTH * HEIGHT)
        val rgb = ByteArray(pixels.size * 3)
        pixels.forEachIndexed { i, px -> rgb[i*3]=(px ushr 16).toByte(); rgb[i*3+1]=(px ushr 8).toByte(); rgb[i*3+2]=px.toByte() }
        return MessageDigest.getInstance("SHA-256").digest(rgb).joinToString("") { "%02x".format(it.toInt() and 255) }
    }
}
