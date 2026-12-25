package com.playforge.playforge

import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.io.RandomAccessFile
import java.security.MessageDigest

/**
 * Bounded local PFDELTA1 copy/insert decoder, derived from the verified Delta393 format.
 * Header sizes and hashes are untrusted integrity expectations, NOT update authorization.
 * Only the Android update center may authorize a reconstructed APK after verifying
 * its package, strictly increasing version, original single signer and written SHA.
 * No Android APIs or network access here; suitable for independent JVM tests.
 */
internal object DeltaPfd394 {
    const val MAX_PATCH_BYTES = 100_000_000L
    const val MAX_APK_BYTES = 2_147_483_647L
    const val MAX_RECORDS = 8192
    private const val HEADER_BYTES = 92L
    private const val CHUNK = 1024 * 1024
    private const val REPORT = 32L * 1024 * 1024
    private val magic = byteArrayOf(80, 70, 68, 69, 76, 84, 65, 49) // PFDELTA1
    private const val HEX = "0123456789abcdef"

    data class Header(val sourceBytes: Long, val targetBytes: Long,
                      val sourceSha: String, val targetSha: String, val records: Int)

    private fun requireOk(value: Boolean, reason: String) {
        if (!value) throw IOException(reason)
    }

    private fun hex(bytes: ByteArray): String = buildString(bytes.size * 2) {
        for (b in bytes) {
            val u = b.toInt() and 255
            append(HEX[u ushr 4])
            append(HEX[u and 15])
        }
    }

    private fun readHeader(patch: RandomAccessFile): Header {
        val length = patch.length()
        requireOk(length in (HEADER_BYTES + 10)..MAX_PATCH_BYTES, "Delta file size limit")
        patch.seek(0)
        val m = ByteArray(8)
        val a = ByteArray(32)
        val b = ByteArray(32)
        patch.readFully(m)
        requireOk(m.contentEquals(magic), "Delta magic")
        val oldSize = patch.readLong()
        val newSize = patch.readLong()
        requireOk(oldSize in 1..MAX_APK_BYTES && newSize in 1..MAX_APK_BYTES, "APK size limit")
        patch.readFully(a)
        patch.readFully(b)
        val count = patch.readInt()
        // Every record consumes at least a type, length, and one byte of payload
        // or an eight-byte copy offset. Check count before any reconstruction.
        requireOk(count in 1..MAX_RECORDS && count.toLong() <= newSize &&
            count.toLong() <= (length - HEADER_BYTES) / 10, "Delta record count limit")
        return Header(oldSize, newSize, hex(a), hex(b), count)
    }

    fun inspect(patch: File): Header {
        requireOk(patch.isFile, "Delta file unavailable")
        return RandomAccessFile(patch, "r").use(::readHeader)
    }

    private fun hashSource(source: RandomAccessFile, expected: Long, guard: () -> Unit,
                           progress: (String, Long, Long) -> Unit): String {
        requireOk(source.length() == expected, "Installed APK size mismatch")
        val md = MessageDigest.getInstance("SHA-256")
        val buf = ByteArray(CHUNK)
        source.seek(0)
        var done = 0L
        var last = -REPORT
        while (done < expected) {
            guard()
            val n = minOf(buf.size.toLong(), expected - done).toInt()
            source.readFully(buf, 0, n)
            md.update(buf, 0, n)
            done += n
            if (done - last >= REPORT || done == expected) {
                progress("source", done, expected)
                last = done
            }
        }
        requireOk(source.read() == -1 && source.length() == expected, "Installed APK size changed")
        return hex(md.digest())
    }

    fun apply(sourceFile: File, patchFile: File, output: File, expected: Header,
              guard: () -> Unit = {}, progress: (String, Long, Long) -> Unit = { _, _, _ -> }): Header {
        guard()
        requireOk(sourceFile.isFile && patchFile.isFile, "Input file unavailable")
        requireOk(sourceFile.canonicalFile != patchFile.canonicalFile &&
            sourceFile.canonicalFile != output.canonicalFile &&
            patchFile.canonicalFile != output.canonicalFile, "Input and output overlap")
        var created = false
        var success = false
        try {
            RandomAccessFile(sourceFile, "r").use { source ->
                RandomAccessFile(patchFile, "r").use { patch ->
                    val patchBytes = patch.length()
                    val h = readHeader(patch)
                    requireOk(h == expected, "Delta header changed")
                    requireOk(hashSource(source, h.sourceBytes, guard, progress) == h.sourceSha,
                        "Installed APK SHA256 mismatch")
                    guard()
                    requireOk(output.createNewFile(), "Destination already exists")
                    created = true
                    val md = MessageDigest.getInstance("SHA-256")
                    val buf = ByteArray(CHUNK)
                    var done = 0L
                    var last = -REPORT
                    FileOutputStream(output).use { out ->
                        repeat(h.records) {
                            guard()
                            val type = patch.readUnsignedByte()
                            val length = patch.readLong()
                            requireOk((type == 67 || type == 73) && length > 0 &&
                                length <= h.targetBytes - done, "Delta record bounds")
                            if (type == 67) { // copy
                                val offset = patch.readLong()
                                requireOk(length <= h.sourceBytes && offset >= 0 &&
                                    offset <= h.sourceBytes - length, "Delta copy bounds")
                                source.seek(offset)
                            } else { // insert, bounded by remaining patch bytes
                                requireOk(length <= patchBytes - patch.filePointer, "Delta insert bounds")
                            }
                            var left = length
                            while (left > 0) {
                                guard()
                                val n = minOf(buf.size.toLong(), left).toInt()
                                if (type == 67) source.readFully(buf, 0, n)
                                else patch.readFully(buf, 0, n)
                                out.write(buf, 0, n)
                                md.update(buf, 0, n)
                                left -= n
                                done += n
                                if (done - last >= REPORT || done == h.targetBytes) {
                                    progress("output", done, h.targetBytes)
                                    last = done
                                }
                            }
                        }
                        requireOk(done == h.targetBytes && patch.filePointer == patchBytes &&
                            patch.read() == -1 && patch.length() == patchBytes &&
                            source.length() == h.sourceBytes, "Delta total, trailing data, or changed size")
                        guard()
                        out.fd.sync()
                    }
                    requireOk(output.length() == h.targetBytes && hex(md.digest()) == h.targetSha,
                        "Reconstructed APK SHA256 mismatch")
                    guard()
                    success = true
                    return h
                }
            }
        } finally {
            // Never delete a pre-existing destination; only our own incomplete output.
            if (created && !success && output.exists()) output.delete()
        }
    }
}
