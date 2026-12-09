package com.playforge.playforge

import android.net.LocalSocket
import android.net.LocalSocketAddress
import android.os.SystemClock
import java.io.File
import java.io.InputStream
import java.io.IOException
import java.net.SocketTimeoutException

// A private, bounded diagnostic transport. The worker exclusively owns the
// socket and decoder. The UI may publish an acknowledgement request, but
// never touches the socket or waits for I/O.
internal class BinaryHd210Bridge(private val encode: (IntArray) -> ByteArray) {
    data class Packet(val index: Int, val bytes: ByteArray)
    private var pending: Packet? = null
    private var offered = false
    private var requested = false
    private var accepted = 0
    private var transportDone = false
    private var finalChecked = false
    @Volatile private var failure = ""

    @Synchronized fun acceptedCount(): Int = accepted
    fun failureDetail(): String = failure

    @Synchronized fun poll(): Packet? {
        if (failure.isNotEmpty() || transportDone || finalChecked || offered) return null
        val p = pending ?: return null
        offered = true
        return p
    }
    @Synchronized fun acknowledge(index: Int): Boolean {
        if (failure.isNotEmpty() || finalChecked || transportDone || !offered ||
            requested || pending?.index != index || accepted != index) return false
        requested = true
        return true
    }
    @Synchronized private fun publish(p: Packet) {
        check(failure.isEmpty() && !transportDone && !finalChecked && pending == null &&
            !offered && !requested && accepted == p.index)
        require(p.bytes.size in 1..1048576) { "HD PNG size outside diagnostic limit" }
        pending = p
    }
    @Synchronized private fun requested(index: Int): Boolean =
        failure.isEmpty() && pending?.index == index && offered && requested && accepted == index
    @Synchronized private fun sent(index: Int) {
        check(requested(index))
        pending = null
        offered = false
        requested = false
        accepted++
    }

    fun run(child: Process, path: File, active: () -> Boolean) {
        var connection: LocalSocket? = null
        var stage = "private socket validation"
        val decoder = BinaryHd209()
        fun running(): Boolean = child.isAlive && active()
        try {
            require(path.name == "binary210.sock") { "Unexpected socket filename" }
            require(path.absolutePath == path.canonicalPath) { "Private socket path is not canonical" }
            require(path.absolutePath.toByteArray(Charsets.UTF_8).size <= 103) { "Private socket path exceeds 103 UTF-8 bytes" }
            stage = "private socket connect"
            val connectEnd = SystemClock.elapsedRealtime() + 15000L
            while (running() && SystemClock.elapsedRealtime() < connectEnd) {
                val attempt = LocalSocket()
                try {
                    attempt.connect(LocalSocketAddress(path.absolutePath, LocalSocketAddress.Namespace.FILESYSTEM))
                    connection = attempt
                    break
                } catch (_: IOException) {
                    attempt.close()
                    Thread.sleep(100)
                }
            }
            val socket = checkNotNull(connection) { "Private HD socket unavailable" }
            stage = "private socket setup"
            socket.soTimeout = 1000
            val raw = socket.inputStream
            val descriptor = checkNotNull(socket.fileDescriptor)
            val pfd = android.system.StructPollfd().apply {
                fd = descriptor
                events = android.system.OsConstants.POLLIN.toShort()
            }
            var deadline = 0L
            val bounded = object : InputStream() {
                override fun read(): Int {
                    val b = ByteArray(1)
                    val n = read(b, 0, 1)
                    return if (n < 0) -1 else b[0].toInt() and 255
                }
                override fun read(b: ByteArray, off: Int, len: Int): Int {
                    if (len == 0) return 0
                    while (true) {
                        check(running() && SystemClock.elapsedRealtime() < deadline) { "HD binary read cancelled or timed out" }
                        pfd.revents = 0
                        val ready = try {
                            android.system.Os.poll(arrayOf(pfd), 250)
                        } catch (e: android.system.ErrnoException) {
                            if (e.errno == android.system.OsConstants.EINTR) 0 else throw e
                        }
                        if (ready == 0) continue
                        try {
                            val n = raw.read(b, off, minOf(len, 16384))
                            check(running() && SystemClock.elapsedRealtime() <= deadline) { "HD binary read completed outside session" }
                            return n
                        } catch (_: SocketTimeoutException) {
                            // Recheck the absolute deadline and lifecycle.
                        }
                    }
                }
            }
            for (i in 0 until BinaryHd209.COUNT) {
                deadline = SystemClock.elapsedRealtime() + (if (i == 0) 650000L else 45000L)
                stage = "read frame $i"
                val frame = decoder.read(bounded)
                check(frame.index == i && running())
                stage = "encode and publish frame $i"
                publish(Packet(i, encode(frame.pixels)))
                stage = "consumer acknowledgement $i"
                val ackEnd = SystemClock.elapsedRealtime() + 15000L
                while (!requested(i)) {
                    check(running() && SystemClock.elapsedRealtime() < ackEnd) { "Flutter binary frame acknowledgement missing: index=$i" }
                    Thread.sleep(20)
                }
                check(running() && SystemClock.elapsedRealtime() <= ackEnd)
                val ack = checkNotNull(decoder.acknowledge(i, child.isAlive, active()))
                stage = "send acknowledgement $i"
                socket.outputStream.write(ack)
                socket.outputStream.flush()
                sent(i)
            }
            stage = "binary decoder completion"
            check(decoder.finish(0, true)) { "Binary decoder incomplete" }
            synchronized(this) { check(accepted == BinaryHd209.COUNT && pending == null); transportDone = true }
        } catch (e: Exception) {
            decoder.cancel()
            synchronized(this) {
                failure = stage + ": " + e.javaClass.simpleName + ": " + (e.message ?: "binary transport failed").take(240)
                pending = null
                offered = false
                requested = false
            }
            if (child.isAlive) child.destroyForcibly()
        } finally {
            try { connection?.close() } catch (_: IOException) {}
        }
    }

    // Native frame evidence is provisional until the VM exits cleanly and
    // the independent console confirms each in-order, in-game guest ACK.
    @Synchronized fun finish(exit: Int, complete: Boolean, report: String): Boolean {
        if (finalChecked) return false
        finalChecked = true
        if (exit != 0 || !complete || !transportDone || failure.isNotEmpty() ||
            pending != null || offered || requested || accepted != BinaryHd209.COUNT) return false
        val lines = report.lineSequence().map { it.trimEnd('\r') }.toList()
        val windows = lines.filter { it.startsWith("PF189_GAME_WINDOW_OK ") }
        if (windows.size != 1 || !Regex("PF189_GAME_WINDOW_OK pid=[1-9][0-9]{0,9}").matches(windows[0])) return false
        val expected = mutableListOf("PF189_ENDOOM_DISABLED_OK", "PF189_SOFTWARE_CONFIG_READY", windows[0])
        for (i in 0 until BinaryHd209.COUNT) {
            expected.add("PF189_GAME_CAPTURE index=$i")
            expected.add("PF207_BINARY_ACK_ALIVE index=$i")
        }
        expected.addAll(listOf("PF189_OBSERVER_EXIT rc=0", "PF189_ENDOOM_CONFIG_RETAINED",
            "PF189_SOFTWARE_CONFIG_RETAINED", "PF189_GAME_DEMO_EXIT_OK", "PF189_GAME_TRANSPORT_OK",
            "PLAYFORGE_VM_WINE_FIXED_TESTS_OK"))
        val actual = lines.filter { line ->
            line.startsWith("PF189_ENDOOM_") || line.startsWith("PF189_SOFTWARE_CONFIG_") ||
                line.startsWith("PF189_GAME_WINDOW") || line.startsWith("PF189_GAME_CAPTURE") ||
                line.startsWith("PF207_BINARY_ACK_ALIVE") || line.startsWith("PF189_OBSERVER_EXIT") ||
                line.startsWith("PF189_GAME_DEMO_EXIT") || line.startsWith("PF189_GAME_TRANSPORT") ||
                line == "PLAYFORGE_VM_WINE_FIXED_TESTS_OK"
        }
        return actual == expected && lines.none {
            it.startsWith("PF190_") || it.startsWith("PF189_GAME_WAIT_FAILED") ||
                it.startsWith("PLAYFORGE_VM_WINE_FAILED") || it.contains("Kernel panic")
        }
    }
}
