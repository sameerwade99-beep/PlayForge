package com.playforge.playforge

import org.junit.Assert.*
import org.junit.Test
import java.io.File
import java.io.ByteArrayOutputStream

class LibraryLive328Test {
    @Test fun exactReviewedHostFramesAndTap() {
        val log = File(checkNotNull(System.getenv("RUNNER_TEMP")), "pf330a-reviewed/godot.log")
        assertTrue(log.isFile)
        val live = LibraryLive328(9)
        live.accept("PF326_GUEST_LIVE_READY=256x144 xtest=1 limit=4096")
        assertEquals(true,live.poll(0,0)["pending"])
        assertEquals("PF326_CAP=1\n",live.command(0))
        val kept = ByteArrayOutputStream()
        val rows = log.readLines().filter { it.startsWith("PF326_GUEST_LIVE_FRAME_") }
        fun feed(seq: Int) {
            for (row in rows.filter { it.substringAfter('=').substringBefore(' ').substringBefore(':') == seq.toString() }) {
                val bytes = (row+"\r\n").toByteArray()
                for (chunk in bytes.asList().chunked(127)) {
                    val part = chunk.toByteArray()
                    live.filter(part,part.size) { b,n -> kept.write(b,0,n) }
                }
            }
        }
        feed(1)
        val first = live.poll(1,0)["frame"] as LibraryLive328.Frame
        assertEquals(1,first.sequence)
        assertEquals(73728,first.rgb.size)
        assertTrue(first.argb().count { ((it shr 8) and 255)>200 && (it and 255)<70 } > 1000)
        assertEquals(0,kept.size())
        assertFalse(live.tap(9,1,256,72,2))
        assertFalse(live.tap(8,1,100,72,2))
        // Replay the actual guest rejection sequence, then a genuinely captured
        // frame and application click beyond the old 512-attempt ceiling.
        val lines = log.readLines()
        for (n in 2..512) {
            val now = (n-1)*10000L
            live.poll(now,1)
            assertEquals("PF326_CAP=$n\n",live.command(now))
            live.accept(lines.single { it == "PF326_GUEST_LIVE_REJECT=$n" })
        }
        val at = 512*10000L
        live.poll(at,1)
        assertEquals("PF326_CAP=513\n",live.command(at))
        feed(513)
        val fresh = live.poll(at+1,1)["frame"] as LibraryLive328.Frame
        assertEquals(513,fresh.sequence)
        assertTrue(fresh.argb().count { ((it shr 8) and 255)>200 && (it and 255)<70 } > 1000)
        val tap = lines.single { it.startsWith("PF326_GUEST_LIVE_TAP=514 ") }
        val xy = Regex("x=(\\d+) y=(\\d+)").find(tap)!!.groupValues
        assertTrue(live.tap(9,513,xy[1].toInt(),xy[2].toInt(),at+2))
        assertEquals("PF326_TAP=514:${xy[1]}:${xy[2]}\n",live.command(at+2))
        live.accept(tap)
        assertEquals(1,live.poll(at+3,513)["tapAcks"])
        assertEquals("PF326_CAP=515\n",live.command(at+3))
        live.accept("PF326_GUEST_LIVE_UNAVAILABLE=515")
        // The Android host emits monotonic sequences rather than skipping directly
        // to 4096 as the stress driver did. Exercise its full range.
        for (n in 516..4095) {
            val now = at+3+(n-515)*5000L
            live.poll(now,513,true,true)
            assertEquals("PF326_CAP=$n\n",live.command(now))
            live.accept("PF326_GUEST_LIVE_UNAVAILABLE=$n")
        }
        val finalAt = at+3+(4096-515)*5000L
        live.poll(finalAt,513,true,true)
        assertEquals("PF326_CAP=4096\n",live.command(finalAt))
        feed(4096)
        val last = live.poll(finalAt+1,513)
        val second = last["frame"] as LibraryLive328.Frame
        assertEquals(4096,second.sequence)
        assertTrue(second.argb().count { ((it shr 16) and 255)>200 && ((it shr 8) and 255)<70 } > 1000)
        assertEquals(0,last["commandsRemaining"])
        assertFalse(live.tap(9,4096,100,72,finalAt+2))
        live.accept(lines.single { it == "PF326_GUEST_LIVE_EXHAUSTED=4096" })
        assertEquals(false,live.poll(finalAt+3,4096)["ready"])
        assertNull(live.command(finalAt+3))
    }
    @Test fun fastCadenceAndReservedCommandsRemainBounded() {
        val live = LibraryLive328(10)
        live.accept("PF326_GUEST_LIVE_READY=256x144 xtest=1 limit=4096")
        live.poll(0,0)
        assertEquals("PF326_CAP=1\n",live.command(0))
        live.accept("PF326_GUEST_LIVE_UNAVAILABLE=1")
        assertEquals(false,live.poll(4999,0,true)["pending"])
        assertEquals(false,live.poll(5000,0)["pending"])
        assertEquals(true,live.poll(5000,0,true)["pending"])
        assertEquals("PF326_CAP=2\n",live.command(5000))
        live.accept("PF326_GUEST_LIVE_UNAVAILABLE=2")
        for (n in 3..4032) {
            val now = (n-1)*5000L
            assertEquals(true,live.poll(now,0,true)["pending"])
            assertEquals("PF326_CAP=$n\n",live.command(now))
            live.accept("PF326_GUEST_LIVE_UNAVAILABLE=$n")
        }
        val reserve = live.poll(4032*5000L,0,true)
        assertEquals(64,reserve["commandsRemaining"])
        assertEquals(false,reserve["pending"])
        assertEquals(true,reserve["canRefresh"])
        for (n in 4033..4096) {
            val now = (n-1)*5000L
            assertEquals(true,live.poll(now,0,true,true)["pending"])
            assertEquals("PF326_CAP=$n\n",live.command(now))
            live.accept("PF326_GUEST_LIVE_UNAVAILABLE=$n")
        }
        val exhausted = live.poll(4096*5000L,0,true,true)
        assertEquals(0,exhausted["commandsRemaining"])
        assertEquals(false,exhausted["pending"])
        assertEquals(false,exhausted["canRefresh"])
        assertNull(live.command(4096*5000L))
    }

    @Test fun tapCannotRepeatBeforeFreshFrame() {
        val live = LibraryLive328(11)
        live.accept("PF326_GUEST_LIVE_READY=256x144 xtest=1 limit=4096")
        live.poll(0,0); live.command(0)
        fun feed(seq: Int) {
            val hash = LibraryLive328.hash(ByteArray(256*144*2))
            live.accept("PF326_GUEST_LIVE_FRAME_BEGIN=$seq size=256x144 format=rgb565le fnv64=$hash")
            for (row in 0 until 144) live.accept("PF326_GUEST_LIVE_FRAME_ROW=$seq:$row:"+"00".repeat(512))
            live.accept("PF326_GUEST_LIVE_FRAME_END=$seq fnv64=$hash")
        }
        feed(1)
        assertEquals(true,live.poll(1,0)["canTap"])
        assertTrue(live.tap(11,1,128,72,2))
        assertEquals("PF326_TAP=2:128:72\n",live.command(2))
        live.accept("PF326_GUEST_LIVE_TAP=2 x=128 y=72")
        assertFalse(live.tap(11,1,128,72,3))
        assertEquals(true,live.poll(3,1)["awaitingFresh"])
        assertEquals("PF326_CAP=3\n",live.command(3))
        feed(3)
        val m = live.poll(4,1)
        assertEquals(false,m["awaitingFresh"])
        assertEquals(true,m["canTap"])
        assertEquals(1,m["tapAcks"])
        assertFalse(live.tap(11,1,128,72,5))
        assertTrue(live.tap(11,3,128,72,5))
    }

    @Test fun refusesLegacyHandshakeAndHonoursGuestExhaustion() {
        val live = LibraryLive328(12)
        live.accept("PF326_GUEST_LIVE_READY=256x144 xtest=1")
        assertEquals(false,live.poll(0,0)["ready"])
        assertNull(live.command(0))
        live.accept("PF326_GUEST_LIVE_READY=256x144 xtest=1 limit=4096")
        assertEquals(true,live.poll(1,0)["ready"])
        assertEquals("PF326_CAP=1\n",live.command(1))
        // Guest attempt count can reach the cap even before host sequence count
        // if malformed serial lines have been received.
        live.accept("PF326_GUEST_LIVE_EXHAUSTED=4096")
        val m=live.poll(2,0,true,true)
        assertEquals(false,m["ready"])
        assertEquals(0,m["commandsRemaining"])
        assertEquals(false,m["pending"])
        assertNull(live.command(2))
        live.accept("PF326_GUEST_LIVE_READY=256x144 xtest=1 limit=4096")
        assertEquals(false,live.poll(3,0)["ready"])
    }

    @Test fun malformedFrameAndUnsolicitedTapNeverAccepted() {
        val live = LibraryLive328(1)
        live.accept("PF326_GUEST_LIVE_READY=256x144 xtest=1 limit=4096")
        live.poll(0,0); live.command(0)
        live.accept("PF326_GUEST_LIVE_FRAME_BEGIN=1 size=256x144 format=rgb565le fnv64=0000000000000000")
        live.accept("PF326_GUEST_LIVE_FRAME_ROW=1:1:"+"00".repeat(512))
        live.accept("PF326_GUEST_LIVE_FRAME_END=1 fnv64=0000000000000000")
        live.accept("PF326_GUEST_LIVE_TAP=1 x=1 y=1")
        assertEquals(0,live.poll(1,0)["frames"])
        assertEquals(0,live.poll(1,0)["tapAcks"])
        assertFalse(live.stop(2)); assertTrue(live.stop(1))
        assertNull(live.command(2))
    }
}
