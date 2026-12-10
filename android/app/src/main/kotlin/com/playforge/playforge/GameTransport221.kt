package com.playforge.playforge

import java.io.InputStream
import java.io.OutputStream

/**
 * Bounded protocol adapter for Research 220. The owner supplies private
 * serial streams, bounded I/O deadlines, verified console events and VM
 * termination on failure. Never call blocking I/O on the Android main thread.
 * This class does not launch QEMU or own the Android lifecycle.
 */
internal class GameTransport221(
    private val controlOut: OutputStream,
    private val frameOut: OutputStream,
    private val clockMs: () -> Long,
    private val abortVm: () -> Unit
) {
    private val policy = GameSessionPolicy221()
    private var index = 0
    private var pending: GameFrameWire221.Frame? = null
    private var reading = false
    private var failed = false
    private var stopWritten = false
    private var streamEnded = false
    private var requested: Pair<Int, GameSessionPolicy221.Direction>? = null
    private var accepted: Pair<Int, GameSessionPolicy221.Direction>? = null
    private var stopRequested = false

    // All mutable state and writes are serialized. A blocking frame read is
    // deliberately outside the lock so a direction release can still be sent.
    private inline fun <T> guarded(block: () -> T): T = synchronized(this) {
        check(!failed) { "Session aborted" }
        try {
            block()
        } catch (e: Exception) {
            failed = true
            pending = null
            try { abortVm() } catch (cleanup: Exception) { e.addSuppressed(cleanup) }
            throw e
        }
    }

    val canMove: Boolean get() = synchronized(this) { !failed && policy.canMove }
    val canStopControls: Boolean get() = synchronized(this) { !failed && policy.canStopControls }
    val streamStopSent: Boolean get() = synchronized(this) { !failed && stopWritten }
    val complete: Boolean get() = synchronized(this) { !failed && streamEnded && policy.controlsStopped }

    fun readFrame(input: InputStream): GameFrameWire221.Frame {
        val expected = guarded {
            check(!reading && pending == null && !stopWritten && index in 0..63)
            reading = true
            index
        }
        val frame = try {
            GameFrameWire221.read(input, expected)
        } catch (e: Exception) {
            guarded<Unit> { throw e }
            throw e
        }
        return guarded {
            check(reading && pending == null && frame.index == index)
            reading = false
            pending = frame
            frame
        }
    }

    // The owner calls only after presenting/accepting the exact pending frame.
    fun acknowledgeDisplayed(frame: GameFrameWire221.Frame) = guarded {
        check(pending === frame)
        val reply = policy.frameReply(index, clockMs(), stopRequested)
        frameOut.write(reply.bytes())
        frameOut.flush()
        policy.frameReplyWritten(reply, clockMs())
        index++
        pending = null
        stopWritten = reply.stop
    }

    // Both the private serial readiness token and console marker must match.
    fun guestReady(step: Int, serialToken: String, marker: String) = guarded {
        check(accepted == null && requested == null)
        check(serialToken == "PF_ARMED_198_${step}\n" && marker == "PF198_READY $step")
        policy.guestReady(step)
    }

    fun press(direction: GameSessionPolicy221.Direction) = guarded {
        val token = policy.press(direction)
        requested = policy.nextControlStep to direction
        send(token)
    }

    fun release() = guarded { send(policy.release()) }

    fun guestAccepted(step: Int, direction: GameSessionPolicy221.Direction) = guarded {
        check(accepted == null && requested == (step to direction))
        accepted = step to direction
    }

    fun guestDown(step: Int, direction: GameSessionPolicy221.Direction) = guarded {
        check(accepted == (step to direction))
        policy.guestDown(step, direction)
    }

    fun guestUp(step: Int, direction: GameSessionPolicy221.Direction) = guarded {
        check(accepted == (step to direction))
        policy.guestUp(step, direction)
    }

    fun guestMovementComplete(step: Int, direction: GameSessionPolicy221.Direction) = guarded {
        check(accepted == (step to direction))
        policy.guestMovementComplete(step, direction)
        accepted = null
        requested = null
    }

    fun stopControls() = guarded { send(policy.stopControls()) }
    fun guestControlStop(step: Int) = guarded { policy.guestControlStop(step) }
    fun requestStreamStop() = guarded {
        check(!stopWritten)
        stopRequested = true
    }

    fun guestStreamStop(index: Int) = guarded {
        check(!streamEnded)
        policy.guestStreamStop(index)
        streamEnded = true
    }

    private fun send(token: String) {
        controlOut.write(token.toByteArray(Charsets.US_ASCII))
        controlOut.flush()
    }
}
