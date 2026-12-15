package com.playforge.playforge

import java.io.Closeable

/** One producer, one ordered consumer. Capacity is measured in bytes, independent of read fragmentation. */
internal class ReadAhead281(private val consume: (ByteArray, Int) -> Unit) : Closeable {
    private val lock = Object()
    private val ring = ByteArray(65536)
    private var head = 0
    private var used = 0
    private var eof = false
    private var cancelled = false
    private var failure: Throwable? = null
    var waitNs = 0L
        private set
    private var peak = 0
    private var blocks = 0
    private var reads = 0
    private var batches = 0
    private var drainNs = 0L

    private val worker = Thread({
        try {
            val buf = ByteArray(8192)
            while (true) {
                val n = synchronized(lock) {
                    while (used == 0 && !eof && !cancelled) lock.wait()
                    if (cancelled || used == 0) return@Thread
                    val count = minOf(used, buf.size, ring.size - head)
                    ring.copyInto(buf, 0, head, head + count)
                    head = (head + count) % ring.size
                    used -= count
                    batches++
                    lock.notifyAll()
                    count
                }
                consume(buf, n)
            }
        } catch (t: Throwable) {
            synchronized(lock) { failure = t; lock.notifyAll() }
        }
    }, "PlayForge281").apply { isDaemon = true; start() }

    private fun healthy() {
        failure?.let { throw IllegalStateException("Binary consumer failed", it) }
        check(!cancelled)
    }

    fun offer(bytes: ByteArray, n: Int) = synchronized(lock) {
        require(n in 1..8192 && n <= bytes.size)
        healthy()
        check(!eof)
        if (used + n > ring.size) {
            blocks++
            val start = System.nanoTime()
            while (used + n > ring.size) {
                lock.wait()
                healthy()
                check(!eof)
            }
            waitNs += System.nanoTime() - start
        }
        val tail = (head + used) % ring.size
        val first = minOf(n, ring.size - tail)
        bytes.copyInto(ring, tail, 0, first)
        if (first < n) bytes.copyInto(ring, 0, first, n)
        used += n
        peak = maxOf(peak, used)
        reads++
        lock.notifyAll()
    }

    fun drain() {
        val start = System.nanoTime()
        synchronized(lock) { healthy(); check(!eof); eof = true; lock.notifyAll() }
        worker.join()
        synchronized(lock) { healthy(); check(used == 0); drainNs = System.nanoTime() - start }
    }

    fun summary() = synchronized(lock) {
        "Ring281 peak_bytes=$peak capacity=65536 reads=$reads batches=$batches blocks=$blocks drain_us=${drainNs/1000}"
    }

    override fun close() {
        synchronized(lock) { cancelled = true; lock.notifyAll() }
        if (worker.isAlive) worker.interrupt()
        worker.join(5000)
        check(!worker.isAlive)
    }
}
