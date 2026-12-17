package com.playforge.playforge

import java.io.File
import java.io.FileOutputStream
import java.nio.ByteBuffer
import java.security.MessageDigest

/** Creates only non-executable session configuration, never starts Wine or QEMU. */
internal object SessionPreparation314 {
    private const val MIN = 64L shl 20
    private const val MAX = 2560L shl 20
    private const val MAX_SUMS = 16L shl 20
    fun eligibility(size: Long, cpu: Int, ram: Int, resolution: String): String =
        when {
            size <= MIN || size > MAX || size % 512L != 0L -> "unsupported_size"
            cpu != 8 || ram != 3072 || resolution != "1280x720" -> "unsupported_profile"
            else -> "eligible"
        }
    private fun hash(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buffer = ByteArray(1024 * 1024)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                check(count > 0)
                digest.update(buffer, 0, count)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
    }
    fun write(dir: File, entry: String, proof: GameDisk307.Proof, cpu: Int, ram: Int, resolution: String): String {
        check(eligibility(proof.bytes, cpu, ram, resolution) == "eligible") { "Unreviewed session profile or disk size" }
        check(dir.isDirectory && dir.canonicalFile == dir.absoluteFile)
        val disk = File(dir, "game.raw")
        val sums = File(dir, "expected.sha256")
        val config = File(dir, "session314.bin")
        check(disk.isFile && disk.canonicalFile == disk.absoluteFile && disk.length() == proof.bytes)
        check(sums.isFile && sums.canonicalFile == sums.absoluteFile && sums.length() in 1L..MAX_SUMS)
        check(hash(disk) == proof.sha256) { "Guest data disk hash changed" }
        check(hash(sums) == proof.checksumsSha256) { "Guest checksums hash changed" }
        val text = Charsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(sums.readBytes())).toString()
        check(config.createNewFile()) { "Session configuration already exists" }
        try {
            val bytes = java.io.ByteArrayOutputStream()
            SessionConfig313.write(bytes, entry, proof.bytes, proof.sha256, text)
            FileOutputStream(config).use { out -> bytes.writeTo(out); out.fd.sync() }
            check(config.length() > 0)
            return hash(config)
        } catch (e: Exception) {
            config.delete()
            throw e
        }
    }
}
