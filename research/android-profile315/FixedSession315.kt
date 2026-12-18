package com.playforge.playforge

import android.app.Activity
import android.app.ActivityManager
import android.os.Build
import android.os.PowerManager
import android.os.SystemClock
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.InputStream
import java.io.OutputStream
import java.security.MessageDigest
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import java.util.zip.GZIPInputStream

/** Fixed synthetic PF315B fixtures only. Never consumes game-library files, URI or user args.
 *  Integration must generate the pins from the successful reviewed PF315B artifact.
 *  This source is not wired into the APK until that independent gate passes.
 */
internal class FixedSession315(
    private val activity: Activity,
    private val source: File,
    private val guestRoot: File,
    private val scratchPin: FixedProfile309.Pin,
    private val session: SessionPins315,
    private val verifyReviewedInputs: () -> Unit,
    private val foreground: () -> Boolean,
    private val start: (ProcessBuilder) -> Process,
    private val release: (Process) -> Unit
) {
    private val cpu = 8
    private val ram = 3072
    private val dataPin = session.data
    companion object {
        private val enginePin = FixedProfile309.Pin(67460024L, "3bbfffa652bdf9ffa40cdcee8f6a4caf59d0c63036aa98cc8242517094b118bc")
        private val sourcePin = FixedProfile309.Pin(1453540373L, "2e080b53d4af88a96215221e9a987735730ae9dbc558cb6df6432252bc36fa85")
        private val rootPin = FixedProfile309.Pin(8589934592L, "467c81100a15d1ecbb103d47f9b2b9e945a76108f9b9a653d160ad039098ab6b")
        private const val MAX_OUTPUT = 1024 * 1024
    }
    private fun resources(min: Long) {
        check(foreground()) { "App is no longer foreground" }
        val manager = checkNotNull(activity.getSystemService(ActivityManager::class.java)) { "Activity manager unavailable" }
        val power = checkNotNull(activity.getSystemService(PowerManager::class.java)) { "Power manager unavailable" }
        val info = ActivityManager.MemoryInfo()
        manager.getMemoryInfo(info)
        check(!info.lowMemory && info.availMem >= min) { "Insufficient host memory: ${info.availMem / 1048576L} MiB" }
        check(Build.VERSION.SDK_INT < 29 || power.currentThermalStatus < PowerManager.THERMAL_STATUS_SEVERE) { "Thermal limit" }
    }
    private fun checkDeadline(deadline: Long, min: Long = 1073741824L) {
        resources(min)
        check(SystemClock.elapsedRealtime() < deadline) { "Fixed transfer timeout" }
    }
    private fun verify(input: InputStream, pin: FixedProfile309.Pin, deadline: Long, out: OutputStream? = null) {
        require(pin.bytes > 0 && pin.sha256.matches(Regex("[0-9a-f]{64}")))
        val digest = MessageDigest.getInstance("SHA-256")
        val buf = ByteArray(1024 * 1024)
        var total = 0L
        while (true) {
            checkDeadline(deadline)
            val count = input.read(buf)
            if (count < 0) break
            check(count > 0 && total + count <= pin.bytes) { "Fixed input size mismatch" }
            digest.update(buf, 0, count)
            out?.write(buf, 0, count)
            total += count
        }
        check(total == pin.bytes && digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) } == pin.sha256) {
            "Fixed input hash mismatch"
        }
    }
    private fun verifyFile(file: File, pin: FixedProfile309.Pin, deadline: Long) {
        check(file.isFile && file.canonicalPath == file.absolutePath && file.length() == pin.bytes) { "Fixed input path or size mismatch" }
        file.inputStream().use { verify(it, pin, deadline) }
    }
    private fun stageAsset(name: String, target: File, pin: FixedProfile309.Pin, deadline: Long) {
        check(target.createNewFile())
        target.outputStream().use { out ->
            activity.assets.open(name).use { input -> verify(input, pin, deadline, out) }
            out.fd.sync()
        }
        verifyFile(target, pin, deadline)
    }
    fun run(): Map<String, Any> {
        var child: Process? = null
        var workspace: File? = null
        var reader: Thread? = null
        val output = ByteArrayOutputStream()
        val failedRead = AtomicBoolean(false)
        val phases = mutableListOf<String>()
        var ok = false
        var reason = ""
        try {
            check(Build.VERSION.SDK_INT >= 34 && Build.SUPPORTED_ABIS.firstOrNull() == "arm64-v8a")
            check((cpu == 4 && ram == 2048 && scratchPin.bytes == 536870912L) ||
                (cpu == 8 && ram == 3072 && scratchPin.bytes == 3221225472L)) { "Unreviewed profile" }
            resources(5368709120L)
            check(activity.cacheDir.usableSpace >= 9663676416L + session.trusted.bytes + dataPin.bytes + scratchPin.bytes + session.compressed.bytes + 33554432L)
            verifyReviewedInputs()
            val deadline = SystemClock.elapsedRealtime() + 900000L
            val engine = File(activity.applicationInfo.nativeLibraryDir, "libplayforge_qemu_data312.so")
            verifyFile(engine, enginePin, deadline)
            verifyFile(source, sourcePin, deadline)
            phases.add("PF309_ANDROID_FIXED_INPUTS_OK")
            val dir = java.nio.file.Files.createTempDirectory(activity.cacheDir.canonicalFile.toPath(), "pf309-fixed-").toFile()
            workspace = dir
            val boot = File(dir, "boot.cpio.gz")
            val data = File(dir, "game.raw")
            val prefix = "diagnostic/fixed315/"
            val trusted = File(dir, "trusted.bin")
            val sums = File(dir, "expected.sha256")
            val reference = File(dir, "reference.bin")
            val compressed = File(dir, "game.raw.gz")
            stageAsset(prefix + "trusted.bin", trusted, session.trusted, deadline)
            stageAsset(prefix + session.label + "/expected.sha256", sums, session.sums, deadline)
            stageAsset(prefix + session.label + "/config.bin", reference, session.config, deadline)
            stageAsset(prefix + session.label + "/game.bin", compressed, session.compressed, deadline)
            check(dataPin.bytes > (64L shl 20) && dataPin.bytes <= (2560L shl 20))
            check(data.createNewFile())
            data.outputStream().use { out ->
                GZIPInputStream(compressed.inputStream().buffered(), 1024 * 1024).use { verify(it, dataPin, deadline, out) }
                out.fd.sync()
            }
            verifyFile(data, dataPin, deadline)
            val generated = ByteArrayOutputStream()
            SessionConfig313.write(generated, session.entry, dataPin.bytes, dataPin.sha256, sums.readText(Charsets.UTF_8))
            val actual = generated.toByteArray()
            val decoded = GZIPInputStream(actual.inputStream()).use { it.readBytes() }
            val expectedConfig = GZIPInputStream(reference.inputStream()).use { it.readBytes() }
            check(decoded.contentEquals(expectedConfig)) { "Generated session differs from reviewed config" }
            check(boot.createNewFile())
            boot.outputStream().use { out ->
                trusted.inputStream().use { verify(it, session.trusted, deadline, out) }
                out.write(actual)
                out.fd.sync()
            }
            val bootPin = FixedProfile309.Pin(boot.length(), boot.inputStream().use {
                MessageDigest.getInstance("SHA-256").digest(it.readBytes()).joinToString("") { b -> "%02x".format(b.toInt() and 255) }
            })
            verifyFile(boot, bootPin, deadline)
            phases.add("PF315_ANDROID_JAVA_SESSION_CONFIG_OK " + session.label)
            val scratch = File(dir, "scratch.raw")
            check(scratch.createNewFile())
            java.io.RandomAccessFile(scratch, "rw").use { it.setLength(scratchPin.bytes); it.fd.sync() }
            verifyFile(scratch, scratchPin, deadline)
            phases.add("PF309_ANDROID_BLANK_SCRATCH_OK")
            val disk = File(dir, "wine-root.ext4")
            check(disk.createNewFile())
            disk.outputStream().use { out ->
                GZIPInputStream(source.inputStream().buffered(), 1024 * 1024).use { input ->
                    verify(input, rootPin, deadline, out)
                }
                out.fd.sync()
            }
            verifyFile(disk, rootPin, deadline)
            phases.add("PF309_ANDROID_DISPOSABLE_ROOT_OK")
            phases.add("PF315_ANDROID_DIRECT_DATA_SELECTED")
            val builder = ProcessBuilder(engine.absolutePath,
                "-no-user-config", "-L", File(guestRoot, "firmware").absolutePath,
                "-bios", File(guestRoot, "firmware/bios-256k.bin").absolutePath,
                "-machine", "pc", "-accel", "tcg,thread=single", "-cpu", "max", "-smp", cpu.toString(), "-m", ram.toString(),
                "-nodefaults", "-display", "none", "-monitor", "none", "-serial", "stdio", "-nic", "none",
                "-no-reboot", "-global", "apic.vapic=off", "-kernel", File(guestRoot, "guest/bzImage").absolutePath,
                "-initrd", boot.absolutePath, "-append", "console=ttyS0 rdinit=/init panic=1",
                "-drive", "file=" + disk.absolutePath + ",format=raw,if=ide,index=0",
                "-drive", "file=" + data.absolutePath + ",format=raw,if=ide,index=1,discard=ignore,detect-zeroes=off",
                "-drive", "file=" + scratch.absolutePath + ",format=raw,if=ide,index=2,discard=ignore,detect-zeroes=off")
                .directory(dir).redirectErrorStream(true)
            val env = builder.environment()
            env.clear()
            env["PATH"] = "/system/bin"
            env["HOME"] = dir.absolutePath
            env["TMPDIR"] = dir.absolutePath
            env["PLAYFORGE_FIXED_SYNC_IO"] = "1"
            env["PLAYFORGE_LARGE_DISK_PATH"] = disk.absolutePath
            env["PLAYFORGE_SCRATCH_DISK_PATH"] = scratch.absolutePath
            env["PLAYFORGE_DATA_DISK_PATH"] = data.absolutePath
            env["PLAYFORGE_DATA_DISK_BYTES"] = dataPin.bytes.toString()
            checkDeadline(deadline, 5368709120L)
            val process = start(builder)
            child = process
            process.outputStream.close()
            reader = Thread {
                try {
                    process.inputStream.use { input ->
                        val buf = ByteArray(8192)
                        while (true) {
                            val n = input.read(buf)
                            if (n < 0) break
                            check(n > 0 && output.size() + n <= MAX_OUTPUT) { "Guest output budget exceeded" }
                            output.write(buf, 0, n)
                        }
                    }
                } catch (_: Exception) {
                    failedRead.set(true)
                    process.destroyForcibly()
                }
            }.apply { isDaemon = true; start() }
            val bootDeadline = SystemClock.elapsedRealtime() + 1800000L
            while (!process.waitFor(200, TimeUnit.MILLISECONDS)) {
                checkDeadline(bootDeadline)
                check(!failedRead.get())
            }
            reader.join(5000)
            check(!reader.isAlive && !failedRead.get()) { "Guest output incomplete" }
            check(process.exitValue() == 0) { "QEMU exit: ${process.exitValue()}" }
            FixedSessionEvidence315.requireSuccess(output.toString("UTF-8"), session.expectedExit, dataPin.bytes)
            phases.add("PF315_ANDROID_DATA_SYNC_IO_PROVEN")
            phases.add("PF311_ANDROID_SCRATCH_SYNC_IO_PROVEN")
            val finalDeadline = SystemClock.elapsedRealtime() + 360000L
            checkDeadline(finalDeadline)
            check(scratch.isFile && scratch.canonicalPath == scratch.absolutePath)
            java.io.RandomAccessFile(scratch, "r").use { FixedSessionEvidence315.requireFormattedScratch(it, scratchPin.bytes) }
            phases.add("PF311_ANDROID_DIRECT_SCRATCH_EXT4_OK")
            verifyFile(data, dataPin, finalDeadline)
            verifyFile(boot, bootPin, finalDeadline)
            verifyFile(source, sourcePin, finalDeadline)
            verifyReviewedInputs()
            phases.add("PF315_ANDROID_GENERIC_PROCESS_OK " + session.label + " exit=" + session.expectedExit)
            ok = true
        } catch (e: Exception) {
            reason = e.message ?: e.javaClass.simpleName
        } finally {
            child?.let { process ->
                if (process.isAlive) runCatching { process.destroyForcibly(); process.waitFor(5, TimeUnit.SECONDS) }
                if (!process.isAlive) release(process)
            }
            reader?.join(1000)
            if (child?.isAlive != true) workspace?.deleteRecursively()
        }
        val log = if (reader?.isAlive == true) "" else output.toString("UTF-8").takeLast(12000)
        return mapOf("status" to if (ok) "fixed_profile_ok" else "fixed_profile_failed",
            "phases" to phases.joinToString("\n"), "reason" to reason, "log" to log,
            "cpu" to cpu, "ram" to ram, "userGameExecuted" to false, "controlsVerified" to false)
    }
}
internal object FixedSessionEvidence315 {
    // Host-side evidence that the disposable raw file was actually formatted in the guest.
    fun requireFormattedScratch(file: java.io.RandomAccessFile, expectedBytes: Long) {
        check(file.length() == expectedBytes && expectedBytes >= 2048L) { "Scratch size mismatch" }
        file.seek(1080)
        check(file.readUnsignedByte() == 0x53 && file.readUnsignedByte() == 0xef) { "Scratch ext4 signature missing" }
    }
    private val expected = listOf(
        "PF309_DATA_DISK_READ_ONLY_OK", "PF309_RAW_DISK_HASH_OK",
        "PF309B_SCRATCH_FORMATTED_IN_GUEST", "PF309_DISPOSABLE_GAME_STORAGE_OK", "PF309_GAME_FILES_VERIFIED",
        "PLAYFORGE_VM_ROOT_DISK_MOUNT_OK", "PLAYFORGE_VM_WINE_VERSION_OK",
        "PLAYFORGE_VM_WINE_PREFIX_OK", "PLAYFORGE_VM_WINDOWS_CMD_OK",
        "PLAYFORGE_VM_PE64_ARITHMETIC_OK", "PLAYFORGE_VM_PE32_ARITHMETIC_OK",
        "PF309_GUEST_PROFILE_OK", "PF315_GUEST_EXEC_BEGIN", "PF315_GUEST_WINESERVER_DRAINED",
        "PF315_GUEST_SESSION_COMPLETE"
    )
    fun requireSuccess(raw: String, expectedExit: Int, dataBytes: Long? = null) {
        val log = raw.replace("\r", "").replace(Regex("\\u001b\\[\\?25[lh]"), "")
        val lines = log.lines()
        check(!Regex("Kernel panic|Oops:|BUG: unable to handle page fault|PLAYFORGE_VM_WINE_FAILED|PF309_TAMPER_REJECTED_BEFORE_EXTRACT", RegexOption.IGNORE_CASE).containsMatchIn(log))
        check("reboot: Power down" in log && "wine-11.0" in lines)
        check(lines.count { it == "PLAYFORGE_311_SCRATCH_SYNC_IO_ACTIVE" } == 1) { "Scratch synchronous path not proven" }
        check(lines.count { it == "PLAYFORGE_184_FIXED_MAX_TRANSFER bytes=1048576" } >= 2) { "Root and scratch transfer bounds not proven" }
        check(!Regex("PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED|PLAYFORGE_183_RAW_REQUEST[^\\n]*file_bytes=(536870912|3221225472)( |$)").containsMatchIn(log)) { "Scratch fallback or ownership rejection" }
        if (dataBytes != null) {
            check(dataBytes > (64L shl 20) && dataBytes <= (2560L shl 20) && dataBytes % 512L == 0L)
            check(lines.count { it == "PLAYFORGE_312_DATA_SYNC_IO_ACTIVE" } == 1) { "Data synchronous path not proven" }
            check(lines.count { it == "PLAYFORGE_184_FIXED_MAX_TRANSFER bytes=1048576" } >= 3) { "Data transfer bounds not proven" }
            check(!Regex("PLAYFORGE_183_RAW_REQUEST[^\\n]*file_bytes=$dataBytes( |$)").containsMatchIn(log)) { "Data fallback detected" }
        }
        check(expected.all { marker -> lines.count { it == marker } == 1 })
        val indexes = expected.map(lines::indexOf)
        check(indexes == indexes.sorted())
        require(expectedExit == 0 || expectedExit == 23)
        val status = "PF315_GUEST_PROCESS_EXIT=$expectedExit"
        check(lines.filter { it.startsWith("PF315_GUEST_PROCESS_EXIT=") } == listOf(status)) { "Unexpected Windows process exit" }
        check(lines.indexOf("PF315_GUEST_EXEC_BEGIN") < lines.indexOf(status) && lines.indexOf(status) < lines.indexOf("PF315_GUEST_WINESERVER_DRAINED"))
    }
}
