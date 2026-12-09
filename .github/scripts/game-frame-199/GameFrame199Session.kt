package com.playforge.playforge

// Session-local bridge. A frame is provisional until the stream has completed
// and the consumer has explicitly acknowledged every ordered packet.
// The caller must supply actual foreground and process-liveness observations.
internal class GameFrame199Session(private val encode: (IntArray) -> ByteArray) {
    companion object {
        const val COUNT = GameFrame199Stream.COUNT
        const val MAX_FRAME_BYTES = 1048576
        const val MAX_QUEUE_BYTES = COUNT * MAX_FRAME_BYTES
    }
    data class Packet(val index: Int, val bytes: ByteArray)
    private val decoder = GameFrame199Stream()
    private val queue = java.util.ArrayDeque<Packet>()
    private val hashes = mutableListOf<String>()
    private var queuedBytes = 0
    private var inFlight: Int? = null
    private var acknowledged = 0
    private var stopped = false
    private var finished = false

    @Synchronized fun accept(line: String) {
        check(!stopped && !finished)
        try {
            val frame = decoder.accept(line) ?: return
            check(frame.index == hashes.size && frame.index < COUNT)
            val bytes = encode(frame.pixels)
            check(bytes.size in 1..MAX_FRAME_BYTES && queuedBytes <= MAX_QUEUE_BYTES - bytes.size)
            hashes.add(decoder.rgbSha256(frame.pixels))
            queue.addLast(Packet(frame.index, bytes.copyOf()))
            queuedBytes += bytes.size
        } catch (e: Exception) {
            cancel()
            throw e
        }
    }

    @Synchronized fun poll(processAlive: Boolean, foreground: Boolean): Packet? {
        if (stopped || finished || !processAlive || !foreground || inFlight != null) return null
        val packet = queue.pollFirst() ?: return null
        check(packet.index == acknowledged)
        queuedBytes -= packet.bytes.size
        inFlight = packet.index
        return packet
    }

    @Synchronized fun acknowledge(index: Int, processAlive: Boolean, foreground: Boolean): Boolean {
        if (stopped || finished || !processAlive || !foreground || index != acknowledged || inFlight != index) return false
        inFlight = null
        acknowledged++
        return true
    }

    @Synchronized fun acceptedCount(): Int = acknowledged

    @Synchronized fun cancel() {
        stopped = true
        queue.clear()
        queuedBytes = 0
        inFlight = null
    }

    @Synchronized fun finish(exit: Int, complete: Boolean, transcript: Sequence<String>): Boolean {
        if (stopped || finished) return false
        finished = true
        return try {
            val valid = decoder.finish(exit, complete)
            val replay = GameFrame199Stream()
            val replayHashes = transcript.mapNotNull { replay.accept(it)?.let { f -> replay.rgbSha256(f.pixels) } }.toList()
            valid && replay.finish(exit, complete) && hashes.size == COUNT &&
                replayHashes == hashes && acknowledged == COUNT && queue.isEmpty() && inFlight == null
        } catch (_: Exception) {
            false
        } finally {
            queue.clear()
            queuedBytes = 0
            inFlight = null
        }
    }
}
