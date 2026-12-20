package com.playforge.playforge

import org.junit.Assert.*
import org.junit.Test
import java.io.File
import java.io.ByteArrayOutputStream

class LibraryLive328Test {
    @Test fun exactReviewedHostFramesAndTap() {
        val log = File(checkNotNull(System.getenv("RUNNER_TEMP")), "pf326b-reviewed/godot.log")
        assertTrue(log.isFile)
        val live = LibraryLive328(9)
        live.accept("PF326_GUEST_LIVE_READY=256x144 xtest=1")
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
        // Match transport proof sequence: consume a refused capture, then the observed click.
        live.poll(10000,1)
        assertEquals("PF326_CAP=2\n",live.command(10000))
        live.accept("PF326_GUEST_LIVE_REJECT=2")
        val tap = log.readLines().single { it.startsWith("PF326_GUEST_LIVE_TAP=3 ") }
        val xy = Regex("x=(\\d+) y=(\\d+)").find(tap)!!.groupValues
        assertTrue(live.tap(9,1,xy[1].toInt(),xy[2].toInt(),10001))
        assertEquals("PF326_TAP=3:${xy[1]}:${xy[2]}\n",live.command(10001))
        live.accept(tap)
        assertEquals(1,live.poll(10002,1)["tapAcks"])
        assertEquals("PF326_CAP=4\n",live.command(10002))
        feed(4)
        val second = live.poll(10003,1)["frame"] as LibraryLive328.Frame
        assertEquals(4,second.sequence)
        assertTrue(second.argb().count { ((it shr 16) and 255)>200 && ((it shr 8) and 255)<70 } > 1000)
        assertFalse(live.tap(9,1,100,72,10003))
    }
    @Test fun malformedFrameAndUnsolicitedTapNeverAccepted() {
        val live = LibraryLive328(1)
        live.accept("PF326_GUEST_LIVE_READY=256x144 xtest=1")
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
