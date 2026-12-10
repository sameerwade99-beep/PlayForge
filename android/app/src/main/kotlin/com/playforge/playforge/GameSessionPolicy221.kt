package com.playforge.playforge

import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Research 220 protocol policy, isolated from the existing 218 diagnostic.
 * The future transport adapter must serialize calls, validate frames before
 * acknowledging, confirm guest markers, and abort its VM on any violation.
 * No socket writes, automatic touches, or successful session claims here.
 */
internal class GameSessionPolicy221 {
    enum class Direction { FORWARD, BACKWARD, LEFT, RIGHT }
    private enum class Control { WAIT_READY, READY, DOWN_SENT, DOWN_CONFIRMED, UP_SENT, UP_CONFIRMED, STOP_SENT, STOPPED }
    private var state = Control.WAIT_READY
    private var direction: Direction? = null
    private var completed = 0
    private var nextFrame = 0
    private var firstPreviewMs: Long? = null
    private var lastAckMs = -1L
    private var frameStopConfirmed = false
    private var pendingReply: FrameReply? = null

    internal data class FrameReply(val index: Int, val stop: Boolean) {
        fun bytes(): ByteArray = ByteBuffer.allocate(8).order(ByteOrder.BIG_ENDIAN)
            .put(if (stop) byteArrayOf(80, 83, 84, 80) else byteArrayOf(80, 65, 67, 75))
            .putInt(index).array()
    }

    val nextControlStep: Int get() = completed + 1
    val movements: Int get() = completed
    val controlsStopped: Boolean get() = state == Control.STOPPED
    val canMove: Boolean get() = state == Control.READY && firstPreviewMs != null && completed < 12
    val canStopControls: Boolean get() = state == Control.READY && completed in 1..12

    fun guestReady(step: Int) {
        check(state == Control.WAIT_READY && step == nextControlStep && step in 1..13)
        state = Control.READY
    }

    fun press(value: Direction): String {
        check(canMove)
        direction = value
        state = Control.DOWN_SENT
        return "PF198_${nextControlStep}_${value.name}_DOWN\n"
    }

    fun guestDown(step: Int, value: Direction) {
        check(state == Control.DOWN_SENT && step == nextControlStep && value == direction)
        state = Control.DOWN_CONFIRMED
    }

    fun release(): String {
        check(state == Control.DOWN_CONFIRMED)
        state = Control.UP_SENT
        return "PF198_${nextControlStep}_${checkNotNull(direction).name}_UP\n"
    }

    fun guestUp(step: Int, value: Direction) {
        check(state == Control.UP_SENT && step == nextControlStep && value == direction)
        state = Control.UP_CONFIRMED
    }

    fun guestMovementComplete(step: Int, value: Direction) {
        check(state == Control.UP_CONFIRMED && step == nextControlStep && value == direction)
        completed++
        direction = null
        state = Control.WAIT_READY
    }

    fun stopControls(): String {
        check(canStopControls)
        state = Control.STOP_SENT
        return "PF220_STOP_${nextControlStep}\n"
    }

    fun guestControlStop(step: Int) {
        check(state == Control.STOP_SENT && step == nextControlStep)
        state = Control.STOPPED
    }

    // Call only for a validated frame that the UI accepted. Time is monotonic.
    // Stop is explicit; hitting the safety ceiling without a legal stop is failure.
    fun frameReply(index: Int, nowMs: Long, stopRequested: Boolean): FrameReply {
        check(pendingReply == null && !frameStopConfirmed && index == nextFrame && index in 0..63)
        check(nowMs >= 0 && nowMs >= lastAckMs)
        val start = firstPreviewMs
        val eligible = controlsStopped && index in 31..63 && start != null && nowMs - start >= 15000L
        val stop = stopRequested && eligible
        check(index != 63 || stop) { "HD safety ceiling without explicit stop" }
        return FrameReply(index, stop).also { pendingReply = it }
    }

    // Call only after the entire PACK/PSTP reply has been written successfully.
    fun frameReplyWritten(reply: FrameReply, nowMs: Long) {
        check(pendingReply === reply && nowMs >= 0 && nowMs >= lastAckMs)
        if (reply.index == 20) firstPreviewMs = nowMs
        lastAckMs = nowMs
        nextFrame++
        frameStopConfirmed = reply.stop
        pendingReply = null
    }

    fun guestStreamStop(index: Int) {
        check(frameStopConfirmed && index == nextFrame - 1 && controlsStopped)
    }
}
