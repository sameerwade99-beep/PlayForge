package com.playforge.playforge

import org.junit.Assert.*
import org.junit.Test
import java.io.File
import java.io.RandomAccessFile
import java.security.MessageDigest
import java.util.zip.GZIPInputStream

class SessionPreparation314Test {
    private fun hash(f: File): String {
        val d = MessageDigest.getInstance("SHA-256")
        f.inputStream().use { input ->
            val b = ByteArray(1024 * 1024)
            while (true) { val n=input.read(b); if(n<0) break; d.update(b,0,n) }
        }
        return d.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
    }
    @Test fun boundariesAndProfile() {
        val min=64L shl 20
        val max=2560L shl 20
        assertEquals("unsupported_size",SessionPreparation314.eligibility(min,8,3072,"1280x720"))
        assertEquals("eligible",SessionPreparation314.eligibility(min+512,8,3072,"1280x720"))
        assertEquals("eligible",SessionPreparation314.eligibility(max,8,3072,"1280x720"))
        assertEquals("unsupported_size",SessionPreparation314.eligibility(max+512,8,3072,"1280x720"))
        assertEquals("unsupported_profile",SessionPreparation314.eligibility(min+512,4,3072,"1280x720"))
    }
    @Test fun productionWriterConfigAndTamperRejection() {
        val dir=java.nio.file.Files.createTempDirectory("pf314-").toFile()
        try {
            val root=File(dir,"files").apply { check(mkdir()) }
            val nested=File(root,"Nested Data").apply { check(mkdir()) }
            val exe=File(nested,"Probe.exe").apply { writeText("inert synthetic file") }
            val data=File(nested,"data.bin")
            RandomAccessFile(data,"rw").use { it.setLength(64L shl 20) }
            val files=listOf(exe,data).map { GameDisk307.Entry(it.relativeTo(root).invariantSeparatorsPath,it.length(),hash(it)) }
            val disk=File(dir,"game.raw")
            val sums=File(dir,"expected.sha256")
            val proof=GameDisk307.write(root,files,disk,sums) {}
            val entry="Nested Data/Probe.exe"
            val config=File(dir,"session314.bin")
            val digest=SessionPreparation314.write(dir,entry,proof,8,3072,"1280x720")
            assertEquals(hash(config),digest)
            val decoded=GZIPInputStream(config.inputStream()).use { String(it.readBytes(),Charsets.UTF_8) }
            assertTrue(decoded.contains(entry))
            assertTrue(decoded.contains(proof.sha256))
            assertTrue(decoded.contains("TRAILER!!!"))
            assertTrue(config.delete())
            RandomAccessFile(disk,"rw").use { it.writeByte(0) }
            assertThrows(IllegalStateException::class.java) { SessionPreparation314.write(dir,entry,proof,8,3072,"1280x720") }
            assertFalse(config.exists())
            assertTrue(exe.exists())
            assertEquals(files[0].sha256,hash(exe))
        } finally { dir.deleteRecursively() }
    }
}
