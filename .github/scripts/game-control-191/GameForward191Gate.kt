package com.playforge.playforge

// Session-local one-shot policy. The UI cannot generate a guest command until
// both readiness channels and the before-frame acceptance have been verified.
internal class GameForward191Gate {
    private var serialReady = false
    private var guestReady = false
    private var beforeAccepted = false
    private var requested = false
    private var sent = false
    private var accepted = false
    private var cancelled = false
    @Synchronized fun markSerialReady() { check(!serialReady && !cancelled); serialReady = true }
    @Synchronized fun markGuestReady() { check(!guestReady && !cancelled); guestReady = true }
    @Synchronized fun markBeforeAccepted() { check(!beforeAccepted && !cancelled); beforeAccepted = true }
    @Synchronized fun canRequest(running: Boolean, foreground: Boolean): Boolean =
        running && foreground && serialReady && guestReady && beforeAccepted && !requested && !cancelled
    @Synchronized fun request(running: Boolean, foreground: Boolean): Boolean {
        if (!canRequest(running, foreground)) return false
        requested = true
        return true
    }
    @Synchronized fun takeToken(running: Boolean, foreground: Boolean): ByteArray? {
        if (!running || !foreground || cancelled || !requested || sent) return null
        sent = true
        return "PF_FORWARD_191\n".toByteArray(Charsets.US_ASCII)
    }
    @Synchronized fun markAccepted() { check(sent && !accepted && !cancelled); accepted = true }
    @Synchronized fun cancel() { cancelled = true }
    @Synchronized fun confirmed(): Boolean = requested && sent && accepted && !cancelled
}
