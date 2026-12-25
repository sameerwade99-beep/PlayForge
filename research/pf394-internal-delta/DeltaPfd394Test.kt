package com.playforge.playforge

import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.DataOutputStream
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.security.MessageDigest

class DeltaPfd394Test {
    @get:Rule val folder = TemporaryFolder()
    private val sourceBytes = "abcdefgh".toByteArray()
    private val targetBytes = "abcXYZfgh".toByteArray()

    private fun digest(data: ByteArray) = MessageDigest.getInstance("SHA-256").digest(data)
    private fun hex(data: ByteArray) = data.joinToString("") { "%02x".format(it.toInt() and 255) }
    private fun source() = folder.newFile().apply { writeBytes(sourceBytes) }
    private fun out(name: String = "out.apk") = File(folder.root, name)
    private fun patch(
        oldSize: Long = sourceBytes.size.toLong(), newSize: Long = targetBytes.size.toLong(),
        oldSha: ByteArray = digest(sourceBytes), newSha: ByteArray = digest(targetBytes),
        count: Int = 3, magic: String = "PFDELTA1", records: DataOutputStream.() -> Unit = {
            copyRecord(0, 3)
            insertRecord("XYZ".toByteArray())
            copyRecord(5, 3)
        }
    ): File = folder.newFile().apply {
        DataOutputStream(FileOutputStream(this)).use { d ->
            d.write(magic.toByteArray(Charsets.US_ASCII))
            d.writeLong(oldSize); d.writeLong(newSize)
            d.write(oldSha); d.write(newSha); d.writeInt(count)
            d.records()
        }
    }

    private fun DataOutputStream.copyRecord(offset: Long, length: Long) {
        writeByte('C'.code); writeLong(length); writeLong(offset)
    }

    private fun DataOutputStream.insertRecord(bytes: ByteArray) {
        writeByte('I'.code); writeLong(bytes.size.toLong()); write(bytes)
    }

    private fun rejects(block: () -> Unit) {
        try {
            block()
        } catch (_: IOException) {
            return
        }
        fail("Malformed or cancelled input was accepted")
    }

    @Test fun exactMixedCopyAndInsert() {
        val source = source()
        val patch = patch()
        val result = out()
        val header = DeltaPfd394.inspect(patch)
        assertEquals(sourceBytes.size.toLong(), header.sourceBytes)
        assertEquals(targetBytes.size.toLong(), header.targetBytes)
        assertEquals(hex(digest(targetBytes)), header.targetSha)
        assertEquals(header, DeltaPfd394.apply(source, patch, result, header))
        assertArrayEquals(targetBytes, result.readBytes())
        assertArrayEquals(sourceBytes, source.readBytes())
    }

    @Test fun wrongMagicShortHeaderAndBounds() {
        rejects { DeltaPfd394.inspect(patch(magic = "BADDELTA")) }
        rejects { DeltaPfd394.inspect(folder.newFile().apply { writeBytes(byteArrayOf(1,2,3)) }) }
        rejects { DeltaPfd394.inspect(patch(oldSize = 0)) }
        rejects { DeltaPfd394.inspect(patch(newSize = DeltaPfd394.MAX_APK_BYTES + 1)) }
        rejects { DeltaPfd394.inspect(patch(newSize = Long.MAX_VALUE)) }
        rejects { DeltaPfd394.inspect(patch(oldSize = -1)) }
    }

    @Test fun excessivePatchAndRecordLimits() {
        val huge = folder.newFile()
        java.io.RandomAccessFile(huge, "rw").use { it.setLength(DeltaPfd394.MAX_PATCH_BYTES + 1) }
        rejects { DeltaPfd394.inspect(huge) }
        rejects { DeltaPfd394.inspect(patch(count = 0)) }
        rejects { DeltaPfd394.inspect(patch(count = DeltaPfd394.MAX_RECORDS + 1)) }
        rejects { DeltaPfd394.inspect(patch(count = 9)) } // impossible for file length
    }

    @Test fun sourceMismatchRejectedBeforeOutput() {
        val patch = patch()
        val header = DeltaPfd394.inspect(patch)
        val wrongSameSize = folder.newFile().apply { writeBytes("12345678".toByteArray()) }
        val wrongSize = folder.newFile().apply { writeText("short") }
        rejects { DeltaPfd394.apply(wrongSameSize, patch, out(), header) }
        rejects { DeltaPfd394.apply(wrongSize, patch, out(), header) }
        assertFalse(out().exists())
    }

    @Test fun negativeAndOverflowCopyOffsetRejected() {
        val source = source()
        val malformed = listOf(-1L, Long.MAX_VALUE, 7L)
        for ((i, offset) in malformed.withIndex()) {
            val p = patch(count = 1) { copyRecord(offset, 3) }
            val o = out("badcopy$i.apk")
            rejects { DeltaPfd394.apply(source, p, o, DeltaPfd394.inspect(p)) }
            assertFalse(o.exists())
        }
    }

    @Test fun invalidTypeAndLengthRejected() {
        val source = source()
        val cases = listOf(
            patch(count = 1) { writeByte(90); writeLong(1); writeByte(1) },
            patch(count = 1) { writeByte(73); writeLong(0); writeByte(1) },
            patch(count = 1) { writeByte(73); writeLong(-1); writeByte(1) },
            patch(count = 1) { writeByte(73); writeLong(Long.MAX_VALUE); writeByte(1) },
            patch(count = 1) { writeByte(73); writeLong(10); writeByte(1) }
        )
        for ((i, p) in cases.withIndex()) {
            val o = out("badtype$i.apk")
            rejects { DeltaPfd394.apply(source, p, o, DeltaPfd394.inspect(p)) }
            assertFalse(o.exists())
        }
    }

    @Test fun truncatedInsertAndTruncatedCopyRejected() {
        val source = source()
        val insert = patch(count = 1) { writeByte(73); writeLong(5); writeByte(42) }
        val copy = patch(count = 1) { writeByte(67); writeLong(2); writeByte(0) }
        for ((i, p) in listOf(insert, copy).withIndex()) {
            val o = out("short$i.apk")
            rejects { DeltaPfd394.apply(source, p, o, DeltaPfd394.inspect(p)) }
            assertFalse(o.exists())
        }
    }

    @Test fun trailingAndWrongTargetHashRejected() {
        val source = source()
        val trailing = patch().apply { appendBytes(byteArrayOf(0)) }
        val wrongHash = patch(newSha = digest("not target".toByteArray()))
        for ((i, p) in listOf(trailing, wrongHash).withIndex()) {
            val o = out("badtarget$i.apk")
            rejects { DeltaPfd394.apply(source, p, o, DeltaPfd394.inspect(p)) }
            assertFalse(o.exists())
        }
    }

    @Test fun outputTotalAndChangedHeaderRejected() {
        val source = source()
        val short = patch(count = 1) { copyRecord(0, 2) }
        rejects { DeltaPfd394.apply(source, short, out(), DeltaPfd394.inspect(short)) }
        assertFalse(out().exists())
        val valid = patch()
        val h = DeltaPfd394.inspect(valid)
        rejects { DeltaPfd394.apply(source, valid, out(), h.copy(targetBytes = 1)) }
        assertFalse(out().exists())
    }

    @Test fun cancelAfterWritingAndExistingDestinationNotDeleted() {
        val source = source()
        val patch = patch()
        val result = out()
        val h = DeltaPfd394.inspect(patch)
        var cancelled = false
        rejects {
            DeltaPfd394.apply(source, patch, result, h, {
                if (cancelled) throw IOException("cancelled")
            }) { stage, _, _ -> if (stage == "output") cancelled = true }
        }
        assertFalse(result.exists())
        result.writeText("do not modify")
        rejects { DeltaPfd394.apply(source, patch, result, h) }
        assertEquals("do not modify", result.readText())
        // Input and output alias must not overwrite or delete the APK source.
        rejects { DeltaPfd394.apply(source, patch, source, h) }
        assertArrayEquals(sourceBytes, source.readBytes())
    }

    @Test fun realSignedDeltaWhenFixturesProvided() {
        val apkPath = System.getenv("PF394_DELTA_SOURCE")
        val patchPath = System.getenv("PF394_DELTA_PATCH")
        org.junit.Assume.assumeTrue(!apkPath.isNullOrBlank() && !patchPath.isNullOrBlank())
        val apk = File(checkNotNull(apkPath))
        val delta = File(checkNotNull(patchPath))
        val h = DeltaPfd394.inspect(delta)
        // Genuine PF390->PF393 exact signed reconstruction, not a synthetic hash.
        assertEquals(1_342_011_287L, h.sourceBytes)
        assertEquals("59da0783d96dc729e6f98555d6868b026ad5b203ba7a7f9869dc72ec9fa03038", h.sourceSha)
        assertEquals(1_342_023_575L, h.targetBytes)
        assertEquals("a502a5a2851d43cd60ce0683b1647c34735fe17010477b37211c0ad0024b7a99", h.targetSha)
        // CI may retain exactly one reconstructed APK for independent apksigner verification.
        // Production code is not involved in this test-only output path.
        val retained = System.getenv("PF394_DELTA_OUTPUT")
        val result = if (retained.isNullOrBlank()) out("real-verified.apk") else File(retained)
        DeltaPfd394.apply(apk, delta, result, h)
        val md = MessageDigest.getInstance("SHA-256")
        result.inputStream().use { i ->
            val buffer = ByteArray(1024 * 1024)
            while (true) {
                val n = i.read(buffer)
                if (n < 0) break
                md.update(buffer, 0, n)
            }
        }
        assertEquals(h.targetSha, hex(md.digest()))
        assertEquals(h.targetBytes, result.length())
        if (retained.isNullOrBlank()) assertTrue(result.delete())
    }
}
