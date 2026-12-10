package com.playforge.playforge

import android.net.LocalSocket
import android.net.LocalSocketAddress
import android.os.Looper
import android.os.SystemClock
import java.io.File
import java.io.IOException
import java.io.InputStream
import android.system.ErrnoException
import android.system.Os
import android.system.OsConstants
import android.system.StructPollfd
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicInteger

/**
 * Android filesystem-socket owner for the pinned offline Research 220 VM.
 * The launcher must create a private canonical workspace and pass only its
 * own child process; the UI/controller must schedule these blocking calls
 * off the main thread and reconcile the exact console markers.
 * Closing an unfinished session aborts its disposable VM.
 */
internal class GameLocalSockets221 private constructor(
    private val child: Process,
    private val control: LocalSocket,
    private val frames: LocalSocket,
    private val foreground: () -> Boolean
) : AutoCloseable {
    private val closed = AtomicBoolean(false)
    private val readingFrame = AtomicBoolean(false)
    private val readingReady = AtomicBoolean(false)
    // 0 = awaiting consent, 1 = initial token in progress, 2 = sent, 3 = guest click confirmed.
    private val initialClick = AtomicInteger(0)
    private val transport = GameTransport221(control.outputStream, frames.outputStream,
        { SystemClock.elapsedRealtime() }, { abort() })

    val canMove: Boolean get() = !closed.get() && transport.canMove
    val canStopControls: Boolean get() = !closed.get() && transport.canStopControls
    val streamStopSent: Boolean get() = !closed.get() && transport.streamStopSent
    val protocolComplete: Boolean get() = !closed.get() && transport.complete

    private fun active(): Boolean = !closed.get() && child.isAlive && foreground()
    private fun checkWorker() {
        check(Looper.myLooper() != Looper.getMainLooper()) { "Private VM I/O on main thread" }
        check(active()) { "VM session inactive" }
    }

    private inline fun <T> operation(block: () -> T): T {
        try { checkWorker(); return block() } catch (e: Exception) {
            abort()
            throw e
        }
    }

    // Poll before reading: Android LocalSocket's short SO_RCVTIMEO may
    // otherwise surface ordinary idle periods as IOException("Try again").
    // Use typed errno from Os.read, never retry arbitrary IOException or EOF.
    private fun bounded(socket: LocalSocket, timeoutMs: Long): InputStream {
        require(timeoutMs in 1..650000L)
        val end = SystemClock.elapsedRealtime() + timeoutMs
        val descriptor = checkNotNull(socket.fileDescriptor)
        val pfd = StructPollfd().apply {
            fd = descriptor
            events = OsConstants.POLLIN.toShort()
        }
        return GameBoundedRead221(end, { SystemClock.elapsedRealtime() }, ::active,
            { interval ->
                pfd.revents = 0
                val ready = try { Os.poll(arrayOf(pfd),interval) }
                catch (e: ErrnoException) {
                    if (e.errno == OsConstants.EINTR) 0 else throw e
                }
                val events = pfd.revents.toInt()
                check(events and (OsConstants.POLLNVAL or OsConstants.POLLERR) == 0) {
                    "Private VM socket poll error: $events"
                }
                ready > 0 && events and (OsConstants.POLLIN or OsConstants.POLLHUP) != 0
            },
            { bytes, offset, count ->
                try {
                    val n = Os.read(descriptor,bytes,offset,count)
                    if (n == 0) -1 else n
                } catch (e: ErrnoException) {
                    if (e.errno == OsConstants.EAGAIN || e.errno == OsConstants.EINTR) null
                    else throw e
                }
            },
            { Thread.sleep(1) })
    }

    // The original fixed-input regression precedes all game frames on the
    // same private control channel. A real user must consent; never replay
    // this token automatically or accept it as a movement.
    fun sendInitialClick(userConfirmed: Boolean, consoleMarker: String, timeoutMs: Long) = operation {
        check(userConfirmed && consoleMarker == "PF_INPUT_185_READY")
        check(initialClick.compareAndSet(0,1))
        check(readingReady.compareAndSet(false,true))
        try {
            val input = bounded(control,timeoutMs)
            for (c in "PF_ARMED_185\n") check(input.read() == c.code) { "Invalid initial readiness token" }
            control.outputStream.write("PF_CLICK_185\n".toByteArray(Charsets.US_ASCII))
            control.outputStream.flush()
            check(initialClick.compareAndSet(1,2))
        } finally { readingReady.set(false) }
    }

    fun confirmInitialClick(consoleLines: List<String>) = operation {
        val required = listOf("PF_GUI_FRAME_END 0","PF_INPUT_185_READY",
            "PF_INPUT_185_TOKEN_ACCEPTED","PF_INPUT_185_WIN_CLICK_OK","PF_GUI_FRAME_BEGIN 1")
        check(required.all { marker -> consoleLines.count { it == marker } == 1 })
        check(required.map { consoleLines.indexOf(it) }.zipWithNext().all { (a,b) -> a < b })
        check(consoleLines.none { it.startsWith("PF_INPUT_185_HELPER_FAILED") ||
            it.startsWith("PLAYFORGE_VM_WINE_FAILED") })
        check(initialClick.compareAndSet(2,3))
    }

    fun readFrame(timeoutMs: Long): GameFrameWire221.Frame = operation {
        check(initialClick.get() == 3) { "Initial fixed click not confirmed" }
        check(readingFrame.compareAndSet(false,true))
        try { transport.readFrame(bounded(frames,timeoutMs)) }
        finally { readingFrame.set(false) }
    }

    fun acknowledgeDisplayed(frame: GameFrameWire221.Frame) = operation { transport.acknowledgeDisplayed(frame) }

    fun readReady(step: Int, consoleMarker: String, timeoutMs: Long) = operation {
        require(step in 1..13)
        check(initialClick.get() == 3) { "Initial fixed click not confirmed" }
        check(readingReady.compareAndSet(false,true))
        try {
            val expected = "PF_ARMED_198_${step}\n"
            val input = bounded(control,timeoutMs)
            val received = StringBuilder()
            for (c in expected) {
                val b = input.read()
                check(b == c.code) { "Unexpected private control readiness byte" }
                received.append(b.toChar())
            }
            transport.guestReady(step,received.toString(),consoleMarker)
        } finally { readingReady.set(false) }
    }

    fun press(direction: GameSessionPolicy221.Direction) = operation { transport.press(direction) }
    fun release() = operation { transport.release() }
    fun guestAccepted(step: Int, direction: GameSessionPolicy221.Direction) = operation { transport.guestAccepted(step,direction) }
    fun guestDown(step: Int, direction: GameSessionPolicy221.Direction) = operation { transport.guestDown(step,direction) }
    fun guestUp(step: Int, direction: GameSessionPolicy221.Direction) = operation { transport.guestUp(step,direction) }
    fun guestMovementComplete(step: Int, direction: GameSessionPolicy221.Direction) = operation { transport.guestMovementComplete(step,direction) }
    fun stopControls() = operation { transport.stopControls() }
    fun guestControlStop(step: Int) = operation { transport.guestControlStop(step) }
    fun requestStreamStop() = operation { transport.requestStreamStop() }
    fun guestStreamStop(index: Int) = operation { transport.guestStreamStop(index) }

    // Call from a lifecycle watchdog on a worker; closing sockets wakes readers.
    fun abort() {
        if (!closed.compareAndSet(false,true)) return
        try { control.close() } catch (_: IOException) {}
        try { frames.close() } catch (_: IOException) {}
        if (child.isAlive) child.destroyForcibly()
    }

    // Protocol completion alone is not successful game execution. The
    // launcher must separately verify clean child exit and guest evidence.
    override fun close() {
        if (!transport.complete) { abort(); return }
        if (!closed.compareAndSet(false,true)) return
        try { control.close() } catch (_: IOException) {}
        try { frames.close() } catch (_: IOException) {}
    }

    companion object {
        fun connect(child: Process, workspace: File, foreground: () -> Boolean): GameLocalSockets221 {
            check(Looper.myLooper() != Looper.getMainLooper())
            check(workspace.isDirectory && workspace.absolutePath == workspace.canonicalPath)
            fun connectOne(name: String): LocalSocket {
                val path = File(workspace,name)
                check(path.absolutePath == path.canonicalPath)
                check(path.absolutePath.toByteArray(Charsets.UTF_8).size <= 103)
                val deadline = SystemClock.elapsedRealtime() + 15000L
                while (child.isAlive && foreground() && SystemClock.elapsedRealtime() < deadline) {
                    val socket = LocalSocket()
                    try {
                        socket.connect(LocalSocketAddress(path.absolutePath,LocalSocketAddress.Namespace.FILESYSTEM))
                        socket.soTimeout = 250
                        check(child.isAlive && foreground() && SystemClock.elapsedRealtime() <= deadline)
                        return socket
                    } catch (e: Exception) {
                        try { socket.close() } catch (_: IOException) {}
                        if (e !is IOException) throw e
                        Thread.sleep(100)
                    }
                }
                error("Private VM socket unavailable: $name")
            }
            var control: LocalSocket? = null
            var frames: LocalSocket? = null
            try {
                control = connectOne("input185.sock")
                frames = connectOne("binary210.sock")
                return GameLocalSockets221(child,control,frames,foreground)
            } catch (e: Exception) {
                try { control?.close() } catch (_: IOException) {}
                try { frames?.close() } catch (_: IOException) {}
                if (child.isAlive) child.destroyForcibly()
                throw e
            }
        }
    }
}

/** Independently testable absolute-deadline reader: null means transient errno,
 * -1 means EOF, and only a positive read consumes bytes. */
internal class GameBoundedRead221(
    private val deadline: Long,
    private val now: () -> Long,
    private val active: () -> Boolean,
    private val poll: (Int) -> Boolean,
    private val readSome: (ByteArray, Int, Int) -> Int?,
    private val idle: () -> Unit
) : InputStream() {
    override fun read(): Int {
        val b = ByteArray(1)
        return if (read(b,0,1) < 0) -1 else b[0].toInt() and 255
    }

    override fun read(b: ByteArray, off: Int, len: Int): Int {
        if (off < 0 || len < 0 || off > b.size - len) throw IndexOutOfBoundsException()
        if (len == 0) return 0
        while (true) {
            val remaining = deadline - now()
            check(active() && remaining > 0) { "Private VM read timeout or cancellation" }
            if (!poll(minOf(250L,remaining).toInt())) continue
            check(active() && now() < deadline) { "Private VM read timeout or cancellation" }
            val count = minOf(len,16384)
            val n = readSome(b,off,count)
            check(active() && now() <= deadline) { "Private VM read completed outside session" }
            if (n == null) { idle(); continue }
            check(n == -1 || n in 1..count) { "Invalid private VM read count" }
            return n
        }
    }
}
