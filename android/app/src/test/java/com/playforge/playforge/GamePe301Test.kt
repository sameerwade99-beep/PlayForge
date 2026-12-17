package com.playforge.playforge

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test
import java.io.ByteArrayInputStream

class GamePe301Test {
    private fun fixture(machine: Int = 0x8664, magic: Int = 0x20b): ByteArray {
        val b = ByteArray(512)
        fun word(i: Int, v: Int) { b[i] = v.toByte(); b[i+1] = (v shr 8).toByte() }
        b[0] = 0x4d; b[1] = 0x5a; b[60] = 64
        b[64] = 0x50; b[65] = 0x45
        word(68, machine); word(84, 240); word(86, 2); word(88, magic)
        return b
    }
    @Test fun recognisesX86AndX64() {
        assertEquals("x86_64", GamePe301.inspect(ByteArrayInputStream(fixture())))
        assertEquals("x86", GamePe301.inspect(ByteArrayInputStream(fixture(0x14c, 0x10b))))
    }
    @Test fun rejectsInvalidHeaders() {
        assertThrows(Exception::class.java) { GamePe301.inspect(ByteArrayInputStream(ByteArray(64))) }
        assertThrows(Exception::class.java) { GamePe301.inspect(ByteArrayInputStream(fixture().copyOf(80))) }
        assertThrows(Exception::class.java) { GamePe301.inspect(ByteArrayInputStream(fixture(0xaa64))) }
        assertThrows(Exception::class.java) { GamePe301.inspect(ByteArrayInputStream(fixture(0x14c, 0x20b))) }
        val dll = fixture().apply { this[87] = 0x20 }
        assertThrows(Exception::class.java) { GamePe301.inspect(ByteArrayInputStream(dll)) }
        val badOffset = fixture().apply { this[63] = 0x7f }
        assertThrows(Exception::class.java) { GamePe301.inspect(ByteArrayInputStream(badOffset)) }
    }
}
