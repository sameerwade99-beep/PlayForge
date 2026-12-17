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

    private fun sha(bytes: ByteArray) = java.security.MessageDigest.getInstance("SHA-256").digest(bytes)
        .joinToString("") { "%02x".format(it.toInt() and 255) }

    @Test fun guestDiskWritesPortableUstarAndIndependentHashes() {
        val tmp = java.nio.file.Files.createTempDirectory("pf307-test").toFile().canonicalFile
        try {
            val root = java.io.File(tmp, "files").apply { mkdir() }
            val payloads = mapOf("Game Probe.exe" to "MZ fixture".toByteArray(),
                "Game Data/asset.dat" to ByteArray(513) { (it % 256).toByte() },
                "a".repeat(110) + "/zero.bin" to ByteArray(0))
            val entries = payloads.map { (path, bytes) ->
                java.io.File(root, path).apply { parentFile!!.mkdirs(); writeBytes(bytes) }
                GameDisk307.Entry(path, bytes.size.toLong(), sha(bytes))
            }
            val disk = java.io.File(tmp, "game.raw")
            val checksums = java.io.File(tmp, "expected.sha256")
            val proof = GameDisk307.write(root, entries, disk, checksums) {}
            val bytes = disk.readBytes()
            assertEquals(GameDisk307.diskBytes(entries), proof.bytes)
            assertEquals(sha(bytes), proof.sha256)
            assertEquals(sha(checksums.readBytes()), proof.checksumsSha256)
            assertEquals(0L, proof.bytes % 10240L)
            assertEquals("ustar", String(bytes, 257, 5, Charsets.US_ASCII))
            // Independent Python tarfile gate consumes the exact JVM-produced bytes in CI.
            System.getenv("RUNNER_TEMP")?.let { runner ->
                val evidence = java.io.File(runner, "pf307-android-writer").apply { mkdirs() }
                disk.copyTo(java.io.File(evidence, "game.raw"), overwrite = true)
                checksums.copyTo(java.io.File(evidence, "expected.sha256"), overwrite = true)
            }
            assertThrows(Exception::class.java) { GameDisk307.write(root, entries, disk, checksums) {} }
            assertEquals(proof.sha256, sha(disk.readBytes()))
            java.io.File(root, "Game Probe.exe").writeText("MZ altered")
            val badDisk = java.io.File(tmp, "bad.raw")
            assertThrows(Exception::class.java) {
                GameDisk307.write(root, entries, badDisk, java.io.File(tmp, "bad.sha256")) {}
            }
            org.junit.Assert.assertFalse(badDisk.exists())
        } finally { tmp.deleteRecursively() }
    }

    @Test fun guestDiskRejectsInvalidManifestPathsAndSizes() {
        val hash = sha(ByteArray(0))
        for (path in listOf("../game.exe", "/game.exe", "a//b", "a".repeat(101), "NUL.exe")) {
            assertThrows(Exception::class.java) { GameDisk307.diskBytes(listOf(GameDisk307.Entry(path, 0, hash))) }
        }
        val entry = GameDisk307.Entry("Game.exe", 0, hash)
        assertThrows(Exception::class.java) { GameDisk307.diskBytes(listOf(entry, entry.copy(path = "game.EXE"))) }
        assertThrows(Exception::class.java) { GameDisk307.diskBytes(listOf(entry, entry.copy(path = "Game.exe/x"))) }
        assertThrows(Exception::class.java) { GameDisk307.diskBytes(listOf(entry.copy(bytes = 8589934592L))) }
    }
}
