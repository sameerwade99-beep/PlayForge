package com.playforge.playforge

import java.io.ByteArrayOutputStream
import java.util.concurrent.atomic.AtomicLong

/** Bounded host-side parser. Only complete, requested, checksum-verified root frames are exposed. */
internal class LibraryLive328(val token: Long) {
    companion object {
        const val W = 256
        const val H = 144
        private const val P = "PF326_GUEST_LIVE_"
        private const val MAX = 4096
        private const val RESERVED = 64
        private const val NORMAL_MS = 10000L
        private const val FAST_MS = 5000L
        private val serial = AtomicLong()
        @Volatile private var current: LibraryLive328? = null
        @Synchronized fun attach(): LibraryLive328 {
            check(current == null)
            return LibraryLive328(serial.incrementAndGet()).also { current = it }
        }
        @Synchronized fun detach(session: LibraryLive328?) { if (current === session) current = null }
        fun active(): LibraryLive328? = current
        fun hash(bytes: ByteArray): String {
            var h = -3750763034362895579L
            for (b in bytes) h = (h xor (b.toLong() and 255L)) * 1099511628211L
            return java.lang.Long.toUnsignedString(h, 16).padStart(16, '0')
        }
    }
    data class Frame(val sequence: Int, val rgb: ByteArray) {
        fun argb(): IntArray = IntArray(W * H) { i ->
            val v = (rgb[i*2].toInt() and 255) or ((rgb[i*2+1].toInt() and 255) shl 8)
            (0xff shl 24) or (((v shr 11) and 31)*255/31 shl 16) or
                (((v shr 5) and 63)*255/63 shl 8) or ((v and 31)*255/31)
        }
    }
    private data class Command(val seq: Int, val x: Int?, val y: Int?, val at: Long, var sent: Boolean = false)
    private data class Draft(val seq: Int, val hash: String, val bytes: ByteArray = ByteArray(W*H*2), var row: Int = 0)
    private var next = 0
    private var ready = false
    private var guestLimitConfirmed = false
    private var guestExhausted = false
    private var pending: Command? = null
    private var draft: Draft? = null
    private var frame: Frame? = null
    private var lastCapture = -100000L
    private var frames = 0
    private var taps = 0
    private var lastTap = 0
    private var freshRequired = false
    private var postTapCapture = false
    private var notice = "waiting"
    @Volatile var stopRequested = false
        private set
    private val line = ByteArrayOutputStream(1200)
    private var passthrough = false

    @Synchronized fun stop(t: Long): Boolean {
        if (t != token) return false
        stopRequested = true
        return true
    }
    @Synchronized fun poll(now: Long, after: Int, fast: Boolean = false, refresh: Boolean = false): Map<String, Any> {
        expire(now)
        val interval = if (fast || refresh) FAST_MS else NORMAL_MS
        val automatic = next < MAX - RESERVED
        if (ready && !stopRequested && pending == null && next < MAX &&
            (automatic || postTapCapture || refresh) && now-lastCapture >= interval) {
            pending = Command(++next,null,null,now)
            lastCapture = now
            postTapCapture = false
        }
        val f = frame
        val result = mutableMapOf<String, Any>("token" to token,"ready" to ready,"pending" to (pending != null),
            "sequence" to (f?.sequence ?: 0),"frames" to frames,"tapAcks" to taps,"lastTap" to lastTap,"notice" to notice,
            "commandsRemaining" to (if (guestExhausted) 0 else MAX-next),"awaitingFresh" to freshRequired,
            "canTap" to (ready && !stopRequested && pending == null && !freshRequired && f != null && next < MAX-1),
            "canRefresh" to (ready && !stopRequested && pending == null && next < MAX && now-lastCapture >= FAST_MS))
        if (f != null && f.sequence != after) result["frame"] = f
        return result
    }
    @Synchronized fun tap(t: Long, seq: Int, x: Int, y: Int, now: Long): Boolean {
        expire(now)
        if (t != token || !ready || stopRequested || pending != null || frame?.sequence != seq ||
            x !in 0 until W || y !in 0 until H || freshRequired || next >= MAX-1) return false
        pending = Command(++next,x,y,now)
        freshRequired = true
        postTapCapture = true
        return true
    }
    @Synchronized fun command(now: Long): String? {
        expire(now)
        val p = pending ?: return null
        if (p.sent || !ready || stopRequested) return null
        p.sent = true
        return if (p.x == null) "PF326_CAP=${p.seq}\n" else "PF326_TAP=${p.seq}:${p.x}:${p.y}\n"
    }
    private fun expire(now: Long) {
        if (pending?.let { now-it.at > 90000L } == true) { pending = null; draft = null; notice = "response timeout" }
    }
    private fun reject() { pending = null; draft = null; notice = "invalid response" }
    @Synchronized fun accept(s: String) {
        if (s == P+"READY=256x144 xtest=1 limit=4096") {
            if (!guestLimitConfirmed && next == 0 && !stopRequested) {
                ready = true; guestLimitConfirmed = true; notice = "ready"
            }
            return
        }
        if (s == P+"EXHAUSTED=4096" && guestLimitConfirmed) {
            guestExhausted = true; ready = false; pending = null; draft = null; notice = "command budget exhausted"
            return
        }
        if (s == P+"STOPPED" || s.startsWith(P+"FAILURE=")) { ready = false; pending = null; draft = null; notice = "stopped"; return }
        val p = pending ?: return
        if (!p.sent) return
        val start = P+"FRAME_BEGIN=${p.seq} size=256x144 format=rgb565le fnv64="
        val end = P+"FRAME_END=${p.seq} fnv64="
        val row = P+"FRAME_ROW=${p.seq}:"
        when {
            s == P+"REJECT=${p.seq}" || s == P+"UNAVAILABLE=${p.seq}" -> { pending = null; draft = null; notice = "not available" }
            p.x != null && s == P+"TAP=${p.seq} x=${p.x} y=${p.y}" -> {
                taps++; lastTap = p.seq; pending = null; notice = "tap acknowledged"; lastCapture = -100000L
            }
            p.x == null && s.startsWith(start) -> {
                val h = s.substring(start.length)
                if (draft != null || !h.matches(Regex("[0-9a-f]{16}"))) reject() else draft = Draft(p.seq,h)
            }
            p.x == null && s.startsWith(row) -> {
                val d = draft
                if (d == null || d.row >= H) { reject(); return }
                val prefix = row+"${d.row}:"
                if (!s.startsWith(prefix) || s.length != prefix.length+W*4) { reject(); return }
                for (i in 0 until W*2) {
                    val a = Character.digit(s[prefix.length+i*2],16); val b = Character.digit(s[prefix.length+i*2+1],16)
                    if (a < 0 || b < 0) { reject(); return }
                    d.bytes[d.row*W*2+i] = ((a shl 4) or b).toByte()
                }
                d.row++
            }
            p.x == null && s.startsWith(end) -> {
                val d = draft
                if (d == null || d.row != H || s != end+d.hash || hash(d.bytes) != d.hash) { reject(); return }
                frame = Frame(d.seq,d.bytes); frames++; pending = null; draft = null; freshRequired = false; notice = "frame verified"
            }
        }
    }
    /** Strip only the large live protocol records, retain all other raw serial bytes. */
    fun filter(bytes: ByteArray, n: Int, retain: (ByteArray, Int) -> Unit) {
        val out = ByteArrayOutputStream(n)
        for (i in 0 until n) {
            val b = bytes[i].toInt() and 255
            if (passthrough) { out.write(b); if (b == 10) passthrough = false; continue }
            line.write(b)
            if (b == 10) {
                val raw = line.toByteArray(); line.reset()
                val s = String(raw, Charsets.US_ASCII).trimEnd('\r','\n')
                if (s.startsWith(P)) {
                    accept(s)
                    if (!s.startsWith(P+"FRAME_")) out.write(raw)
                } else out.write(raw)
            } else if (line.size() >= 4096) {
                out.write(line.toByteArray()); line.reset(); passthrough = true
            }
        }
        val result = out.toByteArray(); if (result.isNotEmpty()) retain(result,result.size)
    }
    fun finish(retain: (ByteArray, Int) -> Unit) {
        val raw = line.toByteArray(); line.reset(); if (raw.isNotEmpty()) retain(raw,raw.size)
    }
    @Synchronized fun summary(): String = "PF328_ANDROID_LIVE_ROOT_FRAMES_VERIFIED=$frames\nPF328_ANDROID_XTEST_TAP_ACKS=$taps\nPF329_ANDROID_LIVE_COMMANDS_USED=$next\nPF329_ANDROID_LIVE_COMMANDS_REMAINING=${if (guestExhausted) 0 else MAX-next}\nPF330_ANDROID_LIVE_COMMAND_LIMIT=$MAX\nPF330_ANDROID_GUEST_LIMIT_CONFIRMED=$guestLimitConfirmed\nPF330_ANDROID_GUEST_LIMIT_EXHAUSTED=$guestExhausted\nPF330_ANDROID_LIVE_COMMANDS_USED=$next\nPF330_ANDROID_LIVE_COMMANDS_REMAINING=${if (guestExhausted) 0 else MAX-next}"
}
