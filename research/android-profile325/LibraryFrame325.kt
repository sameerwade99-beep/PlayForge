package com.playforge.playforge

/** Bounded readback of the private Xvfb root, not a live Android/game frame stream. */
internal object LibraryFrame325 {
    const val POLICY = "PF325_GUEST_DIAGNOSTIC_POLICY=timeout:2400,verbose:yes,winedebug:+timestamp,+loaddll"
    private const val PREFIX = "PF325_GUEST_FRAME_"
    private const val TRACE = "PF325_APP_TRACE: "
    private const val TRACE_SIZE = "PF325_GUEST_TRACE_BYTES="
    private const val OBS = "PF324_GUEST_X11_OBSERVATION="
    private const val WIDTH = 128
    private const val HEIGHT = 72
    private const val ROW_BYTES = WIDTH * 2
    private val begin = Regex("""PF325_GUEST_FRAME_BEGIN=(\d+) size=128x72 format=rgb565le fnv64=([0-9a-f]{16})""")
    private val row = Regex("""PF325_GUEST_FRAME_ROW=(\d+):(\d+):([0-9a-f]{512})""")
    private val end = Regex("""PF325_GUEST_FRAME_END=(\d+) fnv64=([0-9a-f]{16})""")
    private val obs = Regex("""PF324_GUEST_X11_OBSERVATION=(\d+) x11=ok root=\d+x\d+ children=\d+ scanned=\d+ mapped=(\d+) samples=576 fnv64=([0-9a-f]{16}) .*""")
    data class Frame(val sequence: Int, val rgb565: ByteArray, val rootHash: String) {
        fun argb(): IntArray = IntArray(WIDTH * HEIGHT) { i ->
            val v = (rgb565[i*2].toInt() and 255) or ((rgb565[i*2+1].toInt() and 255) shl 8)
            val r = ((v shr 11) and 31)*255/31
            val g = ((v shr 5) and 63)*255/63
            val b = (v and 31)*255/31
            (0xff shl 24) or (r shl 16) or (g shl 8) or b
        }
    }
    data class Readback(val frames: List<Frame>, val traceBytes: Int, val trace: String)
    private class Active(val seq: Int, val digest: String, val rootHash: String) {
        val bytes = ByteArray(WIDTH*HEIGHT*2)
        var rows = 0
    }
    internal fun fingerprint(bytes: ByteArray): String {
        var h = 14695981039346656037UL
        for (b in bytes) h = (h xor b.toUByte().toULong()) * 1099511628211UL
        return h.toString(16).padStart(16,'0')
    }
    fun parse(raw: String): Readback? = runCatching { strict(raw) }.getOrNull()
    private fun strict(raw: String): Readback {
        check(raw.length <= 4*1024*1024)
        val lines = raw.replace("\r","").lines().filterNot { it.startsWith("PF318_APP_LOG: ") }
        fun unique(marker: String): Int {
            check(lines.count { it == marker } == 1)
            return lines.indexOf(marker)
        }
        val start = unique("PF315_GUEST_EXEC_BEGIN")
        val profile = unique("PF322_GUEST_LAUNCH_PROFILE=godot-gl-compatibility")
        val policy = unique(POLICY)
        val done = unique("PF323_GUEST_OBSERVATION_COMPLETE")
        val drain = unique("PF315_GUEST_WINESERVER_DRAINED")
        val complete = unique("PF315_GUEST_SESSION_COMPLETE")
        check(start<profile && profile<policy && policy<done && done<drain && drain<complete)
        val frames = mutableListOf<Frame>()
        var lastObs: MatchResult? = null
        var active: Active? = null
        for ((idx,line) in lines.withIndex()) {
            if (line.startsWith(OBS)) {
                check(active == null)
                lastObs=obs.matchEntire(line)
            } else if (line.startsWith(PREFIX)) {
                check(profile < idx && idx < done)
                val b=begin.matchEntire(line)
                val r=row.matchEntire(line)
                val e=end.matchEntire(line)
                when {
                    b!=null -> {
                        val seq=b.groupValues[1].toInt()
                        val o=checkNotNull(lastObs)
                        val root=o.groupValues[3]
                        check(active==null && frames.size<4 && seq in 0..119 &&
                            seq==o.groupValues[1].toInt() && o.groupValues[2].toInt()>0)
                        check(frames.lastOrNull()?.let { seq>it.sequence && root!=it.rootHash } ?: true)
                        active=Active(seq,b.groupValues[2],root)
                    }
                    r!=null -> {
                        val a=checkNotNull(active)
                        check(r.groupValues[1].toInt()==a.seq && r.groupValues[2].toInt()==a.rows && a.rows<HEIGHT)
                        val hex=r.groupValues[3]
                        for (i in 0 until ROW_BYTES) {
                            a.bytes[a.rows*ROW_BYTES+i]=hex.substring(i*2,i*2+2).toInt(16).toByte()
                        }
                        a.rows++
                    }
                    e!=null -> {
                        val a=checkNotNull(active)
                        check(e.groupValues[1].toInt()==a.seq && e.groupValues[2]==a.digest &&
                            a.rows==HEIGHT && fingerprint(a.bytes)==a.digest)
                        frames.add(Frame(a.seq,a.bytes,a.rootHash))
                        active=null
                    }
                    else -> error("Malformed frame")
                }
            }
        }
        check(active==null)
        val sizeLine=lines.filter { it.startsWith(TRACE_SIZE) }.single()
        val traceSize=sizeLine.removePrefix(TRACE_SIZE).toInt()
        val sizeIndex=lines.indexOf(sizeLine)
        check(traceSize in 0..16384 && sizeLine==TRACE_SIZE+traceSize && drain<sizeIndex && sizeIndex<complete)
        val traces=lines.withIndex().filter { it.value.startsWith(TRACE) }
        check(traces.isNotEmpty() && traces.all { it.index>sizeIndex && it.index<complete })
        val trace=traces.joinToString("\n") { it.value.removePrefix(TRACE) }
        check(trace.length<=traceSize+1 && trace.length<=16385)
        return Readback(frames,traceSize,trace)
    }
    fun report(raw: String, result: Readback?): String {
        val heading="Guest root snapshots (128x72 RGB565, captured after mapped root changes; not live gameplay)"
        if (result==null) {
            val generic=LibraryOutput318.evidence(raw).lines().contains("PF322_GUEST_LAUNCH_PROFILE=generic")
            return heading+"\n"+if(generic) "PF325_ANDROID_GENERIC_DIAGNOSTICS_UNCHANGED" else "PF325_ANDROID_FRAME_OR_TRACE_EVIDENCE_UNVERIFIED"
        }
        return buildString {
            append(heading)
            append("\nPF325_ANDROID_DIAGNOSTIC_POLICY_REPORTED=timeout:2400,verbose:yes,winedebug:+timestamp,+loaddll")
            append("\nPF325_ANDROID_ROOT_SNAPSHOTS_VERIFIED="+result.frames.size)
            for (frame in result.frames) append("\nPF325_ANDROID_ROOT_SNAPSHOT="+frame.sequence+" bytes="+frame.rgb565.size+" root="+frame.rootHash+" fnv64="+fingerprint(frame.rgb565))
            append("\n\nBounded Wine/Godot diagnostic tail (application text; not trusted status markers)")
            append("\nPF325_ANDROID_TRACE_BYTES_REPORTED="+result.traceBytes+"\n")
            append(result.trace)
        }
    }
}
