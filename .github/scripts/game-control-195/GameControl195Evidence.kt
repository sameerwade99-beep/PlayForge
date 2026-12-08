package com.playforge.playforge

import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.security.MessageDigest
import java.util.zip.CRC32
import java.util.zip.Inflater

// Fixed 195 four-movement evidence only. No arbitrary files, keys, or guest commands.
internal class GameControl195Evidence {
    companion object {
        private const val WIDTH = 640
        private const val HEIGHT = 480
        private const val MAX_GZIP = 98304
        private const val MAX_XWD = 2097152
        private const val MAX_REPORT = 1048576
        private const val MAX_RECORD = 12014
    }
    data class Proof(val totalTics: Int, val forwardTics: Int, val firstForward: Int,
                     val lastForward: Int, val backwardTics: Int, val firstBackward: Int, val lastBackward: Int,
                     val leftTics: Int, val firstLeft: Int, val lastLeft: Int, val rightTics: Int, val firstRight: Int, val lastRight: Int,
                     val before: String, val middle: String, val after: String, val left: String, val right: String, val recordSha256: String)
    private val ordered = listOf(
        "PF189_GAME_TRANSPORT_OK", "PF191_IDLE_CAPTURE_OK",
        "PF191_EVIDENCE_FRAME_BEGIN before", "PF191_EVIDENCE_FRAME_END before",
        "PF191_HOST_INPUT_READY", "PF191_HOST_FORWARD_TOKEN_ACCEPTED", "PF191_FORWARD_KEY_SENT",
        "PF191_MOVEMENT_CAPTURE_OK", "PF191_EVIDENCE_FRAME_BEGIN middle", "PF191_EVIDENCE_FRAME_END middle",
        "PF194_SECOND_INPUT_READY", "PF194_BACKWARD_TOKEN_ACCEPTED", "PF194_BACKWARD_KEY_SENT", "PF194_SECOND_CAPTURE_OK",
        "PF191_EVIDENCE_FRAME_BEGIN after", "PF191_EVIDENCE_FRAME_END after",
        "PF195_LEFT_INPUT_READY", "PF195_LEFT_TOKEN_ACCEPTED", "PF195_LEFT_KEY_SENT", "PF195_LEFT_CAPTURE_OK",
        "PF191_EVIDENCE_FRAME_BEGIN left", "PF191_EVIDENCE_FRAME_END left",
        "PF195_RIGHT_INPUT_READY", "PF195_RIGHT_TOKEN_ACCEPTED", "PF195_RIGHT_KEY_SENT", "PF195_RIGHT_CAPTURE_OK",
        "PF191_EVIDENCE_FRAME_BEGIN right", "PF191_EVIDENCE_FRAME_END right",
        "PF191_RECORD_QUIT_KEY_SENT", "PF191_RECORDER_EXIT rc=0", "PF191_RECORD_FILE_READY",
        "PF191_EVIDENCE_RECORD_BEGIN", "PF191_EVIDENCE_RECORD_END",
        "PF191_EVIDENCE_TRANSPORT_OK", "PLAYFORGE_VM_WINE_FIXED_TESTS_OK"
    )
    private var event = 0
    private var bytes = 0
    private var active = ""
    private var failed = false
    private var finished = false
    private var verified = false
    private var lastRowLength = 0
    private val payload = StringBuilder()
    private val base64Line = Regex("[A-Za-z0-9+/=]{1,76}")
    private var beforePixels: IntArray? = null
    private var middlePixels: IntArray? = null
    private var afterPixels: IntArray? = null
    private var leftPixels: IntArray? = null
    private var rightPixels: IntArray? = null
    private var proof: Proof? = null

    fun accept(raw: String) {
        check(!failed && !finished)
        try { consume(raw) } catch (e: Exception) {
            failed = true
            payload.setLength(0)
            beforePixels = null
            middlePixels = null
            afterPixels = null
            leftPixels = null
            rightPixels = null
            proof = null
            throw e
        }
    }

    private fun consume(raw: String) {
        require(raw.length <= 4096)
        bytes += raw.toByteArray(Charsets.UTF_8).size + 1
        require(bytes <= MAX_REPORT)
        val line = raw.trimEnd('\r')
        require(!line.contains("LLVM ERROR:") && !line.contains("Kernel panic") &&
            !line.startsWith("PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED") &&
            !line.startsWith("PLAYFORGE_VM_WINE_FAILED"))
        if (active.isNotEmpty() && line != ordered[event]) {
            val limit = if (active == "record") MAX_RECORD else MAX_GZIP
            require(base64Line.matches(line) && (payload.isEmpty() || lastRowLength == 76))
            require(payload.length + line.length <= 4 * ((limit + 2) / 3))
            payload.append(line)
            lastRowLength = line.length
            return
        }
        val relevant = line.startsWith("PF191_") || line.startsWith("PF194_") || line.startsWith("PF195_") || line == ordered.first() || line == ordered.last()
        if (!relevant) return
        require(event < ordered.size && line == ordered[event]) { "Unexpected 195 event" }
        event++
        when (line) {
            "PF191_EVIDENCE_FRAME_BEGIN before" -> begin("before")
            "PF191_EVIDENCE_FRAME_BEGIN middle" -> begin("middle")
            "PF191_EVIDENCE_FRAME_BEGIN after" -> begin("after")
            "PF191_EVIDENCE_FRAME_BEGIN left" -> begin("left")
            "PF191_EVIDENCE_FRAME_BEGIN right" -> begin("right")
            "PF191_EVIDENCE_RECORD_BEGIN" -> begin("record")
            "PF191_EVIDENCE_FRAME_END before" -> beforePixels = decodeXwd(inflate(end("before",MAX_GZIP)))
            "PF191_EVIDENCE_FRAME_END middle" -> middlePixels = decodeXwd(inflate(end("middle",MAX_GZIP)))
            "PF191_EVIDENCE_FRAME_END after" -> afterPixels = decodeXwd(inflate(end("after",MAX_GZIP)))
            "PF191_EVIDENCE_FRAME_END left" -> leftPixels = decodeXwd(inflate(end("left",MAX_GZIP)))
            "PF191_EVIDENCE_FRAME_END right" -> rightPixels = decodeXwd(inflate(end("right",MAX_GZIP)))
            "PF191_EVIDENCE_RECORD_END" -> proof = validateRecord(end("record",MAX_RECORD))
        }
    }

    private fun begin(kind: String) {
        check(active.isEmpty() && payload.isEmpty())
        active = kind
        lastRowLength = 0
    }
    private fun end(kind: String, limit: Int): ByteArray {
        check(active == kind && payload.isNotEmpty())
        val encoded = payload.toString()
        val data = java.util.Base64.getDecoder().decode(encoded)
        require(data.size in 1..limit && java.util.Base64.getEncoder().encodeToString(data) == encoded)
        payload.setLength(0)
        active = ""
        return data
    }
    private fun validateRecord(data: ByteArray): Proof {
        val header = byteArrayOf(109,0,1,1,0,0,0,8,0,1,0,0,0)
        require(data.size in 134..MAX_RECORD && data.copyOfRange(0,13).contentEquals(header) &&
            data.last() == 0x80.toByte() && (data.size-14)%4 == 0)
        val n = (data.size-14)/4
        require(n in 30..3000)
        val groups = Array(4) { mutableListOf<Int>() }
        for (i in 0 until n) {
            val o = 13+4*i
            val forward = data[o].toInt()
            val angle = data[o+2].toInt()
            require(data[o+1].toInt()==0 && data[o+3].toInt()==0)
            val direction = when {
                forward == 0 && angle == 0 -> -1
                forward == 25 && angle == 0 -> 0
                forward == -25 && angle == 0 -> 1
                forward == 0 && angle in 1..5 -> 2
                forward == 0 && angle in -5..-1 -> 3
                else -> throw IllegalArgumentException("Unexpected recorded command")
            }
            if (direction >= 0) groups[direction].add(i)
        }
        require(groups.all { g -> g.size >= 3 && g.zipWithNext().all { (a,b) -> b == a+1 } })
        require(groups[0].first()>=3 && (0..2).all { groups[it+1].first()-groups[it].last()>=4 } && n-1-groups[3].last()>=3)
        val hashes = listOf(beforePixels,middlePixels,afterPixels,leftPixels,rightPixels).map { rgbSha256(checkNotNull(it)) }
        require(hashes.zipWithNext().all { (a,b) -> a!=b })
        val sha = MessageDigest.getInstance("SHA-256").digest(data).joinToString("") { "%02x".format(it.toInt() and 255) }
        return Proof(n,groups[0].size,groups[0].first(),groups[0].last(),groups[1].size,groups[1].first(),groups[1].last(),
            groups[2].size,groups[2].first(),groups[2].last(),groups[3].size,groups[3].first(),groups[3].last(),
            hashes[0],hashes[1],hashes[2],hashes[3],hashes[4],sha)
    }
    fun finish(exit: Int, complete: Boolean): Proof {
        check(!failed && !finished)
        finished = true
        require(exit==0 && complete && event==ordered.size && active.isEmpty())
        return checkNotNull(proof).also { verified = true }
    }
    fun provisionalFrame(index: Int): IntArray {
        check(!failed && !finished)
        require(index in 0..3)
        return checkNotNull(listOf(beforePixels,middlePixels,afterPixels,leftPixels)[index]).copyOf()
    }
    fun frameAfterFinish(index: Int): IntArray {
        check(verified && !failed)
        require(index in 0..4)
        return checkNotNull(listOf(beforePixels,middlePixels,afterPixels,leftPixels,rightPixels)[index]).copyOf()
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
