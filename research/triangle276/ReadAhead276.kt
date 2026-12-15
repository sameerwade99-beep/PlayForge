package com.playforge.playforge

import java.util.concurrent.Executors
import java.util.concurrent.Future
import java.util.concurrent.TimeUnit

// At most one frame's worth of Base64 chunks ahead of the active callback.
internal class ReadAhead276(private val consume: (ByteArray, Int) -> Unit) : java.io.Closeable {
    private val worker = Executors.newSingleThreadExecutor()
    private val jobs = java.util.ArrayDeque<Future<*>>()
    @Volatile private var failed = false
    var waitNs = 0L
        private set

    fun offer(bytes: ByteArray, n: Int) {
        require(n in 1..8192 && n <= bytes.size)
        if (jobs.size == 4) {
            val start = System.nanoTime()
            jobs.removeFirst().get()
            waitNs += System.nanoTime() - start
        }
        val owned = bytes.copyOf(n)
        jobs.addLast(worker.submit {
            check(!failed)
            try { consume(owned, n) }
            catch (t: Throwable) { failed = true; throw t }
        })
    }

    fun drain() {
        while (jobs.isNotEmpty()) jobs.removeFirst().get()
    }

    override fun close() {
        failed = true
        worker.shutdownNow()
        check(worker.awaitTermination(5, TimeUnit.SECONDS))
    }
}
