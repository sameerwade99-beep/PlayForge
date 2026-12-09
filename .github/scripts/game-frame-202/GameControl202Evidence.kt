package com.playforge.playforge

import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.security.MessageDigest
import java.util.zip.CRC32
import java.util.zip.Inflater

// Bounded 202 HD host-selected movement evidence only. No arbitrary files, keys, or guest commands.
internal class GameControl202Evidence(private val requestedDirection: (Int) -> String?, private val releaseSent: (Int) -> Boolean) {
    companion object {
        private const val WIDTH = 1280
        private const val HEIGHT = 720
        private const val MAX_GZIP = 262144
        private const val MAX_XWD = 4194304
        private const val MAX_REPORT = 16777216
        private const val MAX_RECORD = 12014
    }
    data class Movement(val direction: String, val first: Int, val last: Int)
    data class Proof(val totalTics: Int, val commands: List<Movement>, val hashes: List<String>, val recordSha256: String)
    private val directions = listOf("FORWARD","BACKWARD","LEFT","RIGHT")
    private val choices = mutableListOf<String>()
    private val ordered = buildList<String> {
        addAll(listOf("PF189_GAME_TRANSPORT_OK","PF191_IDLE_CAPTURE_OK",
            "PF191_EVIDENCE_FRAME_BEGIN frame0","PF191_EVIDENCE_FRAME_END frame0"))
        for (i in 1..5) {
            add("PF198_READY $i"); add("@ACK:$i"); add("@DOWN:$i"); add("@UP:$i"); add("@HELPER:$i"); add("@KEY:$i")
            add("PF191_EVIDENCE_FRAME_BEGIN frame$i"); add("PF191_EVIDENCE_FRAME_END frame$i")
        }
        addAll(listOf("PF191_RECORD_QUIT_KEY_SENT","PF191_RECORDER_EXIT rc=0","PF191_RECORD_FILE_READY",
            "PF191_EVIDENCE_RECORD_BEGIN","PF191_EVIDENCE_RECORD_END","PF191_EVIDENCE_TRANSPORT_OK",
            "PLAYFORGE_VM_WINE_FIXED_TESTS_OK"))
    }
    private fun expected(marker: String): String {
        if (!marker.startsWith("@")) return marker
        val i=marker.substringAfter(':').toInt()
        val direction=if (marker.startsWith("@ACK:")) {
            check(choices.size==i-1)
            checkNotNull(requestedDirection(i-1)).also { require(it in directions) }
        } else choices[i-1]
        return when(marker.substringBefore(':')) {
            "@ACK" -> "PF198_ACCEPTED $i $direction"
            "@DOWN" -> "PF198_DOWN $i $direction"
            "@UP" -> { check(releaseSent(i-1)); "PF198_UP $i $direction" }
            "@KEY" -> "PF198_KEY_SENT $i $direction"
            "@HELPER" -> when(direction) {
                "FORWARD" -> "PF191_FORWARD_KEY_SENT"
                "BACKWARD" -> "PF194_BACKWARD_KEY_SENT"
                "LEFT" -> "PF195_LEFT_KEY_SENT"
                else -> "PF195_RIGHT_KEY_SENT"
            }
            else -> error("Unknown marker")
        }
    }
    private var event = 0
    private var bytes = 0
    private var active = ""
    private var failed = false
    private var finished = false
    private var verified = false
    private var lastRowLength = 0
    private val payload = StringBuilder()
    private val base64Line = Regex("[A-Za-z0-9+/=]{1,76}")
    private val frames = arrayOfNulls<IntArray>(6)
    private var proof: Proof? = null

    fun accept(raw: String) {
        check(!failed && !finished)
        try { consume(raw) } catch (e: Exception) {
            failed = true
            payload.setLength(0)
            frames.fill(null)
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
        val relevant = line.startsWith("PF191_") || line.startsWith("PF194_") || line.startsWith("PF195_") || line.startsWith("PF198_") || line == ordered.first() || line == ordered.last()
        if (!relevant) return
        require(event < ordered.size && line == expected(ordered[event])) { "Unexpected 202 control event" }
        if (ordered[event].startsWith("@ACK:")) choices.add(line.substringAfterLast(' '))
        event++
        when {
            line.startsWith("PF191_EVIDENCE_FRAME_BEGIN frame") -> begin(line.substringAfterLast(' '))
            line.startsWith("PF191_EVIDENCE_FRAME_END frame") -> {
                val kind=line.substringAfterLast(' ')
                val index=kind.removePrefix("frame").toInt()
                check(index in 0..5 && frames[index]==null)
                frames[index]=decodeXwd(inflate(end(kind,MAX_GZIP)))
            }
            line=="PF191_EVIDENCE_RECORD_BEGIN" -> begin("record")
            line=="PF191_EVIDENCE_RECORD_END" -> proof=validateRecord(end("record",MAX_RECORD))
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
        val groups=mutableListOf<Movement>()
        for(i in 0 until n) {
            val o=13+4*i
            val f=data[o].toInt()
            val a=data[o+2].toInt()
            require(data[o+1].toInt()==0 && data[o+3].toInt()==0)
            val d=when {
                f==0 && a==0 -> continue
                f==25 && a==0 -> "FORWARD"
                f==-25 && a==0 -> "BACKWARD"
                f==0 && a in 1..5 -> "LEFT"
                f==0 && a in -5..-1 -> "RIGHT"
                else -> error("Unexpected recorded command")
            }
            val last=groups.lastOrNull()
            if(last!=null && last.last==i-1) {
                require(last.direction==d)
                groups[groups.lastIndex]=last.copy(last=i)
            } else groups.add(Movement(d,i,i))
            require(groups.size<=5)
        }
        require(choices.size==5 && groups.map { it.direction }==choices)
        require(groups.all { it.last-it.first+1 in 3..90 })
        require(groups.first().first>=3 && groups.zipWithNext().all { (a,b) -> b.first-a.last>=4 } && n-1-groups.last().last>=3)
        val hashes=frames.map { rgbSha256(checkNotNull(it)) }
        require(hashes.zipWithNext().all { (a,b) -> a!=b })
        val sha = MessageDigest.getInstance("SHA-256").digest(data).joinToString("") { "%02x".format(it.toInt() and 255) }
        return Proof(n,groups.toList(),hashes,sha)
    }
    fun finish(exit: Int, complete: Boolean): Proof {
        check(!failed && !finished)
        finished = true
        require(exit==0 && complete && event==ordered.size && active.isEmpty())
        return checkNotNull(proof).also { verified = true }
    }
    fun provisionalFrame(index: Int): IntArray {
        check(!failed && !finished)
        require(index in 0..4)
        return checkNotNull(frames[index]).copyOf()
    }
    fun frameAfterFinish(index: Int): IntArray {
        check(verified && !failed)
        require(index in 0..5)
        return checkNotNull(frames[index]).copyOf()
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
