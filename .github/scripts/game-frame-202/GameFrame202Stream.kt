package com.playforge.playforge

import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.security.MessageDigest
import java.util.zip.CRC32
import java.util.zip.Inflater

// A session-local parser for the pinned 202 guest. Emitted frames are provisional
// until finish() confirms the entire ordered transcript and clean VM exit.
internal class GameFrame202Stream {
    companion object {
        const val COUNT = 20
        const val WIDTH = 1280
        const val HEIGHT = 720
        private const val MAX_GZIP = 262144
        private const val MAX_REPORT = 16777216
        private const val MAX_XWD = 4194304
    }
    private val base64Line = Regex("[A-Za-z0-9+/=]{1,76}")
    private val window = Regex("PF189_GAME_WINDOW_OK pid=[1-9][0-9]{0,9}")
    private val payload = StringBuilder()
    private val events = mutableListOf("PF189_ENDOOM_DISABLED_OK", "PF189_SOFTWARE_CONFIG_READY", "WINDOW")
    init {
        for (i in 0 until COUNT) events.addAll(listOf("PF189_GAME_CAPTURE index=$i", "PF190_GAME_FRAME_BEGIN $i", "PF190_GAME_FRAME_END $i", "PF190_GAME_FRAME_ALIVE index=$i"))
        events.addAll(listOf("PF189_OBSERVER_EXIT rc=0", "PF189_ENDOOM_CONFIG_RETAINED", "PF189_SOFTWARE_CONFIG_RETAINED", "PF189_GAME_DEMO_EXIT_OK", "PF189_GAME_TRANSPORT_OK", "PLAYFORGE_VM_WINE_FIXED_TESTS_OK"))
    }
    private var event = 0
    private var active = false
    private var bytes = 0
    private var index = 0
    private var pending: IntArray? = null
    private val hashes = HashSet<String>()
    private var failed = false
    private var finished = false
    private var payloadLines = 0
    private var transportBytes = 0

    data class Frame(val index: Int, val pixels: IntArray)

    fun accept(raw: String): Frame? {
        check(!failed && !finished)
        return try { consume(raw) } catch (e: Exception) { failed = true; pending = null; payload.setLength(0); throw e }
    }

    private fun consume(raw: String): Frame? {
        require(raw.length <= 4096)
        bytes += raw.toByteArray(Charsets.UTF_8).size + 1
        require(bytes <= MAX_REPORT)
        val line = raw.trimEnd('\r')
        require(!line.contains("LLVM ERROR:") && !line.startsWith("PF189_GAME_WAIT_FAILED") &&
            !line.startsWith("PF189_CREATE_FAILED") && !line.startsWith("PF189_SOFTWARE_ENV_FAILED") &&
            !line.startsWith("PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED") && !line.contains("Kernel panic") &&
            !line.startsWith("PLAYFORGE_VM_WINE_FAILED"))
        if (active && !line.startsWith("PF190_GAME_FRAME_END")) {
            require(base64Line.matches(line) && ++payloadLines <= 4600 && payload.length + line.length <= 349528)
            payload.append(line)
            return null
        }
        val relevant = line.startsWith("PF190_") || line.startsWith("PF189_GAME_CAPTURE") ||
            line.startsWith("PF189_GAME_WINDOW") || line.startsWith("PF189_OBSERVER_EXIT") ||
            line.startsWith("PF189_ENDOOM_") || line.startsWith("PF189_SOFTWARE_CONFIG_") ||
            line.startsWith("PF189_GAME_DEMO_EXIT") || line.startsWith("PF189_GAME_TRANSPORT") ||
            line.startsWith("PF189_GAME_FRAME_") || line == "PLAYFORGE_VM_WINE_FIXED_TESTS_OK"
        if (!relevant) return null
        // The 202 guest then runs the separate 198 hold regression. Its final
        // generic success marker is not part of this stream's event sequence.
        if (event == events.size && line == "PLAYFORGE_VM_WINE_FIXED_TESTS_OK") return null
        require(event < events.size)
        val expected = events[event]
        require(if (expected == "WINDOW") window.matches(line) else expected == line) { "Unexpected game event" }
        event++
        when {
            line.startsWith("PF190_GAME_FRAME_BEGIN ") -> {
                check(!active && pending == null)
                active = true
                payload.setLength(0)
                payloadLines = 0
            }
            line.startsWith("PF190_GAME_FRAME_END ") -> {
                check(active && payload.isNotEmpty())
                val encoded = payload.toString()
                val gz = java.util.Base64.getDecoder().decode(encoded)
                require(java.util.Base64.getEncoder().encodeToString(gz) == encoded)
                require(gz.size <= MAX_GZIP && transportBytes <= COUNT * MAX_GZIP - gz.size)
                transportBytes += gz.size
                pending = decodeXwd(inflate(gz))
                active = false
                payload.setLength(0)
            }
            line.startsWith("PF190_GAME_FRAME_ALIVE ") -> {
                val pixels = checkNotNull(pending)
                pending = null
                val hash = rgbSha256(pixels)
                require(hashes.add(hash)) { "Duplicate frame pixels" }
                return Frame(index++, pixels)
            }
        }
        return null
    }

    fun finish(exitCode: Int, outputComplete: Boolean): Boolean {
        check(!failed && !finished)
        finished = true
        return exitCode == 0 && outputComplete && event == events.size && index == COUNT &&
            !active && pending == null && hashes.size == COUNT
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
