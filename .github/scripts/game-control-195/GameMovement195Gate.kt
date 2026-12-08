package com.playforge.playforge

// Exactly four distinct, explicitly requested movements, in one session.
// Each step needs its own serial readiness, guest marker and frame handoff.
internal class GameMovement195Gate {
    private class Step {
        var serial = false
        var guest = false
        var frame = false
        var requested = false
        var sent = false
        var accepted = false
    }
    private val steps = Array(4) { Step() }
    private var cancelled = false
    private fun step(index: Int): Step {
        require(index in 0..3)
        check(!cancelled && (index == 0 || steps[index-1].accepted))
        return steps[index]
    }
    @Synchronized fun markSerialReady(index: Int) {
        val s = step(index); check(!s.serial); s.serial = true
    }
    @Synchronized fun markGuestReady(index: Int) {
        val s = step(index); check(!s.guest); s.guest = true
    }
    @Synchronized fun markFrameAccepted(index: Int) {
        val s = step(index); check(!s.frame); s.frame = true
    }
    @Synchronized fun canRequest(index: Int, running: Boolean, foreground: Boolean): Boolean {
        if (index !in 0..3 || cancelled || !running || !foreground || (index > 0 && !steps[index-1].accepted)) return false
        val s = steps[index]
        return s.serial && s.guest && s.frame && !s.requested
    }
    @Synchronized fun request(index: Int, running: Boolean, foreground: Boolean): Boolean {
        if (!canRequest(index,running,foreground)) return false
        steps[index].requested = true
        return true
    }
    @Synchronized fun takeToken(index: Int, running: Boolean, foreground: Boolean): ByteArray? {
        if (index !in 0..3 || cancelled || !running || !foreground || (index > 0 && !steps[index-1].accepted)) return null
        val s = steps[index]
        if (!s.requested || s.sent) return null
        s.sent = true
        return (when(index) { 0 -> "PF_FORWARD_191\n"; 1 -> "PF_BACKWARD_194\n"; 2 -> "PF_LEFT_195\n"; else -> "PF_RIGHT_195\n" }).toByteArray(Charsets.US_ASCII)
    }
    @Synchronized fun markAccepted(index: Int) {
        val s = step(index); check(s.sent && !s.accepted); s.accepted = true
    }
    @Synchronized fun confirmed(index: Int): Boolean =
        !cancelled && index in 0..3 && steps[index].accepted
    @Synchronized fun confirmedAll(): Boolean = !cancelled && steps.all { it.requested && it.sent && it.accepted }
    @Synchronized fun cancel() { cancelled = true }
}
