package com.playforge.playforge

import java.io.ByteArrayOutputStream
import java.io.File
import java.nio.ByteBuffer
import java.security.MessageDigest

/** Data-only launch staging. Never runs programs or exposes original source files to QEMU. */
internal object PreparedSession316 {
    data class Meta(val entry: String, val diskBytes: Long, val diskSha256: String,
        val sumsSha256: String, val configSha256: String, val cpu: Int, val ram: Int, val resolution: String)
    data class Staged(val disk: File, val config: File, val bytes: Long, val sha256: String)
    private const val SUM_LIMIT = 16L shl 20
    private const val CONFIG_LIMIT = 17L shl 20
    private fun hex(bytes: ByteArray) = bytes.joinToString("") { "%02x".format(it.toInt() and 255) }
    private fun digest(bytes: ByteArray) = hex(MessageDigest.getInstance("SHA-256").digest(bytes))
    private fun safe(dir: File, name: String, max: Long): File {
        val f=File(dir,name)
        check(f.isFile && f.canonicalFile == f.absoluteFile && f.length() in 1L..max) { "Invalid prepared file: $name" }
        return f
    }
    private fun readBounded(file: File, max: Long): ByteArray {
        val expected=file.length()
        check(expected in 1L..max)
        val result=ByteArray(expected.toInt())
        file.inputStream().use {
            java.io.DataInputStream(it).readFully(result)
            check(it.read() == -1) { "Prepared file changed size" }
        }
        return result
    }
    fun stage(source: File, dest: File, meta: Meta, guard: () -> Unit): Staged {
        check(source.isDirectory && source.canonicalFile == source.absoluteFile) { "Invalid prepared directory" }
        check(SessionPreparation314.eligibility(meta.diskBytes,meta.cpu,meta.ram,meta.resolution) == "eligible")
        require(listOf(meta.diskSha256,meta.sumsSha256,meta.configSha256).all { it.matches(Regex("[0-9a-f]{64}")) })
        val disk=safe(source,"game.raw",meta.diskBytes)
        check(disk.length()==meta.diskBytes)
        val sums=readBounded(safe(source,"expected.sha256",SUM_LIMIT),SUM_LIMIT)
        check(digest(sums)==meta.sumsSha256) { "Prepared checksums changed" }
        val stored=readBounded(safe(source,"session314.bin",CONFIG_LIMIT),CONFIG_LIMIT)
        check(digest(stored)==meta.configSha256) { "Prepared config changed" }
        val text=Charsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(sums)).toString()
        val generated=ByteArrayOutputStream()
        SessionConfig313.write(generated,meta.entry,meta.diskBytes,meta.diskSha256,text)
        check(stored.contentEquals(generated.toByteArray())) { "Prepared config does not match selected entry and disk" }
        guard()
        check(dest.absoluteFile == dest.canonicalFile && !dest.exists() && dest.parentFile?.isDirectory==true)
        check(dest.mkdir()) { "Cannot create private launch directory" }
        try {
            val copy=File(dest,"game.raw")
            check(copy.createNewFile())
            val copied=disk.inputStream().use { input ->
                copy.outputStream().use { out ->
                    val proof=GameStage306.copy(input,out,meta.diskBytes,guard)
                    out.fd.sync()
                    proof
                }
            }
            check(copied.first==meta.diskBytes && copied.second==meta.diskSha256) { "Prepared disk changed" }
            val config=File(dest,"session316.bin")
            check(config.createNewFile())
            config.outputStream().use { out -> out.write(stored); out.fd.sync() }
            guard()
            return Staged(copy,config,meta.diskBytes,meta.diskSha256)
        } catch (e: Exception) {
            dest.deleteRecursively()
            throw e
        }
    }
}
