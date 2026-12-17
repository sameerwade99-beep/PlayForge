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

    @Test fun stagingCopiesExactBytesAndRejectsOverflow() {
        val bytes = "abc".toByteArray()
        val out = java.io.ByteArrayOutputStream()
        assertEquals(3L to "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
            GameStage306.copy(ByteArrayInputStream(bytes), out, 3) {})
        org.junit.Assert.assertArrayEquals(bytes, out.toByteArray())
        val rejected = java.io.ByteArrayOutputStream()
        assertThrows(Exception::class.java) { GameStage306.copy(ByteArrayInputStream(bytes), rejected, 2) {} }
        assertEquals(0, rejected.size())
        assertThrows(Exception::class.java) {
            GameStage306.copy(ByteArrayInputStream(bytes), rejected, 3) { error("space") }
        }
        assertEquals(0, rejected.size())
    }
    @Test fun stagingPathsAndProfilesAreBounded() {
        assertEquals("bin/game.exe", GameStage306.relative("bin/game.exe"))
        for (path in listOf("../game.exe", "/game.exe", "bin//game.exe", "C:/game.exe", "bin/NUL.exe", "bin/name."))
            assertThrows(Exception::class.java) { GameStage306.relative(path) }
        assertEquals(listOf("-smp", "8", "-m", "3072"),
            GameStage306.profile(8, 3072, "1280x720"))
        assertThrows(Exception::class.java) { GameStage306.profile(16, 3072, "1280x720") }
        assertThrows(Exception::class.java) { GameStage306.profile(8, 8192, "1280x720") }
        assertThrows(Exception::class.java) { GameStage306.profile(8, 3072, "invalid") }
    }
}
