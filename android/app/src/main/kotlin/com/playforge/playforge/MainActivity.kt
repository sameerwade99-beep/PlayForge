package com.playforge.playforge

import android.os.Build
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.io.File
import java.io.FileOutputStream
import java.net.HttpURLConnection
import java.net.URL
import java.security.MessageDigest
import java.util.zip.ZipInputStream
import java.util.concurrent.TimeUnit

class MainActivity : FlutterActivity() {
    private val gameLibrary301 by lazy { GameLibrary301(this) }
    // Fixed, separately confirmed Linux disk diagnostic; no external images or arbitrary commands.
    private fun testFixedLinuxDiskBoot(): String {
        var process: Process? = null
        var workspace: File? = null
        val started = android.os.SystemClock.elapsedRealtime()
        return try {
            val ready = auditLinuxGuestReadiness()
            check(ready.lines().contains("PLAYFORGE_ANDROID_LINUX_GUEST_INPUTS_OK") &&
                ready.lines().contains("PLAYFORGE_ANDROID_LINUX_GUEST_RESOURCES_OK"))
            val power = getSystemService(android.os.PowerManager::class.java)
            fun temperatureOkay(): Boolean = Build.VERSION.SDK_INT < 29 ||
                power.currentThermalStatus < android.os.PowerManager.THERMAL_STATUS_SEVERE
            check(temperatureOkay()) { "Thermal status too high" }
            val root = File(filesDir.canonicalFile, "linux-guest-review/verified-inert-linux-v1")
            val engine = File(applicationInfo.nativeLibraryDir, "libplayforge_qemu_tci.so")
            val dir = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "qemu-linux-disk-fixed-").toFile()
            workspace = dir
            val disk = File(dir, "fixture.raw")
            val ramdisk = File(dir, "probe.cpio.gz")
            fun stageFixed(asset: String, hashAsset: String, dest: File, expectedBytes: Long): String {
                val pin = assets.open("diagnostic/" + hashAsset).bufferedReader().use { it.readText().trim() }
                check(pin.matches(Regex("[0-9a-f]{64}")) && dest.createNewFile())
                dest.outputStream().use { out ->
                    check(assets.open("diagnostic/" + asset).use { candidateComponentHash(it, expectedBytes, out) } == pin)
                    out.fd.sync()
                }
                check(dest.length() == expectedBytes)
                check(dest.inputStream().use { candidateComponentHash(it, expectedBytes) } == pin)
                return pin
            }
            val diskPin = stageFixed("qemu-disk.raw", "qemu-disk.sha256", disk, 1048576L)
            check(disk.length() == 1048576L)
            val ramBytes = assets.open("diagnostic/qemu-linux-disk-initramfs.bytes").bufferedReader().use { it.readText().trim().toLong() }
            check(ramBytes in 1L..8388608L)
            val ramPin = stageFixed("qemu-linux-disk-initramfs.bin", "qemu-linux-disk-initramfs.sha256", ramdisk, ramBytes)
            val builder = ProcessBuilder(engine.absolutePath,
                "-no-user-config", "-L", File(root, "firmware").absolutePath,
                "-bios", File(root, "firmware/bios-256k.bin").absolutePath,
                "-machine", "pc,accel=tcg", "-cpu", "qemu64", "-smp", "1", "-m", "512",
                "-nodefaults", "-display", "none", "-monitor", "none", "-serial", "stdio",
                "-nic", "none", "-no-reboot", "-global", "apic.vapic=off",
                "-kernel", File(root, "guest/bzImage").absolutePath,
                "-initrd", ramdisk.absolutePath,
                "-append", "console=ttyS0 rdinit=/init panic=1",
                "-drive", "file=" + disk.absolutePath + ",format=raw,if=ide,snapshot=on")
                .directory(dir).redirectErrorStream(true)
            val env = builder.environment()
            env.clear()
            env["PATH"] = "/system/bin"
            env["HOME"] = dir.absolutePath
            env["TMPDIR"] = dir.absolutePath
            val child = synchronized(linuxBootLock) {
                check(linuxBootForeground && linuxBootProcess == null) { "App not foreground or another test is running" }
                builder.start().also { linuxBootProcess = it }
            }
            process = child
            child.outputStream.close()
            val output = java.io.ByteArrayOutputStream()
            val incomplete = java.util.concurrent.atomic.AtomicBoolean(false)
            val reader = Thread {
                try {
                    child.inputStream.use { input ->
                        val buf = ByteArray(4096)
                        while (true) {
                            val n = input.read(buf)
                            if (n < 0) break
                            if (output.size() + n > 262144) {
                                incomplete.set(true)
                                child.destroyForcibly()
                                break
                            }
                            output.write(buf, 0, n)
                        }
                    }
                } catch (_: Exception) { incomplete.set(true) }
            }
            reader.isDaemon = true
            reader.start()
            val deadline = android.os.SystemClock.elapsedRealtime() + 180000L
            var finished = false
            var stop = ""
            while (android.os.SystemClock.elapsedRealtime() < deadline) {
                if (child.waitFor(1, TimeUnit.SECONDS)) { finished = true; break }
                if (!temperatureOkay()) { stop = "thermal"; break }
                if (!synchronized(linuxBootLock) { linuxBootForeground }) { stop = "background"; break }
            }
            if (!finished) { if (stop.isEmpty()) stop = "timeout"; child.destroyForcibly() }
            reader.join(1500)
            val report = if (reader.isAlive) "" else output.toString("UTF-8").replace("\r", "")
            val unchanged = disk.inputStream().use { candidateComponentHash(it, 1048576L) } == diskPin &&
                ramdisk.inputStream().use { candidateComponentHash(it, ramBytes) } == ramPin &&
                verifyLinuxGuestStage(root) == 15731354L
            val exit = if (finished) child.exitValue() else -1
            val complete = finished && !reader.isAlive && !incomplete.get()
            val expected = listOf("PLAYFORGE_LINUX_DISK_PID1_OK", "PLAYFORGE_LINUX_DISK_DEVICE_OK",
                "PLAYFORGE_LINUX_DISK_READ_OK", "PLAYFORGE_LINUX_DISK_WRITE_READBACK_OK",
                "PLAYFORGE_LINUX_DISK_FIXED_TEST_OK")
            val actual = report.lines().filter { it.startsWith("PLAYFORGE_LINUX_DISK_") }
            val ok = complete && exit == 0 && unchanged && actual == expected &&
                report.contains("reboot: Power down") && !report.contains("Kernel panic", true)
            "FIXED LINUX DISK — offline diagnostic\n" +
                (if (ok) "PLAYFORGE_ANDROID_LINUX_DISK_OK" else "PLAYFORGE_ANDROID_LINUX_DISK_FAILED") +
                "\nProcess exit: " + exit + "\nOutput complete: " + complete +
                "\nVerified input data unchanged: " + unchanged + "\nStop reason: " + stop +
                "\nElapsed ms: " + (android.os.SystemClock.elapsedRealtime() - started) +
                "\n" + report.takeLast(24000) +
                "\nFixed 1 MiB snapshot and bounded Linux guest only; no Wine, external disk, network or policy changes."
        } catch (error: Exception) {
            "PLAYFORGE_ANDROID_LINUX_DISK_FAILED: " + (error.message ?: error.javaClass.simpleName)
        } finally {
            synchronized(linuxBootLock) {
                process?.destroyForcibly()
                if (linuxBootProcess === process) linuxBootProcess = null
            }
            workspace?.let { dir ->
                dir.listFiles()?.filter { it.isFile && it.canonicalPath == it.absolutePath }?.forEach { it.delete() }
                dir.delete()
            }
        }
    }

    // Fixed internal disk image, not a user-provided guest or a general disk loader.
    private fun testFixedQemuDiskSnapshot(): String {
        var process: Process? = null
        var workspace: File? = null
        val started = android.os.SystemClock.elapsedRealtime()
        val summary = mutableListOf("FIXED DISK SNAPSHOT — isolated backend diagnostics")
        return try {
            val ready = auditLinuxGuestReadiness()
            check(ready.lines().contains("PLAYFORGE_ANDROID_LINUX_GUEST_INPUTS_OK") &&
                ready.lines().contains("PLAYFORGE_ANDROID_LINUX_GUEST_RESOURCES_OK"))
            val root = File(filesDir.canonicalFile, "linux-guest-review/verified-inert-linux-v1")
            val engine = File(applicationInfo.nativeLibraryDir, "libplayforge_qemu_tci.so")
            val dir = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "qemu-fixed-disk-").toFile()
            workspace = dir
            val disk = File(dir, "fixture.raw")
            val pin = assets.open("diagnostic/qemu-disk.sha256").bufferedReader().use { it.readText().trim() }
            check(pin.matches(Regex("[0-9a-f]{64}")))
            check(disk.createNewFile())
            disk.outputStream().use { out ->
                check(assets.open("diagnostic/qemu-disk.raw").use { candidateComponentHash(it, 1048576L, out) } == pin)
                out.fd.sync()
            }
            check(disk.length() == 1048576L)
            val readDisk = File(dir, "read-only.raw")
            val readPin = assets.open("diagnostic/qemu-disk-read.sha256").bufferedReader().use { it.readText().trim() }
            check(readPin.matches(Regex("[0-9a-f]{64}")) && readDisk.createNewFile())
            readDisk.outputStream().use { out ->
                check(assets.open("diagnostic/qemu-disk-read.raw").use { candidateComponentHash(it, 1048576L, out) } == readPin)
                out.fd.sync()
            }
            val rom = File(dir, "arithmetic.rom")
            val romPin = assets.open("diagnostic/qemu-arithmetic.sha256").bufferedReader().use { it.readText().trim() }
            check(romPin.matches(Regex("[0-9a-f]{64}")) && rom.createNewFile())
            rom.outputStream().use { out ->
                check(assets.open("diagnostic/qemu-arithmetic.rom").use { candidateComponentHash(it, 65536L, out) } == romPin)
                out.fd.sync()
            }
            // Isolate CPU execution, firmware disk reads and overlay writes. Stop at first failure.
            val stages = listOf("CONTROL_NO_DISK", "RAW_READ_ONLY", "SNAPSHOT_PAUSED", "ROM_WITH_SNAPSHOT", "BIOS_RAW_READ", "BIOS_SNAPSHOT_READ", "SNAPSHOT_GUEST_RW")
            var allOkay = true
            for (stage in stages) {
                val paused = stage in setOf("CONTROL_NO_DISK", "RAW_READ_ONLY", "SNAPSHOT_PAUSED")
                val args = mutableListOf(engine.absolutePath,
                    "-no-user-config", "-L", File(root, "firmware").absolutePath,
                    "-bios", if (stage == "ROM_WITH_SNAPSHOT") rom.absolutePath else File(root, "firmware/bios-256k.bin").absolutePath,
                    "-machine", "pc,accel=tcg", "-cpu", "qemu64", "-smp", "1", "-m", "64",
                    "-nodefaults", "-display", "none", "-monitor", "none", "-serial", "none",
                    "-nic", "none", "-no-reboot", "-global", "apic.vapic=off")
                when (stage) {
                    "CONTROL_NO_DISK" -> Unit
                    "RAW_READ_ONLY" -> args.addAll(listOf("-drive", "file=" + disk.absolutePath + ",format=raw,if=none,id=pfdiag,readonly=on"))
                    // IDE may require a writable backend; this private fixture executes reads only and is rehashed.
                    "BIOS_RAW_READ" -> args.addAll(listOf("-drive", "file=" + readDisk.absolutePath + ",format=raw,if=ide"))
                    "BIOS_SNAPSHOT_READ" -> args.addAll(listOf("-drive", "file=" + readDisk.absolutePath + ",format=raw,if=ide,snapshot=on"))
                    "SNAPSHOT_PAUSED", "ROM_WITH_SNAPSHOT", "SNAPSHOT_GUEST_RW" ->
                        args.addAll(listOf("-drive", "file=" + disk.absolutePath + ",format=raw,if=ide,snapshot=on"))
                    else -> error("Unknown fixed stage")
                }
                if (paused) args.addAll(listOf("-S", "-qmp", "stdio"))
                else {
                    if (stage != "ROM_WITH_SNAPSHOT") args.addAll(listOf("-boot", "c"))
                    args.addAll(listOf("-debugcon", "stdio", "-device", "isa-debug-exit,iobase=0xf4,iosize=0x04"))
                }
                val builder = ProcessBuilder(args).directory(dir).redirectErrorStream(true)
                val env = builder.environment()
                env.clear()
                env["PATH"] = "/system/bin"
                env["HOME"] = dir.absolutePath
                env["TMPDIR"] = dir.absolutePath
                val stageStart = android.os.SystemClock.elapsedRealtime()
                val child = synchronized(linuxBootLock) {
                    check(linuxBootForeground && linuxBootProcess == null)
                    builder.start().also { linuxBootProcess = it }
                }
                process = child
                val output = java.io.ByteArrayOutputStream()
                val incomplete = java.util.concurrent.atomic.AtomicBoolean(false)
                val reader = Thread {
                    try {
                        child.inputStream.use { input ->
                            val buf = ByteArray(1024)
                            while (true) {
                                val n = input.read(buf)
                                if (n < 0) break
                                if (output.size() + n > 65536) {
                                    incomplete.set(true)
                                    child.destroyForcibly()
                                    break
                                }
                                output.write(buf, 0, n)
                            }
                        }
                    } catch (_: Exception) { incomplete.set(true) }
                }
                reader.isDaemon = true
                reader.start()
                var inputError = false
                try {
                    child.outputStream.use { stream ->
                        if (paused) {
                            // Only these four constant QMP messages; no external input or guest execution.
                            val commands = listOf(
                                """{"execute":"qmp_capabilities","id":"caps"}""",
                                """{"execute":"query-status","id":"status"}""",
                                """{"execute":"query-block","id":"blocks"}""",
                                """{"execute":"quit","id":"quit"}""")
                            stream.write((commands.joinToString("\n") + "\n").toByteArray(Charsets.US_ASCII))
                            stream.flush()
                        }
                    }
                } catch (_: java.io.IOException) { inputError = true }
                val finished = child.waitFor(60, TimeUnit.SECONDS)
                if (!finished) child.destroyForcibly()
                reader.join(1500)
                val report = if (reader.isAlive) "" else output.toString("UTF-8").replace("\r", "")
                val unchanged = disk.inputStream().use { candidateComponentHash(it, 1048576L) } == pin &&
                    readDisk.inputStream().use { candidateComponentHash(it, 1048576L) } == readPin &&
                    rom.inputStream().use { candidateComponentHash(it, 65536L) } == romPin
                val exit = if (finished) child.exitValue() else -1
                val complete = finished && !reader.isAlive && !incomplete.get() && !inputError
                var protocolOkay = false
                if (paused && complete && exit == 0) {
                    val messages = report.lines().mapNotNull { line ->
                        try { org.json.JSONObject(line) } catch (_: org.json.JSONException) { null }
                    }
                    fun response(id: String): org.json.JSONObject? =
                        messages.singleOrNull { it.optString("id") == id && it.has("return") }
                    val status = response("status")?.optJSONObject("return")
                    val blocks = response("blocks")?.optJSONArray("return")
                    val inserted = blocks?.optJSONObject(0)?.optJSONObject("inserted")
                    val correctBlock = when (stage) {
                        "CONTROL_NO_DISK" -> blocks?.length() == 0
                        "RAW_READ_ONLY" -> blocks?.length() == 1 && inserted?.optString("drv") == "raw" && inserted.optBoolean("ro")
                        "SNAPSHOT_PAUSED" -> blocks?.length() == 1 && inserted?.optString("drv") == "qcow2" && !inserted.optBoolean("ro", true)
                        else -> false
                    }
                    protocolOkay = messages.any { it.has("QMP") } && response("caps") != null &&
                        status?.has("running") == true && !status.optBoolean("running", true) &&
                        correctBlock && messages.none { it.has("error") }
                }
                val expected = when (stage) {
                    "ROM_WITH_SNAPSHOT" -> listOf("PLAYFORGE_TCI_X86_ARITHMETIC_OK")
                    "BIOS_RAW_READ", "BIOS_SNAPSHOT_READ" -> listOf("PLAYFORGE_DISK_BOOT_ENTRY",
                        "PLAYFORGE_DISK_EDD_OK", "PLAYFORGE_DISK_READ_OK", "PLAYFORGE_DISK_READ_ONLY_OK")
                    "SNAPSHOT_GUEST_RW" -> listOf("PLAYFORGE_DISK_BOOT_ENTRY", "PLAYFORGE_DISK_EDD_OK",
                        "PLAYFORGE_DISK_READ_OK", "PLAYFORGE_DISK_WRITE_OK", "PLAYFORGE_TCI_DISK_SNAPSHOT_RW_OK")
                    else -> emptyList()
                }
                val actual = report.lines().filter { it.startsWith("PLAYFORGE_") }
                val ok = complete && unchanged && if (paused) protocolOkay else (
                    exit == 85 && actual == expected &&
                        !report.contains("PLAYFORGE_TCI_DISK_SNAPSHOT_RW_FAILED"))
                summary.add(stage + ": " + if (ok) "OK" else "FAILED")
                summary.add("Process exit: " + exit + (if (exit == 132) " (consistent with SIGILL; fault location unknown)" else ""))
                summary.add("Stage elapsed ms: " + (android.os.SystemClock.elapsedRealtime() - stageStart))
                summary.add("Base disk unchanged: " + unchanged)
                summary.add("Output complete: " + complete + "; QMP input error: " + inputError)
                if (!ok || !paused) summary.add(report.takeLast(10000))
                if (finished) {
                    synchronized(linuxBootLock) {
                        if (linuxBootProcess === child) linuxBootProcess = null
                    }
                    process = null
                }
                if (!ok) {
                    summary.add("Stopped at: " + stage + "; later stages not attempted")
                    allOkay = false
                    break
                }
            }
            summary.add(if (allOkay) "PLAYFORGE_ANDROID_DISK_SNAPSHOT_OK" else "PLAYFORGE_ANDROID_DISK_SNAPSHOT_FAILED")
            summary.add("Elapsed ms: " + (android.os.SystemClock.elapsedRealtime() - started))
            summary.add("Fixed internal 1 MiB disk fixtures and arithmetic ROM only; no OS, external disk, Wine or network. No policy changes.")
            summary.joinToString("\n")
        } catch (error: Exception) {
            summary.add("PLAYFORGE_ANDROID_DISK_SNAPSHOT_FAILED: " + (error.message ?: error.javaClass.simpleName))
            summary.joinToString("\n")
        } finally {
            synchronized(linuxBootLock) {
                process?.destroyForcibly()
                if (linuxBootProcess === process) linuxBootProcess = null
            }
            workspace?.let { dir ->
                dir.listFiles()?.filter { it.isFile && it.canonicalPath == it.absolutePath }?.forEach { it.delete() }
                dir.delete()
            }
        }
    }

    private external fun nativeProbe(): String
    private fun probeResult(): String = try {
        System.loadLibrary("playforge_probe")
        nativeProbe()
    } catch (error: LinkageError) {
        "PLAYFORGE_ANDROID_NATIVE_FAILED: ${error.message}"
    } catch (error: Exception) {
        "PLAYFORGE_ANDROID_NATIVE_FAILED: ${error.message}"
    }

    private fun processProbeResult(): String {
        var process: Process? = null
        return try {
            val executable = File(applicationInfo.nativeLibraryDir, "libplayforge_process_probe.so")
            val child = ProcessBuilder(executable.absolutePath).redirectErrorStream(true).start()
            process = child
            if (!child.waitFor(2, TimeUnit.SECONDS)) {
                child.destroyForcibly()
                "PLAYFORGE_ANDROID_PROCESS_TIMEOUT"
            } else {
                val output = child.inputStream.bufferedReader().use { it.readText() }.trim()
                if (child.exitValue() == 0 && output == "PLAYFORGE_ANDROID_PROCESS_OK") output
                else "PLAYFORGE_ANDROID_PROCESS_FAILED: exit=${child.exitValue()} output=$output"
            }
        } catch (error: Exception) {
            "PLAYFORGE_ANDROID_PROCESS_FAILED: ${error.message}"
        } finally {
            process?.destroy()
        }
    }

    private fun prootVersionProbe(): String {
        var process: Process? = null
        var workspace: File? = null
        return try {
            val executable = File(applicationInfo.nativeLibraryDir, "libproot.so")
            check(executable.isFile && executable.canonicalPath == executable.absolutePath) { "Packaged PRoot absent or redirected" }
            check(executable.length() == 213368L) { "PRoot size mismatch" }
            val digest = MessageDigest.getInstance("SHA-256")
            executable.inputStream().use { input ->
                val buffer = ByteArray(65536)
                while (true) {
                    val count = input.read(buffer)
                    if (count < 0) break
                    digest.update(buffer, 0, count)
                }
            }
            val sha = digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
            check(sha == "297abc237247682a84a3fd4283b28f69506502b4b852faf71fd726fb5d955d60") { "PRoot SHA256 mismatch" }
            val loader = File(applicationInfo.nativeLibraryDir, "libproot-loader.so")
            check(loader.isFile && loader.canonicalPath == loader.absolutePath && loader.length() == 5560L) { "PRoot loader missing or size mismatch" }
            val loaderSha = MessageDigest.getInstance("SHA-256").digest(loader.readBytes()).joinToString("") { "%02x".format(it.toInt() and 255) }
            check(loaderSha == "de0ace1adc76ab0555b3dbbfbff0e78c1ac14017b255262707867aea70c49437") { "PRoot loader SHA256 mismatch" }
            val dir = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "proot-version-").toFile()
            workspace = dir
            val builder = ProcessBuilder(executable.absolutePath, "--version")
                .directory(dir).redirectErrorStream(true)
            val env = builder.environment()
            env.keys.filter { it.startsWith("PROOT_") || it.startsWith("LD_") }.toList().forEach { env.remove(it) }
            env["HOME"] = dir.absolutePath
            env["TMPDIR"] = dir.absolutePath
            env["PROOT_LOADER"] = loader.absolutePath
            env["PROOT_TMP_DIR"] = dir.absolutePath
            env.remove("PROOT_NO_SECCOMP")
            val child = builder.start()
            process = child
            child.outputStream.close()
            val output = java.io.ByteArrayOutputStream()
            val tooLarge = java.util.concurrent.atomic.AtomicBoolean(false)
            val readFailed = java.util.concurrent.atomic.AtomicBoolean(false)
            val reader = Thread {
                try {
                    child.inputStream.use { input ->
                        val buf = ByteArray(1024)
                        while (true) {
                            val n = input.read(buf)
                            if (n < 0) break
                            if (output.size() + n > 8192) {
                                tooLarge.set(true)
                                child.destroyForcibly()
                                break
                            }
                            output.write(buf, 0, n)
                        }
                    }
                } catch (_: Exception) { readFailed.set(true) }
            }
            reader.isDaemon = true
            reader.start()
            if (!child.waitFor(3, TimeUnit.SECONDS)) {
                child.destroyForcibly()
                reader.join(1000)
                "PLAYFORGE_PROOT_VERSION_TIMEOUT"
            } else {
                reader.join(1000)
                if (reader.isAlive || tooLarge.get() || readFailed.get()) {
                    "PLAYFORGE_PROOT_VERSION_FAILED: incomplete or excessive output"
                } else {
                    val version = output.toString("UTF-8").trim()
                    if (child.exitValue() == 0 && version.contains("proot", ignoreCase = true))
                        "PLAYFORGE_PROOT_VERSION_OK: " + version + "\nSHA256: " + sha + "\nLoader SHA256: " + loaderSha
                    else "PLAYFORGE_PROOT_VERSION_FAILED: exit=" + child.exitValue() + " output=" + version
                }
            }
        } catch (error: Exception) {
            "PLAYFORGE_PROOT_VERSION_FAILED: " + (error.message ?: error.javaClass.simpleName)
        } finally {
            process?.destroyForcibly()
            // The directory is intentionally not recursively deleted or reused.
            workspace?.delete()
        }
    }

    private fun auditNativePrefixReadiness(): String {
        var process: Process? = null
        var workspace: File? = null
        var fixture: File? = null
        return try {
            val archive = nativePrefixDataFile()
            verifyNativePrefixData(archive)
            val pins = linkedMapOf<String, NativePrefixStaging.Pin>()
            java.util.zip.ZipFile(archive).use { zip ->
                val manifest = zip.getEntry("manifest.jsonl") ?: error("Manifest missing")
                check(manifest.size in 1L..1048576L)
                zip.getInputStream(manifest).bufferedReader(Charsets.UTF_8).useLines { lines ->
                    lines.forEach { line ->
                        val row = org.json.JSONObject(line)
                        check(pins.size < 841)
                        check(pins.put(row.getString("path"), NativePrefixStaging.Pin(row.getLong("bytes"), row.getString("sha256"))) == null)
                    }
                }
            }
            check(pins.size == 841)
            NativePrefixStaging.verify(File(archive.parentFile!!, "verified-inert-layout"), pins)
            val componentPins = mapOf(
                "libplayforge_native_wineserver.so" to "dc0c55d60f867edd24766cf5c4c7b7f368a61118a356875d05ce9532e23e02d7",
                "libplayforge_native_wine.so" to "960a3f05495200e41ccf8945604ede697761c8a9221838e8f3370e21f331dd42",
                "libplayforge_native_ntdll.so" to "3c9c535127ca2369503a9ca2e0142afd6c3461d652d70e5de87c77b9fff8cd56"
            )
            for ((name, sha) in componentPins) {
                val file = File(applicationInfo.nativeLibraryDir, name)
                check(file.isFile && file.canonicalPath == file.absolutePath && file.length() in 1L..16777216L) { "Native component absent or invalid: " + name }
                check(file.inputStream().use { candidateComponentHash(it, file.length()) } == sha) { "Native component SHA256 mismatch: " + name }
            }
            val executable = File(applicationInfo.nativeLibraryDir, "libplayforge_native_memory_probe.so")
            check(executable.isFile && executable.canonicalPath == executable.absolutePath && executable.length() in 1L..1048576L)
            val probeSha = assets.open("diagnostic/native-memory.sha256").bufferedReader().use { it.readText().trim() }
            check(probeSha.matches(Regex("[0-9a-f]{64}")))
            check(executable.inputStream().use { candidateComponentHash(it, executable.length()) } == probeSha)
            val dir = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "native-memory-audit-").toFile()
            workspace = dir
            val data = File(dir, "memory-data.bin")
            check(data.createNewFile())
            fixture = data
            data.outputStream().use { it.write(ByteArray(65536)); it.fd.sync() }
            val before = data.inputStream().use { candidateComponentHash(it, 65536L) }
            val builder = ProcessBuilder(executable.absolutePath)
                .directory(dir).redirectErrorStream(true)
            val env = builder.environment()
            env.clear()
            env["PATH"] = "/system/bin"
            env["HOME"] = dir.absolutePath
            env["TMPDIR"] = dir.absolutePath
            val child = builder.start()
            process = child
            child.outputStream.close()
            val output = java.io.ByteArrayOutputStream()
            val tooLarge = java.util.concurrent.atomic.AtomicBoolean(false)
            val readFailed = java.util.concurrent.atomic.AtomicBoolean(false)
            val reader = Thread {
                try {
                    child.inputStream.use { input ->
                        val buf = ByteArray(1024)
                        while (true) {
                            val n = input.read(buf)
                            if (n < 0) break
                            if (output.size() + n > 8192) {
                                tooLarge.set(true)
                                child.destroyForcibly()
                                break
                            }
                            output.write(buf, 0, n)
                        }
                    }
                } catch (_: Exception) { readFailed.set(true) }
            }
            reader.isDaemon = true
            reader.start()
            if (!child.waitFor(5, TimeUnit.SECONDS)) {
                child.destroyForcibly()
                reader.join(1000)
                error("Native memory probe timed out")
            } else {
                reader.join(1000)
                if (reader.isAlive || tooLarge.get() || readFailed.get()) {
                    error("Native memory probe output incomplete or excessive")
                } else {
                    val report = output.toString("UTF-8").trim()
                    check(child.exitValue() == 0 && report.lines().contains("PLAYFORGE_NATIVE_MEMORY_AUDIT_COMPLETE")) { "Incomplete native memory audit: exit=" + child.exitValue() + "\n" + report }
                    check(data.inputStream().use { candidateComponentHash(it, 65536L) } == before) { "Diagnostic data changed" }
                    val permitted = report.lines().contains("PLAYFORGE_NATIVE_MPROTECT_BOTH_PERMITTED") &&
                        report.lines().any { it.startsWith("PRIVATE_R_TO_RX mprotect rc=0 errno=0 ") } &&
                        report.lines().any { it.startsWith("PRIVATE_COW_RW_TO_RX mprotect rc=0 errno=0 ") }
                    val verdict = if (permitted) "PLAYFORGE_NATIVE_PREFIX_MEMORY_PREFLIGHT_OK" else "PLAYFORGE_NATIVE_PREFIX_BLOCKED_MEMORY"
                    "WINE 11 NATIVE PREFIX PREFLIGHT — diagnostic only\n" +
                        "Staged files verified: " + pins.size + "\nVerified native component hashes: 3\n" +
                        "Native probe SHA256: " + probeSha + "\n" + report + "\nDiagnostic data SHA256 unchanged: " + before +
                        "\n" + verdict + "\nWineBoot not started; no Windows or mapped-byte execution. Memory result alone does not prove prefix compatibility. Android security policy unchanged."
                }
            }
        } catch (error: Exception) {
            "WINE 11 NATIVE PREFIX PREFLIGHT — diagnostic only\nPLAYFORGE_NATIVE_PREFIX_PREFLIGHT_FAILED: " + (error.message ?: error.javaClass.simpleName) + "\nWineBoot not started."
        } finally {
            process?.destroyForcibly()
            fixture?.delete()
            workspace?.delete()
        }
    }

    private fun qemuTciVersionProbe(): String {
        var process: Process? = null
        var workspace: File? = null
        return try {
            check(Build.VERSION.SDK_INT >= 34) { "QEMU 11.1.4 requires Android 14 (API 34) or newer" }
            val executable = File(applicationInfo.nativeLibraryDir, "libplayforge_qemu_tci.so")
            check(executable.isFile && executable.canonicalPath == executable.absolutePath && executable.length() == 67391712L) { "Reviewed QEMU component absent or invalid" }
            val sha = executable.inputStream().use { candidateComponentHash(it, 67391712L) }
            check(sha == "c1d3477fb5e095aba0c8717e9c16084a7867f534805ded4af4604323a9e1ac26") { "Reviewed QEMU SHA256 mismatch" }
            val dir = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "qemu-tci-version-").toFile()
            workspace = dir
            val builder = ProcessBuilder(executable.absolutePath, "--version")
                .directory(dir).redirectErrorStream(true)
            val env = builder.environment()
            env.clear()
            env["PATH"] = "/system/bin"
            env["HOME"] = dir.absolutePath
            env["TMPDIR"] = dir.absolutePath
            val child = builder.start()
            process = child
            child.outputStream.close()
            val output = java.io.ByteArrayOutputStream()
            val tooLarge = java.util.concurrent.atomic.AtomicBoolean(false)
            val readFailed = java.util.concurrent.atomic.AtomicBoolean(false)
            val reader = Thread {
                try {
                    child.inputStream.use { input ->
                        val buf = ByteArray(1024)
                        while (true) {
                            val n = input.read(buf)
                            if (n < 0) break
                            if (output.size() + n > 8192) {
                                tooLarge.set(true)
                                child.destroyForcibly()
                                break
                            }
                            output.write(buf, 0, n)
                        }
                    }
                } catch (_: Exception) { readFailed.set(true) }
            }
            reader.isDaemon = true
            reader.start()
            if (!child.waitFor(3, TimeUnit.SECONDS)) {
                child.destroyForcibly()
                reader.join(1000)
                "PLAYFORGE_ANDROID_QEMU_TCI_VERSION_TIMEOUT"
            } else {
                reader.join(1000)
                if (reader.isAlive || tooLarge.get() || readFailed.get()) {
                    "PLAYFORGE_ANDROID_QEMU_TCI_VERSION_FAILED: incomplete or excessive output"
                } else {
                    val version = output.toString("UTF-8").trim()
                    if (child.exitValue() == 0 && version.lineSequence().firstOrNull()?.startsWith("QEMU emulator version 11.1.4") == true)
                        "PLAYFORGE_ANDROID_QEMU_TCI_VERSION_OK\n" + version + "\nSHA256: " + sha + "\nVersion only; no guest boot or Windows execution."
                    else "PLAYFORGE_ANDROID_QEMU_TCI_VERSION_FAILED: exit=" + child.exitValue() + " output=" + version
                }
            }
        } catch (error: Exception) {
            "PLAYFORGE_ANDROID_QEMU_TCI_VERSION_FAILED: " + (error.message ?: error.javaClass.simpleName)
        } finally {
            process?.destroyForcibly()
            workspace?.delete()
        }
    }

    private fun qemuTciArithmeticProbe(): String {
        var process: Process? = null
        var workspace: File? = null
        var romFile: File? = null
        return try {
            check(Build.VERSION.SDK_INT >= 34) { "QEMU 11.1.4 requires Android 14 (API 34) or newer" }
            val executable = File(applicationInfo.nativeLibraryDir, "libplayforge_qemu_tci.so")
            check(executable.isFile && executable.canonicalPath == executable.absolutePath && executable.length() == 67391712L) { "Reviewed QEMU component absent or invalid" }
            val sha = executable.inputStream().use { candidateComponentHash(it, 67391712L) }
            check(sha == "c1d3477fb5e095aba0c8717e9c16084a7867f534805ded4af4604323a9e1ac26") { "Reviewed QEMU SHA256 mismatch" }
            val dir = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "qemu-tci-arithmetic-").toFile()
            workspace = dir
            val rom = File(dir, "arithmetic.rom")
            val bytes = assets.open("diagnostic/qemu-arithmetic.rom").use { it.readBytes() }
            check(bytes.size == 65536)
            val pin = assets.open("diagnostic/qemu-arithmetic.sha256").bufferedReader().use { it.readText().trim() }
            check(pin.matches(Regex("[0-9a-f]{64}")))
            check(bytes.inputStream().use { candidateComponentHash(it, 65536L) } == pin)
            check(rom.createNewFile())
            romFile = rom
            rom.outputStream().use { it.write(bytes); it.fd.sync() }
            check(rom.inputStream().use { candidateComponentHash(it, 65536L) } == pin)
            val builder = ProcessBuilder(executable.absolutePath,
                "-machine", "pc,accel=tcg", "-smp", "1", "-m", "32",
                "-nodefaults", "-display", "none", "-monitor", "none",
                "-serial", "none", "-nic", "none", "-no-reboot",
                "-global", "apic.vapic=off",
                "-bios", rom.absolutePath, "-debugcon", "stdio",
                "-device", "isa-debug-exit,iobase=0xf4,iosize=0x04")
                .directory(dir).redirectErrorStream(true)
            val env = builder.environment()
            env.clear()
            env["PATH"] = "/system/bin"
            env["HOME"] = dir.absolutePath
            env["TMPDIR"] = dir.absolutePath
            val child = builder.start()
            process = child
            child.outputStream.close()
            val output = java.io.ByteArrayOutputStream()
            val tooLarge = java.util.concurrent.atomic.AtomicBoolean(false)
            val readFailed = java.util.concurrent.atomic.AtomicBoolean(false)
            val reader = Thread {
                try {
                    child.inputStream.use { input ->
                        val buf = ByteArray(1024)
                        while (true) {
                            val n = input.read(buf)
                            if (n < 0) break
                            if (output.size() + n > 8192) {
                                tooLarge.set(true)
                                child.destroyForcibly()
                                break
                            }
                            output.write(buf, 0, n)
                        }
                    }
                } catch (_: Exception) { readFailed.set(true) }
            }
            reader.isDaemon = true
            reader.start()
            if (!child.waitFor(20, TimeUnit.SECONDS)) {
                child.destroyForcibly()
                reader.join(1000)
                "PLAYFORGE_ANDROID_QEMU_TCI_ARITHMETIC_TIMEOUT"
            } else {
                reader.join(1000)
                if (reader.isAlive || tooLarge.get() || readFailed.get()) {
                    "PLAYFORGE_ANDROID_QEMU_TCI_ARITHMETIC_FAILED: incomplete or excessive output"
                } else {
                    val report = output.toString("UTF-8").trim()
                    check(rom.inputStream().use { candidateComponentHash(it, 65536L) } == pin) { "ROM changed" }
                    if (child.exitValue() == 85 && !report.contains("kvmvapic.bin", ignoreCase = true) && report.lines().contains("PLAYFORGE_TCI_X86_ARITHMETIC_OK"))
                        "PLAYFORGE_ANDROID_QEMU_TCI_ARITHMETIC_OK\n" + report + "\nGuest exit: 85\nROM SHA256: " + pin + "\nEngine SHA256: " + sha + "\nFixed 16-bit arithmetic only; no Windows, storage or network attached."
                    else "PLAYFORGE_ANDROID_QEMU_TCI_ARITHMETIC_FAILED: exit=" + child.exitValue() + " output=" + report
                }
            }
        } catch (error: Exception) {
            "PLAYFORGE_ANDROID_QEMU_TCI_ARITHMETIC_FAILED: " + (error.message ?: error.javaClass.simpleName)
        } finally {
            process?.destroyForcibly()
            romFile?.delete()
            workspace?.delete()
        }
    }

    private fun qemuTciModesProbe(): String {
        var process: Process? = null
        var workspace: File? = null
        var romFile: File? = null
        return try {
            check(Build.VERSION.SDK_INT >= 34) { "QEMU 11.1.4 requires Android 14 (API 34) or newer" }
            val executable = File(applicationInfo.nativeLibraryDir, "libplayforge_qemu_tci.so")
            check(executable.isFile && executable.canonicalPath == executable.absolutePath && executable.length() == 67391712L) { "Reviewed QEMU component absent or invalid" }
            val sha = executable.inputStream().use { candidateComponentHash(it, 67391712L) }
            check(sha == "c1d3477fb5e095aba0c8717e9c16084a7867f534805ded4af4604323a9e1ac26") { "Reviewed QEMU SHA256 mismatch" }
            val dir = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "qemu-tci-modes-").toFile()
            workspace = dir
            val rom = File(dir, "modes.rom")
            val bytes = assets.open("diagnostic/qemu-modes.rom").use { it.readBytes() }
            check(bytes.size == 65536)
            val pin = assets.open("diagnostic/qemu-modes.sha256").bufferedReader().use { it.readText().trim() }
            check(pin.matches(Regex("[0-9a-f]{64}")))
            check(bytes.inputStream().use { candidateComponentHash(it, 65536L) } == pin)
            check(rom.createNewFile())
            romFile = rom
            rom.outputStream().use { it.write(bytes); it.fd.sync() }
            check(rom.inputStream().use { candidateComponentHash(it, 65536L) } == pin)
            val builder = ProcessBuilder(executable.absolutePath,
                "-machine", "pc,accel=tcg", "-cpu", "qemu64", "-smp", "1", "-m", "32",
                "-nodefaults", "-display", "none", "-monitor", "none",
                "-serial", "none", "-nic", "none", "-no-reboot",
                "-global", "apic.vapic=off",
                "-bios", rom.absolutePath, "-debugcon", "stdio",
                "-device", "isa-debug-exit,iobase=0xf4,iosize=0x04")
                .directory(dir).redirectErrorStream(true)
            val env = builder.environment()
            env.clear()
            env["PATH"] = "/system/bin"
            env["HOME"] = dir.absolutePath
            env["TMPDIR"] = dir.absolutePath
            val child = builder.start()
            process = child
            child.outputStream.close()
            val output = java.io.ByteArrayOutputStream()
            val tooLarge = java.util.concurrent.atomic.AtomicBoolean(false)
            val readFailed = java.util.concurrent.atomic.AtomicBoolean(false)
            val reader = Thread {
                try {
                    child.inputStream.use { input ->
                        val buf = ByteArray(1024)
                        while (true) {
                            val n = input.read(buf)
                            if (n < 0) break
                            if (output.size() + n > 8192) {
                                tooLarge.set(true)
                                child.destroyForcibly()
                                break
                            }
                            output.write(buf, 0, n)
                        }
                    }
                } catch (_: Exception) { readFailed.set(true) }
            }
            reader.isDaemon = true
            reader.start()
            if (!child.waitFor(20, TimeUnit.SECONDS)) {
                child.destroyForcibly()
                reader.join(1000)
                "PLAYFORGE_ANDROID_QEMU_TCI_MODES_TIMEOUT"
            } else {
                reader.join(1000)
                if (reader.isAlive || tooLarge.get() || readFailed.get()) {
                    "PLAYFORGE_ANDROID_QEMU_TCI_MODES_FAILED: incomplete or excessive output"
                } else {
                    val report = output.toString("UTF-8").trim()
                    check(rom.inputStream().use { candidateComponentHash(it, 65536L) } == pin) { "ROM changed" }
                    if (child.exitValue() == 85 && !report.contains("kvmvapic.bin", ignoreCase = true) && report.lines().filter { it.startsWith("PLAYFORGE_TCI_") } == listOf("PLAYFORGE_TCI_REAL16_OK", "PLAYFORGE_TCI_PROTECTED32_OK", "PLAYFORGE_TCI_LONG64_OK", "PLAYFORGE_TCI_MEMORY_ALIAS_OK", "PLAYFORGE_TCI_PAGE_COPY_OK", "PLAYFORGE_TCI_FUNCTION_CALL_OK", "PLAYFORGE_TCI_STAGE_HANDOFF_OK", "PLAYFORGE_TCI_IMAGE_HEADER_OK", "PLAYFORGE_TCI_ELF64_LOAD_OK", "PLAYFORGE_TCI_PE64_LOAD_OK", "PLAYFORGE_TCI_PE64_RELOC_OK", "PLAYFORGE_TCI_PE64_IAT_OK", "PLAYFORGE_TCI_PE64_EXPORT_OK", "PLAYFORGE_TCI_PE64_DLLMAIN_OK", "PLAYFORGE_TCI_PE64_TLS_OK", "PLAYFORGE_TCI_EXCEPTION_OK", "PLAYFORGE_TCI_PE64_MODULES_OK"))
                        "PLAYFORGE_ANDROID_QEMU_TCI_MODES_OK\n" + report + "\nGuest exit: 85\nROM SHA256: " + pin + "\nEngine SHA256: " + sha + "\nFixed guest diagnostics including DLL lifecycle, simulated TLS, CPU exception recovery and fixed module reference accounting only; no operating system, disk or network attached."
                    else "PLAYFORGE_ANDROID_QEMU_TCI_MODES_FAILED: exit=" + child.exitValue() + " output=" + report
                }
            }
        } catch (error: Exception) {
            "PLAYFORGE_ANDROID_QEMU_TCI_MODES_FAILED: " + (error.message ?: error.javaClass.simpleName)
        } finally {
            process?.destroyForcibly()
            romFile?.delete()
            workspace?.delete()
        }
    }

    private fun nativeWineLoaderVersionProbe(): String {
        var process: Process? = null
        var workspace: File? = null
        return try {
            val executable = File(applicationInfo.nativeLibraryDir, "libplayforge_native_wine.so")
            check(executable.isFile && executable.canonicalPath == executable.absolutePath) { "Packaged native WineServer absent or redirected" }
            check(executable.length() in 1L..16777216L) { "Native Wine loader size invalid" }
            val digest = MessageDigest.getInstance("SHA-256")
            executable.inputStream().use { input ->
                val buffer = ByteArray(65536)
                while (true) {
                    val count = input.read(buffer)
                    if (count < 0) break
                    digest.update(buffer, 0, count)
                }
            }
            val sha = digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
            check(sha == "960a3f05495200e41ccf8945604ede697761c8a9221838e8f3370e21f331dd42") { "Native Wine loader SHA256 mismatch" }
            val ntdll = File(applicationInfo.nativeLibraryDir, "libplayforge_native_ntdll.so")
            check(ntdll.isFile && ntdll.canonicalPath == ntdll.absolutePath && ntdll.length() == 2893808L) { "Native ntdll absent or invalid" }
            val ntdllDigest = MessageDigest.getInstance("SHA-256")
            ntdll.inputStream().use { input ->
                val buffer = ByteArray(65536)
                while (true) {
                    val count = input.read(buffer)
                    if (count < 0) break
                    ntdllDigest.update(buffer, 0, count)
                }
            }
            val ntdllSha = ntdllDigest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
            check(ntdllSha == "3c9c535127ca2369503a9ca2e0142afd6c3461d652d70e5de87c77b9fff8cd56") { "Native ntdll SHA256 mismatch" }
            val dir = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "native-wine-loader-version-").toFile()
            workspace = dir
            val builder = ProcessBuilder(executable.absolutePath, "--version")
                .directory(dir).redirectErrorStream(true)
            val env = builder.environment()
            env.clear()
            env["PATH"] = "/system/bin"
            env["HOME"] = dir.absolutePath
            env["TMPDIR"] = dir.absolutePath
            val child = builder.start()
            process = child
            child.outputStream.close()
            val output = java.io.ByteArrayOutputStream()
            val tooLarge = java.util.concurrent.atomic.AtomicBoolean(false)
            val readFailed = java.util.concurrent.atomic.AtomicBoolean(false)
            val reader = Thread {
                try {
                    child.inputStream.use { input ->
                        val buf = ByteArray(1024)
                        while (true) {
                            val n = input.read(buf)
                            if (n < 0) break
                            if (output.size() + n > 8192) {
                                tooLarge.set(true)
                                child.destroyForcibly()
                                break
                            }
                            output.write(buf, 0, n)
                        }
                    }
                } catch (_: Exception) { readFailed.set(true) }
            }
            reader.isDaemon = true
            reader.start()
            if (!child.waitFor(3, TimeUnit.SECONDS)) {
                child.destroyForcibly()
                reader.join(1000)
                "PLAYFORGE_ANDROID_NATIVE_WINE_VERSION_TIMEOUT"
            } else {
                reader.join(1000)
                if (reader.isAlive || tooLarge.get() || readFailed.get()) {
                    "PLAYFORGE_ANDROID_NATIVE_WINE_VERSION_FAILED: incomplete or excessive output"
                } else {
                    val version = output.toString("UTF-8").trim()
                    if (child.exitValue() == 0 && version.equals("wine-11.0", ignoreCase = true))
                        "PLAYFORGE_ANDROID_NATIVE_WINE_VERSION_OK: " + version + "\nLoader SHA256: " + sha + "\nntdll SHA256: " + ntdllSha
                    else "PLAYFORGE_ANDROID_NATIVE_WINE_VERSION_FAILED: exit=" + child.exitValue() + " output=" + version
                }
            }
        } catch (error: Exception) {
            "PLAYFORGE_ANDROID_NATIVE_WINE_VERSION_FAILED: " + (error.message ?: error.javaClass.simpleName)
        } finally {
            process?.destroyForcibly()
            // The directory is intentionally not recursively deleted or reused.
            workspace?.delete()
        }
    }

    private fun nativeWineServerVersionProbe(): String {
        var process: Process? = null
        var workspace: File? = null
        return try {
            val executable = File(applicationInfo.nativeLibraryDir, "libplayforge_native_wineserver.so")
            check(executable.isFile && executable.canonicalPath == executable.absolutePath) { "Packaged native WineServer absent or redirected" }
            check(executable.length() in 1L..16777216L) { "Native WineServer size invalid" }
            val digest = MessageDigest.getInstance("SHA-256")
            executable.inputStream().use { input ->
                val buffer = ByteArray(65536)
                while (true) {
                    val count = input.read(buffer)
                    if (count < 0) break
                    digest.update(buffer, 0, count)
                }
            }
            val sha = digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
            check(sha == "dc0c55d60f867edd24766cf5c4c7b7f368a61118a356875d05ce9532e23e02d7") { "Native WineServer SHA256 mismatch" }
            val dir = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "native-wine-server-version-").toFile()
            workspace = dir
            val builder = ProcessBuilder(executable.absolutePath, "--version")
                .directory(dir).redirectErrorStream(true)
            val env = builder.environment()
            env.clear()
            env["PATH"] = "/system/bin"
            env["HOME"] = dir.absolutePath
            env["TMPDIR"] = dir.absolutePath
            val child = builder.start()
            process = child
            child.outputStream.close()
            val output = java.io.ByteArrayOutputStream()
            val tooLarge = java.util.concurrent.atomic.AtomicBoolean(false)
            val readFailed = java.util.concurrent.atomic.AtomicBoolean(false)
            val reader = Thread {
                try {
                    child.inputStream.use { input ->
                        val buf = ByteArray(1024)
                        while (true) {
                            val n = input.read(buf)
                            if (n < 0) break
                            if (output.size() + n > 8192) {
                                tooLarge.set(true)
                                child.destroyForcibly()
                                break
                            }
                            output.write(buf, 0, n)
                        }
                    }
                } catch (_: Exception) { readFailed.set(true) }
            }
            reader.isDaemon = true
            reader.start()
            if (!child.waitFor(3, TimeUnit.SECONDS)) {
                child.destroyForcibly()
                reader.join(1000)
                "PLAYFORGE_ANDROID_NATIVE_WINESERVER_VERSION_TIMEOUT"
            } else {
                reader.join(1000)
                if (reader.isAlive || tooLarge.get() || readFailed.get()) {
                    "PLAYFORGE_ANDROID_NATIVE_WINESERVER_VERSION_FAILED: incomplete or excessive output"
                } else {
                    val version = output.toString("UTF-8").trim()
                    if (child.exitValue() == 0 && version.equals("Wine 11.0", ignoreCase = true))
                        "PLAYFORGE_ANDROID_NATIVE_WINESERVER_VERSION_OK: " + version + "\nSHA256: " + sha
                    else "PLAYFORGE_ANDROID_NATIVE_WINESERVER_VERSION_FAILED: exit=" + child.exitValue() + " output=" + version
                }
            }
        } catch (error: Exception) {
            "PLAYFORGE_ANDROID_NATIVE_WINESERVER_VERSION_FAILED: " + (error.message ?: error.javaClass.simpleName)
        } finally {
            process?.destroyForcibly()
            // The directory is intentionally not recursively deleted or reused.
            workspace?.delete()
        }
    }

    private fun box64VersionProbe(): String {
        var process: Process? = null
        var workspace: File? = null
        return try {
            val executable = File(applicationInfo.nativeLibraryDir, "libbox64.so")
            check(executable.isFile && executable.canonicalPath == executable.absolutePath) { "Packaged Box64 absent or redirected" }
            check(executable.length() == 27513208L) { "Box64 size mismatch" }
            val digest = MessageDigest.getInstance("SHA-256")
            executable.inputStream().use { input ->
                val buffer = ByteArray(65536)
                while (true) {
                    val count = input.read(buffer)
                    if (count < 0) break
                    digest.update(buffer, 0, count)
                }
            }
            val sha = digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
            check(sha == "4ee6cb1356c038002e79f13760243ec6ed9c8d223a7ee2d5a908c80de853a46c") { "Box64 SHA256 mismatch" }
            val dir = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "box64-version-").toFile()
            workspace = dir
            val builder = ProcessBuilder(executable.absolutePath, "--version")
                .directory(dir).redirectErrorStream(true)
            val env = builder.environment()
            env.keys.filter { it.startsWith("BOX64_") || it.startsWith("LD_") }.toList().forEach { env.remove(it) }
            env["HOME"] = dir.absolutePath
            env["TMPDIR"] = dir.absolutePath
            val child = builder.start()
            process = child
            child.outputStream.close()
            val output = java.io.ByteArrayOutputStream()
            val tooLarge = java.util.concurrent.atomic.AtomicBoolean(false)
            val readFailed = java.util.concurrent.atomic.AtomicBoolean(false)
            val reader = Thread {
                try {
                    child.inputStream.use { input ->
                        val buf = ByteArray(1024)
                        while (true) {
                            val n = input.read(buf)
                            if (n < 0) break
                            if (output.size() + n > 8192) {
                                tooLarge.set(true)
                                child.destroyForcibly()
                                break
                            }
                            output.write(buf, 0, n)
                        }
                    }
                } catch (_: Exception) { readFailed.set(true) }
            }
            reader.isDaemon = true
            reader.start()
            if (!child.waitFor(3, TimeUnit.SECONDS)) {
                child.destroyForcibly()
                reader.join(1000)
                "PLAYFORGE_BOX64_VERSION_TIMEOUT"
            } else {
                reader.join(1000)
                if (reader.isAlive || tooLarge.get() || readFailed.get()) {
                    "PLAYFORGE_BOX64_VERSION_FAILED: incomplete or excessive output"
                } else {
                    val version = output.toString("UTF-8").trim()
                    if (child.exitValue() == 0 && version.contains("box64", ignoreCase = true))
                        "PLAYFORGE_BOX64_VERSION_OK: " + version + "\nSHA256: " + sha
                    else "PLAYFORGE_BOX64_VERSION_FAILED: exit=" + child.exitValue() + " output=" + version
                }
            }
        } catch (error: Exception) {
            "PLAYFORGE_BOX64_VERSION_FAILED: " + (error.message ?: error.javaClass.simpleName)
        } finally {
            process?.destroyForcibly()
            // The directory is intentionally not recursively deleted or reused.
            workspace?.delete()
        }
    }

    private val channelName = "com.playforge/runtime"
    private val box64Url = "https://github.com/sameerwade99-beep/PlayForge-Runtimes/releases/download/box64-android-50da984f1/playforge-box64-android-arm64.zip"
    private val box64Sha256 = "26046d8757de761a00b40d8d176ec38a7cf5b6a22faf8592b657171964de1976"

    // Bounded, app-private diagnostic journal. No background polling, uploads or runtime launches.
    private val diagnosticJournalLock = Any()
    private fun diagnosticCheckpoint(stage: String) {
        try {
            val memory = android.app.ActivityManager.MemoryInfo()
            getSystemService(android.app.ActivityManager::class.java).getMemoryInfo(memory)
            val heap = Runtime.getRuntime()
            val entry = "time=" + java.util.Date() +
                " pid=" + android.os.Process.myPid() + " stage=" + stage +
                " availableMiB=" + (memory.availMem / 1048576) +
                " lowMemory=" + memory.lowMemory +
                " heapUsedMiB=" + ((heap.totalMemory() - heap.freeMemory()) / 1048576)
            synchronized(diagnosticJournalLock) {
                val prefs = getSharedPreferences("playforge_diagnostic_journal", MODE_PRIVATE)
                val prior = prefs.getString("entries", "").orEmpty().lineSequence().filter { it.isNotBlank() }.toList()
                // Commit each small checkpoint so an abrupt process exit may leave a useful last record.
                prefs.edit().putString("entries", (prior + entry).takeLast(24).joinToString("\n")).commit()
            }
        } catch (_: Exception) {
            // Diagnostics must never interrupt normal app operation.
        }
    }

    private fun diagnosticJournal(): List<String> = synchronized(diagnosticJournalLock) {
        getSharedPreferences("playforge_diagnostic_journal", MODE_PRIVATE)
            .getString("entries", "").orEmpty().lineSequence().filter { it.isNotBlank() }.take(24).toList()
    }

    private val linuxBootLock = Any()
    private var linuxBootForeground = false
    private var linuxBootProcess: Process? = null

    override fun onStart() {
        super.onStart()
        synchronized(linuxBootLock) { linuxBootForeground = true }
        diagnosticCheckpoint("activity_start")
    }

    override fun onStop() {
        synchronized(linuxBootLock) {
            linuxBootForeground = false
            linuxBootProcess?.destroyForcibly()
        }
        diagnosticCheckpoint("activity_stop")
        super.onStop()
    }

    // Explicit, in-app graphics baseline: system EGL/GLES only, no guest or external driver.
    @Synchronized
    private fun testAndroidGraphics(): Map<String, Any> {
        val report = mutableListOf("ANDROID GRAPHICS BASELINE — no guest execution")
        val features = packageManager.systemAvailableFeatures
        val vk = features.firstOrNull { it.name == "android.hardware.vulkan.version" }?.version
        val level = features.firstOrNull { it.name == "android.hardware.vulkan.level" }?.version
        report.add("Vulkan advertised version: " + (vk?.let { "${it ushr 22}.${(it ushr 12) and 1023}.${it and 4095}" } ?: "not advertised"))
        report.add("Vulkan advertised level: " + (level?.toString() ?: "not advertised"))
        report.add("Vulkan device execution, DXVK and X11 are not tested here.")
        val display = android.opengl.EGL14.eglGetDisplay(android.opengl.EGL14.EGL_DEFAULT_DISPLAY)
        var context = android.opengl.EGL14.EGL_NO_CONTEXT
        var surface = android.opengl.EGL14.EGL_NO_SURFACE
        var initialized = false
        var passed = false
        try {
            check(display != android.opengl.EGL14.EGL_NO_DISPLAY) { "No EGL display" }
            val version = IntArray(2)
            check(android.opengl.EGL14.eglInitialize(display, version, 0, version, 1)) { "EGL initialization failed" }
            initialized = true
            report.add("EGL version: ${version[0]}.${version[1]}")
            val attributes = intArrayOf(
                android.opengl.EGL14.EGL_SURFACE_TYPE, android.opengl.EGL14.EGL_PBUFFER_BIT,
                android.opengl.EGL14.EGL_RENDERABLE_TYPE, android.opengl.EGL14.EGL_OPENGL_ES2_BIT,
                android.opengl.EGL14.EGL_RED_SIZE, 8, android.opengl.EGL14.EGL_GREEN_SIZE, 8,
                android.opengl.EGL14.EGL_BLUE_SIZE, 8, android.opengl.EGL14.EGL_ALPHA_SIZE, 8,
                android.opengl.EGL14.EGL_NONE)
            val configs = arrayOfNulls<android.opengl.EGLConfig>(1)
            val count = IntArray(1)
            check(android.opengl.EGL14.eglChooseConfig(display, attributes, 0, configs, 0, 1, count, 0) && count[0] > 0) { "No RGBA8 pbuffer config" }
            val config = checkNotNull(configs[0])
            context = android.opengl.EGL14.eglCreateContext(display, config, android.opengl.EGL14.EGL_NO_CONTEXT,
                intArrayOf(android.opengl.EGL14.EGL_CONTEXT_CLIENT_VERSION, 2, android.opengl.EGL14.EGL_NONE), 0)
            check(context != android.opengl.EGL14.EGL_NO_CONTEXT) { "GLES context failed" }
            surface = android.opengl.EGL14.eglCreatePbufferSurface(display, config,
                intArrayOf(android.opengl.EGL14.EGL_WIDTH, 16, android.opengl.EGL14.EGL_HEIGHT, 16, android.opengl.EGL14.EGL_NONE), 0)
            check(surface != android.opengl.EGL14.EGL_NO_SURFACE) { "Pbuffer creation failed" }
            check(android.opengl.EGL14.eglMakeCurrent(display, surface, surface, context)) { "EGL make-current failed" }
            report.add("GL vendor: " + android.opengl.GLES20.glGetString(android.opengl.GLES20.GL_VENDOR))
            report.add("GL renderer: " + android.opengl.GLES20.glGetString(android.opengl.GLES20.GL_RENDERER))
            report.add("GL version: " + android.opengl.GLES20.glGetString(android.opengl.GLES20.GL_VERSION))
            android.opengl.GLES20.glViewport(0, 0, 16, 16)
            android.opengl.GLES20.glClearColor(1f, 0f, 0f, 1f)
            android.opengl.GLES20.glClear(android.opengl.GLES20.GL_COLOR_BUFFER_BIT)
            val pixel = java.nio.ByteBuffer.allocateDirect(4)
            android.opengl.GLES20.glReadPixels(8, 8, 1, 1, android.opengl.GLES20.GL_RGBA, android.opengl.GLES20.GL_UNSIGNED_BYTE, pixel)
            check(android.opengl.GLES20.glGetError() == android.opengl.GLES20.GL_NO_ERROR) { "GLES error" }
            val rgba = (0..3).map { pixel.get(it).toInt() and 255 }
            report.add("Pixel RGBA: " + rgba.joinToString(","))
            check(rgba[0] >= 250 && rgba[1] <= 5 && rgba[2] <= 5 && rgba[3] >= 250) { "Pixel mismatch" }
            passed = true
            report.add("PLAYFORGE_ANDROID_GLES_OK")
        } catch (error: Exception) {
            report.add("PLAYFORGE_ANDROID_GLES_FAILED: " + error.message)
        } finally {
            if (initialized) {
                android.opengl.EGL14.eglMakeCurrent(display, android.opengl.EGL14.EGL_NO_SURFACE, android.opengl.EGL14.EGL_NO_SURFACE, android.opengl.EGL14.EGL_NO_CONTEXT)
                if (surface != android.opengl.EGL14.EGL_NO_SURFACE) android.opengl.EGL14.eglDestroySurface(display, surface)
                if (context != android.opengl.EGL14.EGL_NO_CONTEXT) android.opengl.EGL14.eglDestroyContext(display, context)
                // Flutter shares the process EGL display; do not terminate its display.
                android.opengl.EGL14.eglReleaseThread()
            }
        }
        return mapOf("status" to if (passed) "success" else "failed", "message" to report.joinToString("\n"))
    }

    // Explicit fixed-function Vulkan probe in a dedicated child, not a guest runtime.
    @Synchronized
    private fun testAndroidVulkan(): Map<String, Any> {
        val header = "ANDROID VULKAN BASELINE — no guest execution"
        var child: Process? = null
        var log: File? = null
        return try {
            val executable = File(applicationInfo.nativeLibraryDir, "libplayforge_vulkan_probe.so")
            check(executable.isFile) { "Vulkan probe not packaged for this ABI" }
            val output = File.createTempFile("vulkan-probe-", ".log", cacheDir)
            log = output
            val builder = ProcessBuilder(executable.absolutePath).redirectErrorStream(true).redirectOutput(output)
            builder.environment().remove("LD_LIBRARY_PATH")
            val process = builder.start()
            child = process
            val completed = process.waitFor(20, TimeUnit.SECONDS)
            if (!completed) process.destroyForcibly()
            val code = if (completed) process.exitValue() else -1
            val report = output.inputStream().use { input ->
                val bytes = ByteArray(16384)
                val count = input.read(bytes)
                if (count > 0) String(bytes, 0, count, Charsets.UTF_8) else ""
            }
            val ok = completed && code == 0 &&
                report.lineSequence().any { it.trim() == "PLAYFORGE_ANDROID_VULKAN_OK" } &&
                report.lineSequence().any { it.trim() == "PLAYFORGE_VULKAN_TRIANGLE_OK" }
            mapOf("status" to if (ok) "success" else "failed",
                "message" to (if (report.startsWith(header)) report else header + "\n" + report) +
                    "\nExit: " + code + if (completed) "" else " (deadline exceeded)")
        } catch (error: Exception) {
            mapOf("status" to "failed", "message" to header + "\n" + error.javaClass.simpleName + ": " + error.message)
        } finally {
            if (child?.isAlive == true) child?.destroyForcibly()
            log?.delete()
        }
    }

    // Static presence inventory only: never execute or load any guest library.
    private fun reviewWineLibraries(): Map<String, Any> {
        val lines = mutableListOf("WINE LIBRARY INVENTORY — no guest execution")
        lines.add("Presence is not proof of ABI compatibility or successful dynamic loading.")
        val base = filesDir.canonicalFile
        val groups = listOf(
            Triple("Linux ARM64", "runtimes/linux-host/rootfs-arm64", "usr/lib/aarch64-linux-gnu"),
            Triple("Wine AMD64", "runtimes/wine/rootfs-bookworm-4", "usr/lib/x86_64-linux-gnu"),
            Triple("X11 ARM64", "runtimes/x11/rootfs-arm64", "usr/lib/aarch64-linux-gnu")
        )
        val libraries = listOf("libcups.so.2", "libgstreamer-1.0.so.0", "libgstvideo-1.0.so.0",
            "libgstaudio-1.0.so.0", "libgstbase-1.0.so.0", "libgsttag-1.0.so.0",
            "libglib-2.0.so.0", "libgobject-2.0.so.0", "libgmodule-2.0.so.0",
            "libasound.so.2", "libpulse.so.0", "libvulkan.so.1", "libGL.so.1",
            "libX11.so.6", "libXext.so.6", "libxcb.so.1")
        for ((label, root, dir) in groups) {
            val directory = File(base, "$root/$dir")
            lines.add(label + " — " + dir)
            if (directory.canonicalPath != directory.absolutePath || !directory.isDirectory) {
                lines.add("Directory missing or redirected; skipped")
                continue
            }
            for (name in libraries) {
                val path = File(directory, name).toPath()
                val status = when {
                    java.nio.file.Files.isSymbolicLink(path) -> "SYMLINK (target not followed)"
                    java.nio.file.Files.isRegularFile(path, java.nio.file.LinkOption.NOFOLLOW_LINKS) -> "FILE"
                    else -> "NOT FOUND in this directory"
                }
                lines.add("  $name: $status")
            }
        }
        lines.add("Wine 8.0 remains unchanged. X11 guest execution remains suspended.")
        return mapOf("status" to "inventory", "message" to lines.joinToString("\n"))
    }

    // Wine 11 is a quarantined candidate; only the outer ZIP may be staged, never executed.
    private val wineCandidateBytes = 596067627L
    private val wineCandidateSha = "e4291feeea52dc3a6f34d6dc7aa7b978045947ba085f76bb27d0930502a5854f"
    private val wineCandidatePage = "https://github.com/sameerwade99-beep/PlayForge-Runtimes/actions/runs/47444051858/artifacts/15899097266"
    private val wineCandidateRequest = 7211
    private val wineSupplementRequest = 7212
    private val nativePrefixDataRequest = 7213
    private val linuxGuestReviewRequest = 7214
    private val vmWineReviewRequest = 7215
    private fun importWineSupplement(uri: android.net.Uri): Map<String, Any> {
        val dir = wineCandidateDirectory()
        val pending = java.nio.file.Files.createTempFile(dir.toPath(), "supplement-", ".zip").toFile()
        try {
            var bytes = 0L
            val input = contentResolver.openInputStream(uri) ?: error("Cannot open supplement")
            input.use { source ->
                pending.outputStream().use { out ->
                    val buffer = ByteArray(65536)
                    while (true) {
                        val n = source.read(buffer)
                        if (n < 0) break
                        bytes += n
                        check(bytes <= 13849088L) { "Supplement ZIP too large" }
                        out.write(buffer, 0, n)
                    }
                }
            }
            val arch = when (bytes) {
                12672133L -> "arm64"
                13849088L -> "amd64"
                else -> error("Unrecognized supplement ZIP size")
            }
            val sha = if (arch == "arm64") "ce9bb1287f889b05dcbbfb376b596dc2145682d80776211718e6310832646d55"
                else "d2b3a6053d5edeb1ac66108830336ed438b0296b46092b772cdedc93849b437e"
            val report = NestedWineReview.stageSupplement(pending, File(dir, "base-supplement-$arch"), arch, bytes, sha, 52)
            return mapOf("status" to "supplement_verified", "message" to report)
        } finally {
            java.nio.file.Files.deleteIfExists(pending.toPath())
        }
    }
    private var wineCandidatePicker: MethodChannel.Result? = null
    private val wineCandidateBusy = java.util.concurrent.atomic.AtomicBoolean(false)

    private fun stageNativePrefixData(): String {
        val archive = nativePrefixDataFile()
        verifyNativePrefixData(archive)
        val pins = linkedMapOf<String, NativePrefixStaging.Pin>()
        java.util.zip.ZipFile(archive).use { zip ->
            val manifest = zip.getEntry("manifest.jsonl") ?: error("Manifest missing")
            check(manifest.size in 1L..1048576L)
            zip.getInputStream(manifest).bufferedReader(Charsets.UTF_8).useLines { lines ->
                lines.forEach { line ->
                    val row = org.json.JSONObject(line)
                    val name = row.getString("path")
                    check(pins.size < 841)
                    check(pins.put(name, NativePrefixStaging.Pin(row.getLong("bytes"), row.getString("sha256"))) == null)
                }
            }
        }
        check(pins.size == 841)
        val dest = File(archive.parentFile!!, "verified-inert-layout")
        val created = NativePrefixStaging.stage(archive, dest, pins)
        return "WINE 11 NATIVE PREFIX STAGING — inert data only\n" +
            "PLAYFORGE_ANDROID_NATIVE_PREFIX_STAGE_OK\n" +
            "New layout created: " + created + "\nRegular files verified: " + pins.size +
            "\nARM64 PE files: 754\nVerified bytes: 1052255674" +
            "\nNo links created, no executable files enabled, no guest execution. Not an initialized Windows prefix."
    }

    // Exact GitHub research artifact, stored inertly. No unpacking or execution.
    private val linuxGuestReviewSha = "435bbf3e05d5d7f48a38b0e7bfb084816d5679afbd67f718d7d039ce828792a9"
    private val linuxGuestReviewBytes = 15353818L

    private fun linuxGuestPins(): Map<String, String> = mapOf(
            "guest/bzImage" to "83c9ad01c3198d234cdf451e416bb10f969c369b04855be1b5bcf9133b0c13cd",
            "guest/initramfs.cpio.gz" to "bc6ff688c2c39364b3cdf2b19fc9f29559ae20cb0fcf2dd4126fa76664dbc537",
            "firmware/bios-256k.bin" to "ae6f6aa973aaccc143f57aa960fb035fd9de4daee4ad0cd713322f8c259e7650",
            "firmware/linuxboot.bin" to "1ecfb26c19da9dc00cdec0d0d738db69aeea4f1231c0c0ffc483ff69b3cda6ce",
            "firmware/linuxboot_dma.bin" to "9c49e255340c78fc12e54ed043462bca02fb7fca29b7cfab62ff88a5344b6950")

    private fun verifyLinuxGuestReview(file: File): String {
        check(file.isFile) { "PF456_LINUX_ARCHIVE_MISSING: reviewed ZIP is not a regular file" }
        check(file.canonicalPath == file.absolutePath) { "PF456_LINUX_ARCHIVE_PATH_REJECTED: reviewed ZIP path redirected" }
        check(file.length() == linuxGuestReviewBytes) { "PF456_LINUX_ARCHIVE_SIZE_MISMATCH: expected " + linuxGuestReviewBytes + ", got " + file.length() }
        check(file.inputStream().use { candidateComponentHash(it, linuxGuestReviewBytes) } == linuxGuestReviewSha) { "PF456_LINUX_ARCHIVE_SHA256_MISMATCH: original reviewed ZIP required" }
        val pins = linuxGuestPins()
        java.util.zip.ZipFile(file).use { zip ->
            for ((name, sha) in pins) {
                val entry = zip.getEntry(name) ?: error("Missing pinned member: " + name)
                check(!entry.isDirectory && entry.size in 1L..33554432L)
                check(zip.getInputStream(entry).use { candidateComponentHash(it, entry.size) } == sha) { "Guest member mismatch: " + name }
            }
        }
        return "LINUX GUEST REVIEW — archive only\nPLAYFORGE_ANDROID_LINUX_GUEST_ARCHIVE_OK\n" +
            "Archive SHA256: " + linuxGuestReviewSha + "\nVerified guest and firmware files: 5\n" +
            "Research artifact only. No extraction, execution, Android boot or license approval."
    }

    private fun linuxGuestReviewFile(): File {
        val dir = File(filesDir.canonicalFile, "linux-guest-review")
        check(dir.canonicalPath == dir.absolutePath && (dir.isDirectory || dir.mkdir()))
        return File(dir, "android-linux-guest-review.zip")
    }

    private fun importLinuxGuestReview(uri: android.net.Uri): Map<String, Any> {
        val dest = linuxGuestReviewFile()
        if (dest.exists()) {
            val report = try {
                verifyLinuxGuestReview(dest)
            } catch (failure: Exception) {
                throw IllegalStateException(
                    "PF456_LINUX_RETAINED_ARCHIVE_REJECTED: " +
                        (failure.message ?: failure.javaClass.simpleName) +
                        "; retained archive unchanged; verified recovery required", failure)
            }
            return mapOf("status" to "linux_guest_review", "message" to report)
        }
        val temp = File.createTempFile("linux-review-", ".partial", dest.parentFile!!)
        try {
            val input = contentResolver.openInputStream(uri) ?: error("Cannot open reviewed archive")
            input.use { stream ->
                temp.outputStream().use { out ->
                    val buffer = ByteArray(65536)
                    var total = 0L
                    while (true) {
                        val n = stream.read(buffer)
                        if (n < 0) break
                        total += n
                        check(total <= linuxGuestReviewBytes) { "Archive too large" }
                        out.write(buffer, 0, n)
                    }
                    check(total == linuxGuestReviewBytes) { "PF456_LINUX_IMPORT_LENGTH_MISMATCH: expected " + linuxGuestReviewBytes + ", got " + total }
                    out.fd.sync()
                }
            }
            val report = verifyLinuxGuestReview(temp)
            check(!dest.exists() && temp.renameTo(dest))
            return mapOf("status" to "linux_guest_review", "message" to report)
        } finally {
            if (temp.exists()) temp.delete()
        }
    }

    // Inert private data only. Never interpret archive paths, use fixed member names.
    private fun verifyLinuxGuestStage(root: File): Long {
        check(root.isDirectory && root.canonicalPath == root.absolutePath) { "PF456_LINUX_STAGE_ROOT_REJECTED: missing or redirected" }
        val pins = linuxGuestPins()
        check(root.list()?.toSet() == setOf("guest", "firmware")) { "PF456_LINUX_STAGE_LAYOUT_MISMATCH" }
        for (name in listOf("guest", "firmware")) {
            val dir = File(root, name)
            check(dir.isDirectory && dir.canonicalPath == dir.absolutePath) { "PF456_LINUX_STAGE_DIRECTORY_REJECTED: " + name }
            check(dir.list()?.toSet() == pins.keys.filter { it.startsWith(name + "/") }.map { it.substringAfter("/") }.toSet()) { "PF456_LINUX_STAGE_MEMBERS_MISMATCH: " + name }
        }
        var total = 0L
        for ((name, sha) in pins) {
            val file = File(root, name)
            check(file.isFile && file.canonicalPath == file.absolutePath && file.length() in 1L..33554432L) { "PF456_LINUX_STAGE_MEMBER_REJECTED: " + name }
            check(!file.canExecute()) { "Staged member must remain non-executable: " + name }
            check(file.inputStream().use { candidateComponentHash(it, file.length()) } == sha) { "Staged SHA256 mismatch: " + name }
            total += file.length()
            check(total <= 41943040L)
        }
        return total
    }

    private fun stageLinuxGuestReview(): String {
        val archive = linuxGuestReviewFile()
        verifyLinuxGuestReview(archive)
        val parent = archive.parentFile!!
        val dest = File(parent, "verified-inert-linux-v1")
        check(dest.canonicalPath == dest.absolutePath)
        val pins = linuxGuestPins()
        var created = false
        if (!dest.exists()) {
            check(parent.usableSpace >= 67108864L) { "At least 64 MiB free storage required" }
            val tmp = java.nio.file.Files.createTempDirectory(parent.toPath(), "linux-inert-").toFile()
            try {
                check(File(tmp, "guest").mkdir() && File(tmp, "firmware").mkdir())
                java.util.zip.ZipFile(archive).use { zip ->
                    for ((name, sha) in pins) {
                        val member = zip.getEntry(name) ?: error("Missing member: " + name)
                        check(!member.isDirectory && member.size in 1L..33554432L)
                        val file = File(tmp, name)
                        check(file.canonicalPath == file.absolutePath && file.createNewFile())
                        file.outputStream().use { out ->
                            check(zip.getInputStream(member).use { candidateComponentHash(it, member.size, out) } == sha)
                            out.fd.sync()
                        }
                        check(!file.canExecute())
                    }
                }
                verifyLinuxGuestStage(tmp)
                check(!dest.exists() && tmp.renameTo(dest)) { "Cannot retain staged files" }
                created = true
            } finally {
                // Cleanup only this operation's newly created private directory.
                if (tmp.exists()) {
                    for (name in pins.keys) File(tmp, name).delete()
                    File(tmp, "guest").delete()
                    File(tmp, "firmware").delete()
                    tmp.delete()
                }
            }
        }
        val bytes = verifyLinuxGuestStage(dest)
        verifyLinuxGuestReview(archive)
        return "LINUX GUEST STAGING — inert data only\nPLAYFORGE_ANDROID_LINUX_GUEST_STAGE_OK\n" +
            "Verified staged files: " + pins.size + "\nVerified bytes: " + bytes +
            "\nNew layout created: " + created +
            "\nArchive SHA256 unchanged: " + linuxGuestReviewSha +
            "\nNo boot, process execution, permission changes or license approval."
    }

    // Validate the exact local research inputs without executing or changing them.
    private fun auditLinuxGuestReadiness(): String {
        val base = File(filesDir.canonicalFile, "linux-guest-review")
        check(base.isDirectory && base.canonicalPath == base.absolutePath) { "Linux research directory missing" }
        val archive = File(base, "android-linux-guest-review.zip")
        verifyLinuxGuestReview(archive)
        val root = File(base, "verified-inert-linux-v1")
        val bytes = verifyLinuxGuestStage(root)
        check(bytes == 15731354L) { "Unexpected staged byte count" }
        check(Build.VERSION.SDK_INT >= 34) { "QEMU 11.1.4 requires Android 14 (API 34) or newer" }
        val executable = File(applicationInfo.nativeLibraryDir, "libplayforge_qemu_tci.so")
        check(executable.isFile && executable.canonicalPath == executable.absolutePath && executable.length() == 67391712L)
        val sha = executable.inputStream().use { candidateComponentHash(it, 67391712L) }
        check(sha == "c1d3477fb5e095aba0c8717e9c16084a7867f534805ded4af4604323a9e1ac26") { "Reviewed QEMU SHA256 mismatch" }
        val header = ByteArray(1024)
        java.io.DataInputStream(File(root, "guest/bzImage").inputStream()).use { it.readFully(header) }
        check((header[0x1fe].toInt() and 255) == 0x55 && (header[0x1ff].toInt() and 255) == 0xaa)
        check(String(header, 0x202, 4, Charsets.US_ASCII) == "HdrS") { "Linux boot protocol signature missing" }
        val protocol = (header[0x206].toInt() and 255) or ((header[0x207].toInt() and 255) shl 8)
        check(protocol >= 0x20c)
        check((header[0x236].toInt() and 1) == 1) { "Kernel does not declare 64-bit support" }
        java.io.DataInputStream(File(root, "guest/initramfs.cpio.gz").inputStream()).use {
            check(it.readUnsignedByte() == 0x1f && it.readUnsignedByte() == 0x8b)
        }
        check(File(root, "firmware/bios-256k.bin").length() == 262144L)
        val manager = getSystemService(android.app.ActivityManager::class.java)
        val memory = android.app.ActivityManager.MemoryInfo()
        manager.getMemoryInfo(memory)
        val hostAbi = Build.SUPPORTED_ABIS.contains("arm64-v8a")
        val memoryEnough = !memory.lowMemory && memory.availMem >= 1073741824L
        val storageEnough = cacheDir.usableSpace >= 67108864L
        val resources = hostAbi && memoryEnough && storageEnough
        return "LINUX GUEST READINESS — read only\n" +
            "PLAYFORGE_ANDROID_LINUX_GUEST_INPUTS_OK\n" +
            "Verified staged files: 5\nVerified bytes: " + bytes +
            "\nEngine SHA256: " + sha +
            "\nLinux boot protocol: 0x" + protocol.toString(16) +
            "\n64-bit kernel flag: present\nInitramfs gzip signature: valid\nBIOS bytes: 262144" +
            "\nHost ARM64: " + hostAbi +
            "\nHost available RAM MiB: " + memory.availMem / 1048576L +
            "\nHost low memory: " + memory.lowMemory +
            "\nCache free MiB: " + cacheDir.usableSpace / 1048576L +
            "\n" + (if (resources) "PLAYFORGE_ANDROID_LINUX_GUEST_RESOURCES_OK" else "PLAYFORGE_ANDROID_LINUX_GUEST_RESOURCES_INSUFFICIENT") +
            "\nBoot authorization: NOT GRANTED\nNo process started by this audit. A separate explicit fixed boot diagnostic is required. Android guest boot and redistribution license review remain unverified."
    }

    private val nativePrefixDataSha = "67ea92a3d56351bf72110adf8cd06033c012d6cd31ed534f58eba9cd80656e9d"
    private val nativePrefixDataMax = 200L * 1024L * 1024L

    private fun nativePrefixDataFile(): File {
        val dir = File(filesDir.canonicalFile, "wine11-native-prefix-data")
        check(dir.canonicalPath == dir.absolutePath && (dir.isDirectory || dir.mkdir())) { "Native data directory invalid" }
        return File(dir, "wine11-android-arm64-prefix-data.zip")
    }

    private fun verifyNativePrefixData(file: File): String {
        check(file.isFile && file.canonicalPath == file.absolutePath && file.length() in 1L..nativePrefixDataMax) { "Archive missing or invalid" }
        check(file.inputStream().use { candidateComponentHash(it, file.length()) } == nativePrefixDataSha) { "Native prefix archive SHA256 mismatch" }
        val rows = linkedMapOf<String, Pair<Long, String>>()
        var bytes = 0L
        var peCount = 0
        java.util.zip.ZipFile(file).use { zip ->
            val manifest = zip.getEntry("manifest.jsonl") ?: error("Manifest missing")
            check(manifest.size in 1L..1048576L)
            zip.getInputStream(manifest).bufferedReader(Charsets.UTF_8).useLines { lines ->
                lines.forEach { line ->
                    check(rows.size < 841)
                    val row = org.json.JSONObject(line)
                    val name = row.getString("path")
                    val size = row.getLong("bytes")
                    val sha = row.getString("sha256")
                    check(name.length <= 512 && (name.startsWith("aarch64-windows/") || name.startsWith("share/wine/")) &&
                        !name.contains('\\') && !name.contains(':') &&
                        name.split('/').all { it.isNotEmpty() && it != "." && it != ".." })
                    check(size in 0L..536870912L && sha.matches(Regex("[0-9a-f]{64}")))
                    check(rows.put(name, size to sha) == null)
                    bytes += size
                    check(bytes <= 1052255674L)
                    if (name.startsWith("aarch64-windows/")) peCount++
                }
            }
            check(rows.size == 841 && bytes == 1052255674L && peCount == 754)
            check(rows.keys.containsAll(listOf("aarch64-windows/ntdll.dll", "aarch64-windows/kernel32.dll", "aarch64-windows/kernelbase.dll", "aarch64-windows/wineboot.exe", "aarch64-windows/cmd.exe", "share/wine/wine.inf")))
            val seen = hashSetOf<String>()
            val entries = zip.entries()
            while (entries.hasMoreElements()) {
                val e = entries.nextElement()
                check(!e.isDirectory && seen.add(e.name))
                if (e.name == "manifest.jsonl" || e.name == "README.txt") continue
                val pin = rows[e.name] ?: error("Unexpected archive member")
                check(e.size == pin.first)
                check(zip.getInputStream(e).use { candidateComponentHash(it, pin.first) } == pin.second) { "Member SHA256 mismatch: " + e.name }
            }
            check(seen.size == 843 && seen.containsAll(rows.keys) && seen.contains("README.txt") && seen.contains("manifest.jsonl"))
        }
        return "WINE 11 NATIVE PREFIX DATA — inert archive only\n" +
            "PLAYFORGE_ANDROID_NATIVE_PREFIX_DATA_OK\n" +
            "Archive SHA256: " + nativePrefixDataSha + "\n" +
            "Regular files verified: " + rows.size + "\nARM64 PE files: " + peCount + "\nVerified bytes: " + bytes +
            "\nNo files extracted, no links created, no guest execution. Not an initialized Windows prefix."
    }

    private fun importNativePrefixData(uri: android.net.Uri): Map<String, Any> {
        val dest = nativePrefixDataFile()
        if (dest.exists()) return mapOf("status" to "native_prefix_data", "message" to verifyNativePrefixData(dest))
        val temp = File.createTempFile("prefix-data-", ".partial", dest.parentFile!!)
        try {
            val digest = MessageDigest.getInstance("SHA-256")
            var total = 0L
            val input = contentResolver.openInputStream(uri) ?: error("Cannot open archive")
            input.use { stream ->
                temp.outputStream().use { out ->
                    val buffer = ByteArray(1024 * 1024)
                    while (true) {
                        val count = stream.read(buffer)
                        if (count < 0) break
                        total += count
                        check(total <= nativePrefixDataMax) { "Archive exceeds permitted size" }
                        digest.update(buffer, 0, count)
                        out.write(buffer, 0, count)
                    }
                    out.fd.sync()
                }
            }
            check(digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) } == nativePrefixDataSha) { "Native prefix archive SHA256 mismatch" }
            val report = verifyNativePrefixData(temp)
            check(!dest.exists() && temp.renameTo(dest)) { "Cannot retain verified archive" }
            return mapOf("status" to "native_prefix_data", "message" to report)
        } finally {
            if (temp.exists()) temp.delete()
        }
    }

    private fun wineCandidateDirectory(): File {
        val base = filesDir.canonicalFile
        val dir = File(base, "wine11-candidate-quarantine")
        check(dir.canonicalPath == dir.absolutePath) { "Candidate directory redirected" }
        check(dir.isDirectory || dir.mkdir()) { "Cannot create candidate directory" }
        return dir
    }

    private fun verifyWineCandidateFile(file: File): String {
        check(file.isFile && !java.nio.file.Files.isSymbolicLink(file.toPath())) { "Candidate archive missing or redirected" }
        check(file.length() == wineCandidateBytes) { "Candidate size mismatch" }
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buffer = ByteArray(1024 * 1024)
            while (true) {
                val n = input.read(buffer)
                if (n < 0) break
                digest.update(buffer, 0, n)
            }
        }
        val actual = digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
        check(actual == wineCandidateSha) { "Candidate SHA256 mismatch: archive not approved" }
        return actual
    }

    // Extract the outer, pinned ZIP only. Nested tar.gz and Debian packages remain inert.
    private data class WineCandidateComponent(val path: String, val size: Long, val sha: String)

    private fun candidatePathAllowed(path: String): Boolean {
        if (path.length > 240 || path.startsWith("/") || path.contains('\\') || path.contains(':')) return false
        val parts = path.split('/')
        return parts.all { it.isNotEmpty() && it != "." && it != ".." && it.matches(Regex("(?:[A-Za-z0-9._+~@-]|%3[aA])+")) } &&
            ((parts.size == 2 && parts[0] == "wine") ||
             (parts.size in 3..4 && parts[0] == "libraries" && parts[1] in listOf("arm64", "amd64") &&
                (parts.size == 3 || parts[2] == "debs")))
    }

    private fun candidateComponentHash(input: java.io.InputStream, expected: Long, out: java.io.OutputStream? = null): String {
        val digest = MessageDigest.getInstance("SHA-256")
        val buffer = ByteArray(1024 * 1024)
        var total = 0L
        while (true) {
            val n = input.read(buffer)
            if (n < 0) break
            total += n
            check(total <= expected) { "Component exceeds manifest size" }
            digest.update(buffer, 0, n)
            out?.write(buffer, 0, n)
        }
        check(total == expected) { "Component length mismatch" }
        return digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
    }

    private fun stageWineCandidate(): Map<String, Any> {
        val dir = wineCandidateDirectory()
        val archive = File(dir, "wine11-independent-candidate.zip")
        verifyWineCandidateFile(archive)
        val target = File(dir, "verified-components")
        check(target.canonicalPath == target.absolutePath) { "Component directory redirected" }
        val manifestName = "candidate-manifest.json"
        java.util.zip.ZipFile(archive).use { zip ->
            val manifestEntry = checkNotNull(zip.getEntry(manifestName)) { "Candidate manifest missing" }
            check(!manifestEntry.isDirectory && manifestEntry.size in 1L..1048576L) { "Invalid manifest size" }
            val manifestBytes = zip.getInputStream(manifestEntry).use { input ->
                val data = java.io.ByteArrayOutputStream()
                candidateComponentHash(input, manifestEntry.size, data)
                data.toByteArray()
            }
            val json = org.json.JSONObject(String(manifestBytes, Charsets.UTF_8))
            check(json.getString("wine_version") == "11.0" &&
                json.getLong("wine_build_run") == 47436828733L &&
                json.getLong("host_arm64_validation_run") == 47442722494L &&
                json.getString("status") == "candidate_not_android_validated") { "Unexpected candidate identity" }
            val items = json.getJSONArray("components")
            check(items.length() in 1..5000) { "Invalid component count" }
            val components = linkedMapOf<String, WineCandidateComponent>()
            var total = 0L
            for (i in 0 until items.length()) {
                val item = items.getJSONObject(i)
                val path = item.getString("path")
                val size = item.getLong("size")
                val sha = item.getString("sha256")
                check(candidatePathAllowed(path) && size in 0L..700000000L &&
                    sha.matches(Regex("[a-f0-9]{64}")) && !components.containsKey(path)) { "Invalid component record" }
                total += size
                check(total <= 1500000000L) { "Candidate expansion limit exceeded" }
                components[path] = WineCandidateComponent(path, size, sha)
            }
            check(components.containsKey("wine/wine-bookworm.tar.gz")) { "Wine archive missing" }
            val arm = components.keys.count { it.startsWith("libraries/arm64/debs/") && it.endsWith(".deb") }
            val amd = components.keys.count { it.startsWith("libraries/amd64/debs/") && it.endsWith(".deb") }
            check(arm > 0 && amd > 0) { "Library packages missing" }
            val allowedDirectories = components.keys.flatMap { p ->
                val parts = p.split('/')
                (1 until parts.size).map { parts.take(it).joinToString("/") + "/" }
            }.toSet()
            val seen = mutableSetOf<String>()
            val entries = zip.entries()
            while (entries.hasMoreElements()) {
                val entry = entries.nextElement()
                check(seen.add(entry.name) && seen.size <= 6000) { "Duplicate or excessive ZIP entries" }
                if (entry.isDirectory) {
                    check(entry.name in allowedDirectories) { "Unexpected ZIP directory" }
                } else if (entry.name != manifestName) {
                    val component = checkNotNull(components[entry.name]) { "Unlisted ZIP entry" }
                    check(entry.size == component.size) { "ZIP size differs from manifest" }
                }
            }
            check(seen.contains(manifestName) && seen.containsAll(components.keys)) { "Incomplete ZIP" }
            fun validateStored(root: File) {
                check(root.isDirectory && root.canonicalPath == root.absolutePath) { "Invalid component root" }
                val stored = File(root, manifestName)
                check(stored.isFile && stored.canonicalPath == stored.absolutePath &&
                    stored.length() == manifestBytes.size.toLong() && stored.readBytes().contentEquals(manifestBytes)) { "Stored manifest mismatch" }
                for (component in components.values) {
                    val file = File(root, component.path)
                    check(file.isFile && file.canonicalPath == file.absolutePath &&
                        file.length() == component.size) { "Stored component missing or redirected" }
                    val actual = file.inputStream().use { candidateComponentHash(it, component.size) }
                    check(actual == component.sha) { "Stored component SHA256 mismatch: " + component.path }
                }
            }
            if (target.exists()) {
                validateStored(target)
            } else {
                check(dir.usableSpace > total + 128L * 1024 * 1024) { "Insufficient storage for component staging" }
                val stage = java.nio.file.Files.createTempDirectory(dir.toPath(), "components-").toFile()
                try {
                    for (component in components.values) {
                        val file = File(stage, component.path)
                        check(file.canonicalPath == file.absolutePath &&
                            file.canonicalPath.startsWith(stage.canonicalPath + File.separator)) { "Component path escape" }
                        check(file.parentFile?.let { it.isDirectory || it.mkdirs() } == true) { "Cannot create component directory" }
                        check(!file.exists()) { "Component already exists" }
                        val actual = zip.getInputStream(zip.getEntry(component.path)).use { input ->
                            FileOutputStream(file).use { output -> candidateComponentHash(input, component.size, output) }
                        }
                        check(actual == component.sha) { "Component SHA256 mismatch: " + component.path }
                        check(file.setExecutable(false, false)) { "Cannot remove execution permission" }
                    }
                    File(stage, manifestName).writeBytes(manifestBytes)
                    validateStored(stage)
                    check(!target.exists()) { "Component destination exists" }
                    java.nio.file.Files.move(stage.toPath(), target.toPath(), java.nio.file.StandardCopyOption.ATOMIC_MOVE)
                } finally {
                    // Only the newly created staging directory can be removed; never the archive or Wine 8.
                    if (stage.exists()) stage.deleteRecursively()
                }
            }
            return mapOf("status" to "components_verified", "message" to
                "WINE 11 CANDIDATE — outer ZIP components only\nPLAYFORGE_WINE11_COMPONENTS_OK\n" +
                "Manifest components verified: " + components.size + "\nComponent bytes: " + total +
                "\nARM64 Debian packages: " + arm + "\nAMD64 Debian packages: " + amd +
                "\nNested Wine tar.gz and Debian packages remain unopened. No installation or guest execution. Wine 8.0 unchanged; X11 remains suspended.")
        }
    }

    private fun wineCandidateReport(status: String, detail: String): Map<String, Any> =
        mapOf("status" to status, "message" to "WINE 11 CANDIDATE — archive only\n" + detail +
            "\nWine 8.0 unchanged. No extraction, activation, or guest execution. X11 remains suspended.")

    private fun importWineCandidate(uri: android.net.Uri): Map<String, Any> {
        check(uri.scheme == "content") { "Only document-provider files accepted" }
        val dir = wineCandidateDirectory()
        val target = File(dir, "wine11-independent-candidate.zip")
        // A successful previous import is retained, even if a later selection is invalid.
        if (target.exists()) {
            verifyWineCandidateFile(target)
            return wineCandidateReport("verified", "PLAYFORGE_WINE11_ARCHIVE_OK\nExisting candidate SHA256: " + wineCandidateSha)
        }
        check(dir.usableSpace > wineCandidateBytes + 64L * 1024 * 1024) { "Insufficient private storage for candidate" }
        val temp = File.createTempFile("wine11-import-", ".part", dir)
        try {
            var copied = 0L
            val digest = MessageDigest.getInstance("SHA-256")
            val source = checkNotNull(contentResolver.openInputStream(uri)) { "Cannot open selected archive" }
            source.use { input ->
                FileOutputStream(temp).use { output ->
                    val buffer = ByteArray(1024 * 1024)
                    while (true) {
                        val count = input.read(buffer)
                        if (count < 0) break
                        copied += count
                        check(copied <= wineCandidateBytes) { "Selected archive exceeds expected size" }
                        output.write(buffer, 0, count)
                        digest.update(buffer, 0, count)
                    }
                    output.fd.sync()
                }
            }
            val actual = digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
            check(copied == wineCandidateBytes && actual == wineCandidateSha) { "Selected archive size or SHA256 mismatch" }
            check(!target.exists()) { "Candidate already exists" }
            java.nio.file.Files.move(temp.toPath(), target.toPath(), java.nio.file.StandardCopyOption.ATOMIC_MOVE)
            verifyWineCandidateFile(target)
            return wineCandidateReport("verified", "PLAYFORGE_WINE11_ARCHIVE_OK\nBytes: " + copied + "\nSHA256: " + actual)
        } finally {
            temp.delete()
        }
    }

    override fun onActivityResult(requestCode: Int, resultCode: Int, data: android.content.Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (gameLibrary301.onActivityResult(requestCode, resultCode, data)) return
        if (requestCode != wineCandidateRequest && requestCode != wineSupplementRequest && requestCode != nativePrefixDataRequest && requestCode != linuxGuestReviewRequest && requestCode != vmWineReviewRequest) return
        val reply = wineCandidatePicker ?: return
        wineCandidatePicker = null
        val uri = data?.data
        if (resultCode != android.app.Activity.RESULT_OK || uri == null) {
            wineCandidateBusy.set(false)
            reply.success(wineCandidateReport("cancelled", "No archive selected"))
            return
        }
        Thread {
            val report = try {
                when (requestCode) {
                    vmWineReviewRequest -> importVmWineReview(uri)
                    linuxGuestReviewRequest -> importLinuxGuestReview(uri)
                    nativePrefixDataRequest -> importNativePrefixData(uri)
                    wineSupplementRequest -> importWineSupplement(uri)
                    else -> importWineCandidate(uri)
                }
            } catch (error: Exception) {
                wineCandidateReport("rejected", error.message ?: "Import failed")
            } finally {
                wineCandidateBusy.set(false)
            }
            runOnUiThread { reply.success(report) }
        }.start()
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, GameLibrary301.CHANNEL)
            .setMethodCallHandler { call, result -> gameLibrary301.handle(call, result) }
        EngineOptions.register(applicationContext, flutterEngine.dartExecutor.binaryMessenger)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, channelName)
            .setMethodCallHandler { call, result ->
                // SECURITY_HOLD_ENTRY: deny execution before any diagnostic dispatch.
                // Metadata, inert operations and explicit fixed diagnostics only, including Wine 11 version-only bridge.
                val permitted = setOf(
                    "getDeviceInfo", "auditRuntime", "reviewWineLibraries", "auditWineIntegration", "importLinuxGuestReview", "verifyLinuxGuestReview", "stageLinuxGuestReview", "auditLinuxGuestReadiness", "testFixedLinuxGuestBoot", "importVmWineReview", "testFixedVmWineBoot",
                    "openWine11CandidateDownload", "importWine11Candidate", "importWine11Supplement",
                    "verifyWine11Candidate", "stageWine11Candidate", "reviewWine11Nested",
                    "auditWine11Links", "auditWine11Combined", "stageWine11InertLayout",
                    "testPinnedBox64Version", "testPinnedPRootVersion", "testPinnedDebianProbe", "testPinnedX86Guest", "testWine11VersionBridge", "testWine11HeadlessPrefix", "auditWine11PrefixMemory", "auditWine11GuestMemory", "testNativeWineServerVersion", "testNativeWineLoaderVersion", "importNativePrefixData", "verifyNativePrefixData", "stageNativePrefixData", "auditNativePrefixReadiness", "testQemuTciVersion", "testQemuTciArithmetic", "testQemuTciModes", "testFixedQemuDiskSnapshot", "testFixedLinuxDiskBoot"
                )
                if (call.method !in permitted) {
                    result.error("SECURITY_REVIEW", "Execution is suspended pending investigation of the Android security warning.", null)
                    return@setMethodCallHandler
                }
                if (call.method in setOf("auditRuntime", "getDeviceInfo", "testWineVersionProbe", "testX86Probe", "testDebianProbe")) {
                    diagnosticCheckpoint("request_" + call.method)
                }
                if (call.method == "auditWine11GuestMemory") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Another diagnostic is running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        diagnosticCheckpoint("request_auditWine11GuestMemory")
                        val report = try { runWine11Diagnostic(false, true) } finally { wineCandidateBusy.set(false) }
                        diagnosticCheckpoint("returned_auditWine11GuestMemory")
                        runOnUiThread { result.success(mapOf("status" to "guest_memory_audit", "message" to report)) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "auditWine11PrefixMemory") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Another diagnostic is running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        val report = try { auditWine11PrefixMemory() } finally { wineCandidateBusy.set(false) }
                        runOnUiThread { result.success(mapOf("status" to "memory_audit", "message" to report)) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testWine11HeadlessPrefix") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Another diagnostic is running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        diagnosticCheckpoint("request_testWine11HeadlessPrefix")
                        val report = try { runWine11PrefixWithMemoryGate() } finally { wineCandidateBusy.set(false) }
                        diagnosticCheckpoint("returned_testWine11HeadlessPrefix")
                        runOnUiThread { result.success(mapOf("status" to if (report.lineSequence().any { it == "PLAYFORGE_WINE11_WINDOWS_PROBE_OK" }) "windows_verified" else "prefix_incomplete", "message" to report)) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testWine11VersionBridge") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Another diagnostic is running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        diagnosticCheckpoint("request_testWine11VersionBridge")
                        val report = try { testWine11VersionBridge() } finally { wineCandidateBusy.set(false) }
                        diagnosticCheckpoint("returned_testWine11VersionBridge")
                        runOnUiThread { result.success(mapOf("status" to if (report.lineSequence().any { it == "PLAYFORGE_WINE11_BRIDGE_OK" }) "version_verified" else "bridge_incomplete", "message" to report)) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testPinnedX86Guest") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Another diagnostic is running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        diagnosticCheckpoint("request_testPinnedX86Guest")
                        val report = try { testPinnedX86Guest() } finally { wineCandidateBusy.set(false) }
                        diagnosticCheckpoint("returned_testPinnedX86Guest")
                        runOnUiThread { result.success(mapOf("status" to if (report.startsWith("PLAYFORGE_X86_64_EXEC_OK")) "guest_verified" else "guest_failed", "message" to report)) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testPinnedDebianProbe") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Another diagnostic is running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        diagnosticCheckpoint("request_testPinnedDebianProbe")
                        val report = try { testDebianProbe() } finally { wineCandidateBusy.set(false) }
                        diagnosticCheckpoint("returned_testPinnedDebianProbe")
                        runOnUiThread { result.success(mapOf("status" to if (report.startsWith("PLAYFORGE_DEBIAN_MINIMAL_OK")) "guest_verified" else "guest_failed", "message" to report)) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testPinnedPRootVersion") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Another diagnostic is running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        diagnosticCheckpoint("request_testPinnedPRootVersion")
                        val report = try {
                            prootVersionProbe()
                        } finally {
                            wineCandidateBusy.set(false)
                        }
                        diagnosticCheckpoint("returned_testPinnedPRootVersion")
                        runOnUiThread { result.success(mapOf("status" to if (report.startsWith("PLAYFORGE_PROOT_VERSION_OK")) "version_verified" else "version_failed", "message" to report)) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testNativeWineLoaderVersion") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Another diagnostic is running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        diagnosticCheckpoint("request_testNativeWineLoaderVersion")
                        val report = try { nativeWineLoaderVersionProbe() } finally { wineCandidateBusy.set(false) }
                        diagnosticCheckpoint("returned_testNativeWineLoaderVersion")
                        runOnUiThread { result.success(mapOf("status" to if (report.startsWith("PLAYFORGE_ANDROID_NATIVE_WINE_VERSION_OK")) "version_verified" else "version_failed", "message" to report)) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testNativeWineServerVersion") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Another diagnostic is running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        diagnosticCheckpoint("request_testNativeWineServerVersion")
                        val report = try { nativeWineServerVersionProbe() } finally { wineCandidateBusy.set(false) }
                        diagnosticCheckpoint("returned_testNativeWineServerVersion")
                        runOnUiThread { result.success(mapOf("status" to if (report.startsWith("PLAYFORGE_ANDROID_NATIVE_WINESERVER_VERSION_OK")) "version_verified" else "version_failed", "message" to report)) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testPinnedBox64Version") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Another diagnostic is running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        diagnosticCheckpoint("request_testPinnedBox64Version")
                        val report = try {
                            box64VersionProbe()
                        } finally {
                            wineCandidateBusy.set(false)
                        }
                        diagnosticCheckpoint("returned_testPinnedBox64Version")
                        runOnUiThread { result.success(mapOf("status" to if (report.startsWith("PLAYFORGE_BOX64_VERSION_OK")) "version_verified" else "version_failed", "message" to report)) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "auditWineIntegration") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Another diagnostic is running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        try {
                            val report = auditWineIntegration()
                            runOnUiThread { result.success(report) }
                        } catch (error: Exception) {
                            runOnUiThread { result.error("INVENTORY_FAILED", error.toString(), null) }
                        } finally { wineCandidateBusy.set(false) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "auditRuntime") {
                    Thread {
                        try {
                            val report = auditRuntime()
                            diagnosticCheckpoint("returned_auditRuntime")
                            runOnUiThread { result.success(report) }
                        } catch (error: Exception) {
                            runOnUiThread { result.error("AUDIT_FAILED", error.toString(), null) }
                        }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testWineVersionProbe") {
                    Thread {
                        val report = testWineVersionProbe()
                        diagnosticCheckpoint("returned_testWineVersionProbe")
                        runOnUiThread { result.success(report) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testX86Probe") {
                    Thread {
                        try {
                            val report = testX86Guest()
                            diagnosticCheckpoint("returned_testX86Probe")
                            runOnUiThread { result.success(report) }
                        } catch (error: Exception) {
                            runOnUiThread { result.error("X86_PROBE_FAILED", error.toString(), null) }
                        }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testDebianProbe") {
                    Thread {
                        val report = testDebianProbe()
                        diagnosticCheckpoint("returned_testDebianProbe")
                        runOnUiThread { result.success(report) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testAndroidGraphics") {
                    Thread {
                        diagnosticCheckpoint("request_android_graphics")
                        try {
                            val report = testAndroidGraphics()
                            diagnosticCheckpoint("returned_android_graphics")
                            runOnUiThread { result.success(report) }
                        } catch (error: Exception) {
                            runOnUiThread { result.error("GRAPHICS_PROBE_FAILED", error.toString(), null) }
                        }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testAndroidVulkan") {
                    Thread {
                        diagnosticCheckpoint("request_android_vulkan")
                        val report = testAndroidVulkan()
                        diagnosticCheckpoint("returned_android_vulkan")
                        runOnUiThread { result.success(report) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "reviewWineLibraries") {
                    Thread {
                        try {
                            val report = reviewWineLibraries()
                            runOnUiThread { result.success(report) }
                        } catch (error: Exception) {
                            runOnUiThread { result.error("LIBRARY_INVENTORY_FAILED", error.javaClass.simpleName, null) }
                        }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "openWine11CandidateDownload") {
                    try {
                        startActivity(android.content.Intent(android.content.Intent.ACTION_VIEW, android.net.Uri.parse(wineCandidatePage)))
                        result.success(wineCandidateReport("browser", "Official GitHub Actions artifact page opened; sign-in may be required."))
                    } catch (error: Exception) {
                        result.error("CANDIDATE_LINK_FAILED", error.javaClass.simpleName, null)
                    }
                    return@setMethodCallHandler
                }
                if (call.method == "importWine11Candidate" || call.method == "importWine11Supplement" || call.method == "importNativePrefixData" || call.method == "importLinuxGuestReview" || call.method == "importVmWineReview") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    wineCandidatePicker = result
                    try {
                        val picker = android.content.Intent(android.content.Intent.ACTION_OPEN_DOCUMENT)
                        picker.addCategory(android.content.Intent.CATEGORY_OPENABLE)
                        picker.type = "*/*"
                        picker.addFlags(android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION)
                        startActivityForResult(picker, when (call.method) {
                            "importVmWineReview" -> vmWineReviewRequest
                            "importLinuxGuestReview" -> linuxGuestReviewRequest
                            "importNativePrefixData" -> nativePrefixDataRequest
                            "importWine11Supplement" -> wineSupplementRequest
                            else -> wineCandidateRequest
                        })
                    } catch (error: Exception) {
                        wineCandidatePicker = null
                        wineCandidateBusy.set(false)
                        result.error("CANDIDATE_PICKER_FAILED", error.javaClass.simpleName, null)
                    }
                    return@setMethodCallHandler
                }
                if (call.method == "testFixedVmWineBoot") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    try {
                        android.app.AlertDialog.Builder(this)
                            .setTitle("Wine VM / اختبار Wine")
                            .setMessage("Fixed Wine 8.0 console test, 5 GiB guest RAM, max 45 minutes. May heat the device. No network or disk. Leave the app to stop. / اختبار طويل ومعزول، قد ترتفع الحرارة. غادر التطبيق للإيقاف.")
                            .setPositiveButton("Start / بدء") { _, _ ->
                                window.addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                                Thread {
                                    val report = try { testFixedVmWineBoot() } finally { wineCandidateBusy.set(false) }
                                    runOnUiThread {
                                        window.clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                                        result.success(mapOf("status" to "vm_wine_boot", "message" to report))
                                    }
                                }.start()
                            }
                            .setNegativeButton("Cancel / إلغاء") { _, _ ->
                                wineCandidateBusy.set(false)
                                result.success(mapOf("status" to "cancelled", "message" to "Wine VM test cancelled"))
                            }
                            .setOnCancelListener {
                                wineCandidateBusy.set(false)
                                result.success(mapOf("status" to "cancelled", "message" to "Wine VM test cancelled"))
                            }
                            .show()
                    } catch (error: Exception) {
                        wineCandidateBusy.set(false)
                        result.error("VM_WINE_CONFIRMATION_FAILED", error.message, null)
                    }
                    return@setMethodCallHandler
                }
                if (call.method == "testFixedLinuxGuestBoot") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    try {
                        android.app.AlertDialog.Builder(this)
                            .setTitle("Linux / اختبار إقلاع Linux")
                            .setMessage("Boot the pinned offline Linux diagnostic (512 MiB guest RAM, max 180 s). No Wine, disk or network. Stop by leaving the app. / اختبار محدود دون ويندوز أو شبكة أو قرص.")
                            .setPositiveButton("Start / بدء") { _, _ ->
                                Thread {
                                    diagnosticCheckpoint("request_testFixedLinuxGuestBoot")
                                    val report = try { testFixedLinuxGuestBoot() } finally { wineCandidateBusy.set(false) }
                                    diagnosticCheckpoint("returned_testFixedLinuxGuestBoot")
                                    runOnUiThread { result.success(mapOf("status" to "linux_guest_boot", "message" to report)) }
                                }.start()
                            }
                            .setNegativeButton("Cancel / إلغاء") { _, _ ->
                                wineCandidateBusy.set(false)
                                result.success(mapOf("status" to "cancelled", "message" to "Linux boot cancelled"))
                            }
                            .setOnCancelListener {
                                wineCandidateBusy.set(false)
                                result.success(mapOf("status" to "cancelled", "message" to "Linux boot cancelled"))
                            }
                            .show()
                    } catch (error: Exception) {
                        wineCandidateBusy.set(false)
                        result.error("LINUX_BOOT_CONFIRMATION_FAILED", error.message, null)
                    }
                    return@setMethodCallHandler
                }
                if (call.method == "auditLinuxGuestReadiness") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        try {
                            val report = auditLinuxGuestReadiness()
                            runOnUiThread { result.success(mapOf("status" to "linux_guest_readiness", "message" to report)) }
                        } catch (error: Exception) {
                            runOnUiThread { result.error("LINUX_GUEST_READINESS_FAILED", error.message, null) }
                        } finally { wineCandidateBusy.set(false) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "stageLinuxGuestReview") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        try {
                            val report = stageLinuxGuestReview()
                            runOnUiThread { result.success(mapOf("status" to "linux_guest_stage", "message" to report)) }
                        } catch (error: Exception) {
                            runOnUiThread { result.error("LINUX_GUEST_STAGE_FAILED", error.message, null) }
                        } finally { wineCandidateBusy.set(false) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "verifyLinuxGuestReview") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        try {
                            val report = verifyLinuxGuestReview(linuxGuestReviewFile())
                            runOnUiThread { result.success(mapOf("status" to "linux_guest_review", "message" to report)) }
                        } catch (error: Exception) {
                            runOnUiThread { result.error("LINUX_GUEST_REVIEW_FAILED", error.message, null) }
                        } finally { wineCandidateBusy.set(false) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testFixedLinuxDiskBoot") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    try {
                        android.app.AlertDialog.Builder(this)
                            .setTitle("Fixed Linux disk / اختبار قرص Linux")
                            .setMessage("Manual 512 MiB guest, fixed 1 MiB snapshot, max 180 s. No Wine or network. Leave app to stop. / اختبار يدوي محدود للقرص دون تشغيل Wine أو شبكة.")
                            .setPositiveButton("Start / بدء") { _, _ ->
                                Thread {
                                    val report = try { testFixedLinuxDiskBoot() } finally { wineCandidateBusy.set(false) }
                                    runOnUiThread { result.success(mapOf("status" to "linux_disk", "message" to report)) }
                                }.start()
                            }
                            .setNegativeButton("Cancel / إلغاء") { _, _ ->
                                wineCandidateBusy.set(false)
                                result.success(mapOf("status" to "cancelled", "message" to "Linux disk test cancelled"))
                            }
                            .setOnCancelListener {
                                wineCandidateBusy.set(false)
                                result.success(mapOf("status" to "cancelled", "message" to "Linux disk test cancelled"))
                            }
                            .show()
                    } catch (error: Exception) {
                        wineCandidateBusy.set(false)
                        result.error("LINUX_DISK_CONFIRMATION_FAILED", error.message, null)
                    }
                    return@setMethodCallHandler
                }
                if (call.method == "testFixedQemuDiskSnapshot") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        try {
                            val report = testFixedQemuDiskSnapshot()
                            runOnUiThread { result.success(mapOf("status" to "disk_snapshot", "message" to report)) }
                        } finally { wineCandidateBusy.set(false) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testQemuTciModes") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        val report = try { qemuTciModesProbe() } finally { wineCandidateBusy.set(false) }
                        runOnUiThread { result.success(mapOf("status" to "qemu_tci_modes", "message" to report)) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testQemuTciArithmetic") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        val report = try { qemuTciArithmeticProbe() } finally { wineCandidateBusy.set(false) }
                        runOnUiThread { result.success(mapOf("status" to "qemu_tci_arithmetic", "message" to report)) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testQemuTciVersion") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        val report = try { qemuTciVersionProbe() } finally { wineCandidateBusy.set(false) }
                        runOnUiThread { result.success(mapOf("status" to "qemu_tci_version", "message" to report)) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "auditNativePrefixReadiness") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        diagnosticCheckpoint("request_auditNativePrefixReadiness")
                        val report = try { auditNativePrefixReadiness() } finally { wineCandidateBusy.set(false) }
                        diagnosticCheckpoint("returned_auditNativePrefixReadiness")
                        runOnUiThread { result.success(mapOf("status" to "native_prefix_preflight", "message" to report)) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "stageNativePrefixData") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        val report = try {
                            stageNativePrefixData()
                        } catch (e: Exception) {
                            "WINE 11 NATIVE PREFIX STAGING — inert data only\nPLAYFORGE_ANDROID_NATIVE_PREFIX_STAGE_REJECTED: " + (e.message ?: e.javaClass.simpleName)
                        } finally { wineCandidateBusy.set(false) }
                        runOnUiThread { result.success(mapOf("status" to "native_prefix_stage", "message" to report)) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "verifyNativePrefixData") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        val report = try {
                            verifyNativePrefixData(nativePrefixDataFile())
                        } catch (e: Exception) {
                            "WINE 11 NATIVE PREFIX DATA — inert archive only\nPLAYFORGE_ANDROID_NATIVE_PREFIX_DATA_REJECTED: " + (e.message ?: e.javaClass.simpleName)
                        } finally { wineCandidateBusy.set(false) }
                        runOnUiThread { result.success(mapOf("status" to "native_prefix_data", "message" to report)) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "verifyWine11Candidate") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        val report = try {
                            val file = File(wineCandidateDirectory(), "wine11-independent-candidate.zip")
                            if (!file.exists()) wineCandidateReport("not_imported", "No candidate archive stored")
                            else wineCandidateReport("verified", "PLAYFORGE_WINE11_ARCHIVE_OK\nSHA256: " + verifyWineCandidateFile(file))
                        } catch (error: Exception) {
                            wineCandidateReport("rejected", error.message ?: "Verification failed")
                        } finally {
                            wineCandidateBusy.set(false)
                        }
                        runOnUiThread { result.success(report) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "stageWine11Candidate") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        val report = try {
                            stageWineCandidate()
                        } catch (error: Exception) {
                            wineCandidateReport("rejected", error.message ?: "Component verification failed")
                        } finally {
                            wineCandidateBusy.set(false)
                        }
                        runOnUiThread { result.success(report) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "reviewWine11Nested") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        val report = try {
                            stageWineCandidate()
                            val dir = wineCandidateDirectory()
                            val dest = File(dir, "nested-quarantine")
                            check(dest.canonicalPath == dest.absolutePath) { "Nested directory redirected" }
                            val message = NestedWineReview.stage(File(dir, "verified-components"), dest)
                            mapOf("status" to "nested_verified", "message" to message)
                        } catch (error: Exception) {
                            wineCandidateReport("rejected", error.message ?: "Nested archive review failed")
                        } finally {
                            wineCandidateBusy.set(false)
                        }
                        runOnUiThread { result.success(report) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "auditWine11Links" || call.method == "auditWine11Combined") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        val report = try {
                            val dest = File(wineCandidateDirectory(), "nested-quarantine")
                            val message = if (call.method == "auditWine11Combined") {
                                val base = wineCandidateDirectory()
                                WineLinkAudit.review(dest, File(base, "base-supplement-arm64"), File(base, "base-supplement-amd64"))
                            } else WineLinkAudit.review(dest)
                            mapOf("status" to "link_audited", "message" to message)
                        } catch (error: Exception) {
                            wineCandidateReport("rejected", error.message ?: "Static ELF audit failed")
                        } finally {
                            wineCandidateBusy.set(false)
                        }
                        runOnUiThread { result.success(report) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "stageWine11InertLayout") {
                    if (!wineCandidateBusy.compareAndSet(false, true)) {
                        result.error("CANDIDATE_BUSY", "Candidate operation already running", null)
                        return@setMethodCallHandler
                    }
                    Thread {
                        val report = try {
                            val base = wineCandidateDirectory()
                            val message = WineInertLayout.stage(
                                File(base, "inert-layout-v1"),
                                File(base, "nested-quarantine"),
                                File(base, "base-supplement-arm64"),
                                File(base, "base-supplement-amd64")
                            )
                            mapOf("status" to "inert_layout_verified", "message" to message)
                        } catch (error: Exception) {
                            wineCandidateReport("rejected", error.message ?: "Inert layout staging failed")
                        } finally {
                            wineCandidateBusy.set(false)
                        }
                        runOnUiThread { result.success(report) }
                    }.start()
                    return@setMethodCallHandler
                }
                // Security hold: other runtime operations remain suspended.
                if (call.method != "getDeviceInfo") {
                    result.error("SECURITY_REVIEW", "Runtime operations suspended pending investigation of Android security warning.", null)
                    return@setMethodCallHandler
                }
                when (call.method) {
                    "getDeviceInfo" -> result.success(
                        mapOf(
                            "nativeProbe" to "SECURITY_REVIEW: not executed",
                            "processProbe" to "SECURITY_REVIEW: not executed",
                            "box64VersionProbe" to "SECURITY_REVIEW: not executed",
                            "prootVersionProbe" to "SECURITY_REVIEW: not executed",
                            "manufacturer" to Build.MANUFACTURER,
                            "model" to Build.MODEL,
                            "device" to Build.DEVICE,
                            "androidVersion" to Build.VERSION.RELEASE,
                            "sdkInt" to Build.VERSION.SDK_INT,
                            "supportedAbis" to Build.SUPPORTED_ABIS.toList(),
                            "primaryAbi" to Build.SUPPORTED_ABIS.firstOrNull().orEmpty(),
                            "nativeLibraryDir" to applicationInfo.nativeLibraryDir,
                            "filesDir" to filesDir.absolutePath,
                            "packageName" to packageName
                        )
                    )
                    "downloadX11", "extractX11", "testX11" -> Thread {
                        try {
                            val info = when (call.method) {
                                "downloadX11" -> downloadX11()
                                "extractX11" -> extractX11()
                                else -> testX11()
                            }
                            runOnUiThread { result.success(info) }
                        } catch (error: Exception) {
                            runOnUiThread { result.error("X11_FAILED", error.toString(), null) }
                        }
                    }.start()
                    "testWine" -> Thread {
                        try {
                            val info = testWine()
                            runOnUiThread { result.success(info) }
                        } catch (error: Exception) {
                            runOnUiThread { result.error("WINE_TEST_FAILED", error.toString(), null) }
                        }
                    }.start()
                    "extractWine" -> Thread {
                        try {
                            val info = extractWine()
                            runOnUiThread { result.success(info) }
                        } catch (error: Exception) {
                            runOnUiThread { result.error("WINE_EXTRACT_FAILED", error.message, null) }
                        }
                    }.start()
                    "downloadWine" -> Thread {
                        try {
                            val info = downloadWine()
                            runOnUiThread { result.success(info) }
                        } catch (error: Exception) {
                            runOnUiThread { result.error("WINE_DOWNLOAD_FAILED", error.message, null) }
                        }
                    }.start()
                    "installBox64" -> Thread {
                        try {
                            val installed = installBox64Package()
                            runOnUiThread { result.success(installed) }
                        } catch (error: Exception) {
                            runOnUiThread {
                                result.error("BOX64_INSTALL_FAILED", error.message, null)
                            }
                        }
                    }.start()
                    "testRuntimeTools" -> Thread {
                        val tests = listOf("libproot.so", "libzstdtool.so").map { name -> testTool(name) } + testX86Guest() + testProotExecution()
                        runOnUiThread { result.success(tests) }
                    }.start()
                    "testBox64" -> Thread {
                        val test = testBox64Execution()
                        runOnUiThread { result.success(test) }
                    }.start()
                    else -> result.notImplemented()
                }
            }
    }

    // Read-only integration inventory: metadata only, no processes or file changes.
    // Exact research fixture from successful guest run 47572037030, revalidated by 47574657805.
    private val vmWineArchiveBytes = 340501814L
    private val vmWineArchiveSha = "d37db9e7ea81adc229cb67544b05cc642dd0ca8140881281b5b80872954afcdd"
    private val vmWineMembers = setOf("wine-initramfs.cpio.gz", "packages.tsv", "init", "pf-win.c", "poweroff.c")

    private fun vmWineDir(create: Boolean): File {
        val dir = File(filesDir.canonicalFile, "vm-wine-baseline-8")
        check(dir.canonicalPath == dir.absolutePath)
        check(dir.isDirectory || (create && dir.mkdir())) { "Import the fixed Wine research archive first" }
        return dir
    }

    private fun verifyVmWineArchive(file: File): Pair<Long, String> {
        check(file.isFile && file.canonicalPath == file.absolutePath && file.length() == vmWineArchiveBytes)
        check(file.inputStream().use { candidateComponentHash(it, vmWineArchiveBytes) } == vmWineArchiveSha) { "Wine archive SHA256 mismatch" }
        java.util.zip.ZipFile(file).use { zip ->
            val entries = java.util.Collections.list(zip.entries())
            check(entries.size == 6 && entries.map { it.name }.toSet() == vmWineMembers + "SHA256SUMS")
            check(entries.none { it.isDirectory })
            val manifest = zip.getEntry("SHA256SUMS") ?: error("Missing SHA256SUMS")
            check(manifest.size in 1L..4096L)
            val pins = linkedMapOf<String, String>()
            val pattern = Regex("""^([a-f0-9]{64})  ([a-zA-Z0-9._-]+)$""")
            zip.getInputStream(manifest).bufferedReader(Charsets.US_ASCII).useLines { lines ->
                lines.forEach { line ->
                    val match = pattern.matchEntire(line) ?: error("Invalid research manifest")
                    check(pins.put(match.groupValues[2], match.groupValues[1]) == null)
                }
            }
            check(pins.keys == vmWineMembers)
            for ((name, sha) in pins) {
                val member = zip.getEntry(name) ?: error("Missing member: " + name)
                check(member.size in 1L..(if (name == "wine-initramfs.cpio.gz") 400000000L else 1048576L))
                check(zip.getInputStream(member).use { candidateComponentHash(it, member.size) } == sha) { "Member SHA256 mismatch: " + name }
            }
            val member = zip.getEntry("wine-initramfs.cpio.gz")
            return Pair(member.size, pins.getValue(member.name))
        }
    }

    private fun verifyVmWineStage(file: File, pin: Pair<Long, String>) {
        check(file.isFile && file.canonicalPath == file.absolutePath && !file.canExecute() && file.length() == pin.first)
        check(file.inputStream().use { candidateComponentHash(it, pin.first) } == pin.second) { "Staged Wine initramfs mismatch" }
        java.io.DataInputStream(file.inputStream()).use {
            check(it.readUnsignedByte() == 0x1f && it.readUnsignedByte() == 0x8b)
        }
    }

    private fun importVmWineReview(uri: android.net.Uri): Map<String, Any> {
        val dir = vmWineDir(true)
        val archive = File(dir, "fixed-wine-baseline.zip")
        check(archive.canonicalPath == archive.absolutePath)
        val staged = File(dir, "wine-initramfs.cpio.gz")
        check(staged.canonicalPath == staged.absolutePath)
        check(dir.usableSpace >= 1073741824L) { "At least 1 GiB free storage required for import" }
        if (!archive.exists()) {
            val tmp = File.createTempFile("wine-archive-", ".partial", dir)
            try {
                val input = contentResolver.openInputStream(uri) ?: error("Cannot open Wine research archive")
                input.use { stream ->
                    tmp.outputStream().use { out ->
                        check(candidateComponentHash(stream, vmWineArchiveBytes, out) == vmWineArchiveSha) { "Archive SHA256 mismatch" }
                        out.fd.sync()
                    }
                }
                verifyVmWineArchive(tmp)
                check(!archive.exists() && tmp.renameTo(archive))
            } finally { if (tmp.exists()) tmp.delete() }
        }
        val pin = verifyVmWineArchive(archive)
        if (!staged.exists()) {
            val tmp = File.createTempFile("wine-initramfs-", ".partial", dir)
            try {
                java.util.zip.ZipFile(archive).use { zip ->
                    tmp.outputStream().use { out ->
                        check(zip.getInputStream(zip.getEntry("wine-initramfs.cpio.gz")).use {
                            candidateComponentHash(it, pin.first, out)
                        } == pin.second)
                        out.fd.sync()
                    }
                }
                verifyVmWineStage(tmp, pin)
                check(!staged.exists() && tmp.renameTo(staged))
            } finally { if (tmp.exists()) tmp.delete() }
        }
        verifyVmWineStage(staged, pin)
        return mapOf("status" to "vm_wine_staged", "message" to
            "WINE VM RESEARCH — verified data only\nPLAYFORGE_ANDROID_VM_WINE_STAGE_OK\n" +
            "Archive SHA256: " + vmWineArchiveSha + "\nInitramfs SHA256: " + pin.second +
            "\nInitramfs bytes: " + pin.first + "\nVerified members: 5\nNo Wine execution or redistribution approval.")
    }

    private fun testFixedVmWineBoot(): String {
        var process: Process? = null
        var workspace: File? = null
        val started = android.os.SystemClock.elapsedRealtime()
        try {
            val readiness = auditLinuxGuestReadiness()
            check(readiness.lines().contains("PLAYFORGE_ANDROID_LINUX_GUEST_INPUTS_OK") &&
                readiness.lines().contains("PLAYFORGE_ANDROID_LINUX_GUEST_RESOURCES_OK"))
            val dir = vmWineDir(false)
            val archive = File(dir, "fixed-wine-baseline.zip")
            val staged = File(dir, "wine-initramfs.cpio.gz")
            val pin = verifyVmWineArchive(archive)
            verifyVmWineStage(staged, pin)
            val manager = getSystemService(android.app.ActivityManager::class.java)
            val power = getSystemService(android.os.PowerManager::class.java)
            fun memoryOkay(minimum: Long): Boolean {
                val info = android.app.ActivityManager.MemoryInfo()
                manager.getMemoryInfo(info)
                return !info.lowMemory && info.availMem >= minimum
            }
            fun temperatureOkay(): Boolean = Build.VERSION.SDK_INT < 29 ||
                power.currentThermalStatus < android.os.PowerManager.THERMAL_STATUS_SEVERE
            check(memoryOkay(6L * 1024 * 1024 * 1024)) { "6 GiB available host RAM required" }
            check(temperatureOkay()) { "Device thermal status too high" }
            val root = File(filesDir.canonicalFile, "linux-guest-review/verified-inert-linux-v1")
            check(Build.VERSION.SDK_INT >= 34) { "QEMU 11.1.4 requires Android 14 (API 34) or newer" }
            val executable = File(applicationInfo.nativeLibraryDir, "libplayforge_qemu_tci.so")
            val scratch = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "qemu-wine-fixed-").toFile()
            workspace = scratch
            val builder = ProcessBuilder(executable.absolutePath,
                "-no-user-config", "-L", File(root, "firmware").absolutePath,
                "-bios", File(root, "firmware/bios-256k.bin").absolutePath,
                "-machine", "pc,accel=tcg", "-cpu", "qemu64", "-smp", "1", "-m", "5120",
                "-nodefaults", "-display", "none", "-monitor", "none", "-serial", "stdio",
                "-nic", "none", "-no-reboot", "-global", "apic.vapic=off",
                "-kernel", File(root, "guest/bzImage").absolutePath,
                "-initrd", staged.absolutePath, "-append", "console=ttyS0 rdinit=/init panic=1")
                .directory(scratch).redirectErrorStream(true)
            val env = builder.environment()
            env.clear()
            env["PATH"] = "/system/bin"
            env["HOME"] = scratch.absolutePath
            env["TMPDIR"] = scratch.absolutePath
            val child = synchronized(linuxBootLock) {
                check(linuxBootForeground && linuxBootProcess == null) { "App not in foreground" }
                builder.start().also { linuxBootProcess = it }
            }
            process = child
            child.outputStream.close()
            val output = java.io.ByteArrayOutputStream()
            val overflow = java.util.concurrent.atomic.AtomicBoolean(false)
            val readFailed = java.util.concurrent.atomic.AtomicBoolean(false)
            val reader = Thread {
                try {
                    child.inputStream.use { input ->
                        val buf = ByteArray(4096)
                        while (true) {
                            val n = input.read(buf)
                            if (n < 0) break
                            if (output.size() + n > 1048576) {
                                overflow.set(true)
                                child.destroyForcibly()
                                break
                            }
                            output.write(buf, 0, n)
                        }
                    }
                } catch (_: Exception) { readFailed.set(true) }
            }
            reader.isDaemon = true
            reader.start()
            val deadline = android.os.SystemClock.elapsedRealtime() + 2700000L
            var stopped = ""
            var finished = false
            while (android.os.SystemClock.elapsedRealtime() < deadline) {
                if (child.waitFor(5, TimeUnit.SECONDS)) { finished = true; break }
                if (!temperatureOkay()) { stopped = "thermal limit"; break }
                if (!memoryOkay(536870912L)) { stopped = "host memory limit"; break }
                if (!synchronized(linuxBootLock) { linuxBootForeground }) { stopped = "app left foreground"; break }
            }
            if (!finished) {
                if (stopped.isEmpty()) stopped = "timeout"
                child.destroyForcibly()
            }
            reader.join(2000)
            val report = if (reader.isAlive) "" else output.toString("UTF-8")
                .replace(Regex("\u001b\\[[0-?]*[ -/]*[@-~]"), "").replace("\r", "")
            val markers = listOf("PLAYFORGE_VM_LINUX_USERSPACE_OK", "PLAYFORGE_VM_WINE_STORAGE_OK",
                "PLAYFORGE_VM_WINE_VERSION_OK", "PLAYFORGE_VM_WINE_PREFIX_OK", "PLAYFORGE_VM_WINDOWS_CMD_OK",
                "PLAYFORGE_VM_PE64_ARITHMETIC_OK", "PLAYFORGE_VM_WINE_FIXED_TESTS_OK")
            val lines = report.lines()
            val positions = markers.map { lines.indexOf(it) }
            val verified = markers.all { marker -> lines.count { it == marker } == 1 } &&
                positions == positions.sorted()
            val fatal = Regex("Kernel panic|PLAYFORGE_VM_WINE_FAILED|error[= ]112([^0-9]|$)|No space left on device", RegexOption.IGNORE_CASE).containsMatchIn(report)
            verifyVmWineStage(staged, pin)
            verifyVmWineArchive(archive)
            verifyLinuxGuestStage(root)
            val exit = if (finished) child.exitValue() else -1
            val ok = finished && exit == 0 && !reader.isAlive && !overflow.get() && !readFailed.get() &&
                verified && !fatal && report.contains("reboot: Power down")
            return "WINE VM BOOT — fixed offline diagnostic\n" +
                (if (ok) "PLAYFORGE_ANDROID_VM_WINE_BOOT_OK" else "PLAYFORGE_ANDROID_VM_WINE_BOOT_FAILED") +
                "\nQEMU exit: " + exit + "\nElapsed ms: " + (android.os.SystemClock.elapsedRealtime() - started) +
                "\nStop reason: " + stopped + "\nVerified input data unchanged: true\n" +
                markers.joinToString("\n") { it + ": " + (it in lines) } + "\n" + report.takeLast(20000) +
                "\nWine 8.0 fixed console diagnostic only. No external EXE, disk, network, graphics or Android policy changes."
        } catch (error: Exception) {
            return "WINE VM BOOT — fixed offline diagnostic\nPLAYFORGE_ANDROID_VM_WINE_BOOT_FAILED: " +
                (error.message ?: error.javaClass.simpleName)
        } finally {
            synchronized(linuxBootLock) {
                process?.destroyForcibly()
                if (linuxBootProcess === process) linuxBootProcess = null
            }
            workspace?.delete()
        }
    }

    // Fixed, explicitly confirmed offline Linux boot. User-supplied research bytes
    // are pinned; no general guest loader or Android permission changes.
    private fun testFixedLinuxGuestBoot(): String {
        var process: Process? = null
        var workspace: File? = null
        val startedAt = android.os.SystemClock.elapsedRealtime()
        try {
            val readiness = auditLinuxGuestReadiness()
            check(readiness.lines().contains("PLAYFORGE_ANDROID_LINUX_GUEST_INPUTS_OK") &&
                readiness.lines().contains("PLAYFORGE_ANDROID_LINUX_GUEST_RESOURCES_OK")) { "Boot preflight failed" }
            val root = File(filesDir.canonicalFile, "linux-guest-review/verified-inert-linux-v1")
            check(Build.VERSION.SDK_INT >= 34) { "QEMU 11.1.4 requires Android 14 (API 34) or newer" }
            val executable = File(applicationInfo.nativeLibraryDir, "libplayforge_qemu_tci.so")
            val dir = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "qemu-linux-fixed-").toFile()
            workspace = dir
            val builder = ProcessBuilder(executable.absolutePath,
                "-no-user-config", "-L", File(root, "firmware").absolutePath,
                "-bios", File(root, "firmware/bios-256k.bin").absolutePath,
                "-machine", "pc,accel=tcg", "-cpu", "qemu64", "-smp", "1", "-m", "512",
                "-nodefaults", "-display", "none", "-monitor", "none", "-serial", "stdio",
                "-nic", "none", "-no-reboot", "-global", "apic.vapic=off",
                "-kernel", File(root, "guest/bzImage").absolutePath,
                "-initrd", File(root, "guest/initramfs.cpio.gz").absolutePath,
                "-append", "console=ttyS0 rdinit=/init panic=1")
                .directory(dir).redirectErrorStream(true)
            val env = builder.environment()
            env.clear()
            env["PATH"] = "/system/bin"
            env["HOME"] = dir.absolutePath
            env["TMPDIR"] = dir.absolutePath
            val child = synchronized(linuxBootLock) {
                check(linuxBootForeground) { "Activity not in foreground" }
                check(linuxBootProcess == null)
                builder.start().also { linuxBootProcess = it }
            }
            process = child
            child.outputStream.close()
            val output = java.io.ByteArrayOutputStream()
            val overflow = java.util.concurrent.atomic.AtomicBoolean(false)
            val readFailed = java.util.concurrent.atomic.AtomicBoolean(false)
            val reader = Thread {
                try {
                    child.inputStream.use { input ->
                        val buf = ByteArray(4096)
                        while (true) {
                            val n = input.read(buf)
                            if (n < 0) break
                            if (output.size() + n > 262144) {
                                overflow.set(true)
                                child.destroyForcibly()
                                break
                            }
                            output.write(buf, 0, n)
                        }
                    }
                } catch (_: Exception) { readFailed.set(true) }
            }
            reader.isDaemon = true
            reader.start()
            val finished = child.waitFor(180, TimeUnit.SECONDS)
            if (!finished) child.destroyForcibly()
            reader.join(1500)
            val report = if (reader.isAlive) "" else output.toString("UTF-8").replace("\r", "")
            val elapsed = android.os.SystemClock.elapsedRealtime() - startedAt
            val unchanged = verifyLinuxGuestStage(root) == 15731354L
            verifyLinuxGuestReview(File(root.parentFile!!, "android-linux-guest-review.zip"))
            val exit = if (finished) child.exitValue() else -1
            val ok = finished && !reader.isAlive && !overflow.get() && !readFailed.get() && exit == 0 && unchanged &&
                report.lines().any { it == "PLAYFORGE_TCI_LINUX_PID1_OK" } &&
                report.lines().any { it.startsWith("Guest kernel: Linux 6.8.0-155-generic x86_64") } &&
                !report.contains("Kernel panic", true) && !report.contains("PLAYFORGE_GUEST_POWEROFF_FAILED") &&
                !report.contains("PLAYFORGE_LINUX_GUEST_FAILED")
            return "LINUX GUEST BOOT — fixed offline diagnostic\n" +
                (if (ok) "PLAYFORGE_ANDROID_LINUX_GUEST_BOOT_OK" else "PLAYFORGE_ANDROID_LINUX_GUEST_BOOT_FAILED") +
                "\nQEMU exit: " + exit + "\nElapsed ms including verification: " + elapsed +
                "\nOutput complete: " + (finished && !reader.isAlive && !overflow.get() && !readFailed.get()) +
                "\nStaged files unchanged: " + unchanged +
                "\n" + report.takeLast(18000) +
                "\nFixed Linux initramfs only; no disk, network, Wine, X11 or Android policy changes."
        } catch (error: Exception) {
            return "LINUX GUEST BOOT — fixed offline diagnostic\nPLAYFORGE_ANDROID_LINUX_GUEST_BOOT_FAILED: " +
                (error.message ?: error.javaClass.simpleName)
        } finally {
            synchronized(linuxBootLock) {
                process?.destroyForcibly()
                if (linuxBootProcess === process) linuxBootProcess = null
            }
            workspace?.delete()
        }
    }

    private fun auditWineIntegration(): Map<String, Any> {
        val base = filesDir.canonicalFile
        val native = File(applicationInfo.nativeLibraryDir).canonicalFile
        fun present(parent: File, relative: String, directory: Boolean = false): Boolean {
            return try {
                val file = File(parent, relative)
                file.canonicalPath == file.absolutePath &&
                    (if (directory) file.isDirectory else file.isFile && file.length() > 0)
            } catch (_: Exception) { false }
        }
        val nativeArchive = present(base, "wine11-native-prefix-data/wine11-android-arm64-prefix-data.zip")
        val nativeLayout = present(base, "wine11-native-prefix-data/verified-inert-layout", true)
        val nativeComponents = listOf("libplayforge_native_wineserver.so", "libplayforge_native_wine.so",
            "libplayforge_native_ntdll.so", "libplayforge_native_memory_probe.so")
        val candidateArchive = present(base, "wine11-candidate-quarantine/wine11-independent-candidate.zip")
        val candidateLayout = present(base, "wine11-candidate-quarantine/inert-layout-v1", true)
        val supplements = listOf("nested-quarantine", "base-supplement-arm64", "base-supplement-amd64")
        val hostBox = present(base, "runtimes/linux-host/rootfs-arm64/usr/local/bin/box64")
        val bridgeComponents = listOf("libproot.so", "libproot-loader.so")
        fun state(value: Boolean): String = if (value) "PRESENT (unverified)" else "MISSING OR REDIRECTED"
        val nativePresent = nativeComponents.all { present(native, it) }
        val bridgePresent = bridgeComponents.all { present(native, it) } && hostBox &&
            supplements.all { present(base, "wine11-candidate-quarantine/" + it, true) }
        val lines = mutableListOf("WINE 11 INTEGRATION INVENTORY — read only",
            "Android SDK: " + Build.VERSION.SDK_INT,
            "ABI: " + Build.SUPPORTED_ABIS.joinToString(", "),
            "Host page size: " + android.system.Os.sysconf(android.system.OsConstants._SC_PAGESIZE),
            "Available app storage bytes: " + base.usableSpace,
            "Native ARM64 archive: " + state(nativeArchive),
            "Native ARM64 staged layout: " + state(nativeLayout))
        nativeComponents.forEach { lines.add(it + ": " + state(present(native, it))) }
        lines.add("Box64 candidate archive: " + state(candidateArchive))
        lines.add("Box64 inert layout: " + state(candidateLayout))
        supplements.forEach { lines.add(it + ": " + state(present(base, "wine11-candidate-quarantine/" + it, true))) }
        lines.add("Linux-host Box64: " + state(hostBox))
        bridgeComponents.forEach { lines.add(it + ": " + state(present(native, it))) }
        lines.add("Native next action: " + when {
            !nativePresent -> "Check packaged native components."
            !nativeArchive -> "Import reviewed native ARM64 data."
            !nativeLayout -> "Verify and stage native ARM64 data."
            else -> "Run Native Windows readiness preflight manually."
        })
        lines.add("Box64 next action: " + when {
            !candidateArchive -> "Import reviewed Wine 11 candidate."
            !candidateLayout || !bridgePresent -> "Verify required candidate files and bridge components."
            else -> "Run guest mprotect audit manually."
        })
        lines.add("PLAYFORGE_WINE_INTEGRATION_INVENTORY_OK")
        lines.add("Presence is not integrity or execution readiness. No Wine, WineBoot, X11, QEMU guest or external executable started. No security policy changes.")
        return mapOf("status" to "inventory_only", "message" to lines.joinToString("\n"))
    }

    private fun auditRuntime(): Map<String, Any> {
        val entries = listOf(
            Triple("runtimes/linux-host/debian12-arm64.tar.zst", 598917274L, "0a1543bfcad585f18d7eeb275125cb7269e344760f8332cfb42c2986b41294f6"),
            Triple("runtimes/wine/debian12-amd64.tar.zst", 251176461L, "cab8f793ed9dbc9e6ad69d54f1bf9bdfa69ff88f55f4b5556ae871bbb44a6364"),
            Triple("runtimes/x11/x11-arm64.tar.zst", 632605646L, "fb5853fa25a3c0b71580e648aa1c0477ab0a844e3fe4bbb721f288be6283fc83")
        )
        val lines = mutableListOf("READ ONLY — no runtime execution")
        lines.add("SECURITY REVIEW: only explicit pinned diagnostics including the fixed headless Wine 11 prefix probe are available; arbitrary execution and X11 remain suspended. Archive integrity does not establish runtime safety.")
        lines.add("PLAYFORGE_LIMITED_RUNTIME_REVIEW: metadata, inert file operations and explicit fixed probes including Wine 11 headless prefix only.")
        val nativeNames = File(applicationInfo.nativeLibraryDir).list()?.filter { name ->
            name.contains("box64", ignoreCase = true) || name.contains("proot", ignoreCase = true)
        }?.sorted()
        lines.add("Packaged Box64/PRoot entries: " + (nativeNames?.joinToString(", ")?.ifEmpty { "none" } ?: "directory unavailable"))
        lines.add("X11 static review: compare reference hashes and link metadata below. Android warning origin remains unresolved.")
        val packageInfo = packageManager.getPackageInfo(packageName, 0)
        lines.add("APK version: ${packageInfo.versionName} (${if (Build.VERSION.SDK_INT >= 28) packageInfo.longVersionCode else packageInfo.versionCode.toLong()})")
        // Read only Android's own retained exit records for this application.
        // Do not request system log access, trace files, or other applications' data.
        lines.add("Android SDK: " + Build.VERSION.SDK_INT)
        if (Build.VERSION.SDK_INT >= 30) {
            try {
                val manager = getSystemService(android.app.ActivityManager::class.java)
                val records = manager.getHistoricalProcessExitReasons(packageName, 0, 10)
                lines.add("Android own-app historical exit records: " + records.size)
                for (record in records) {
                    // Descriptions are system-provided diagnostics, not proof of a security event.
                    val description = record.description?.replace(Regex("[\\p{Cntrl}]"), " ")?.take(500)
                        ?.ifBlank { "(not supplied)" } ?: "(not supplied)"
                    val processName = record.processName?.replace(Regex("[\\p{Cntrl}]"), " ")?.take(200)
                        ?: "(unknown)"
                    lines.add("Exit record: time=" + java.util.Date(record.timestamp) +
                        " reason=" + record.reason + " status=" + record.status +
                        " importance=" + record.importance)
                    lines.add("  process=" + processName + " pid=" + record.pid)
                    lines.add("  Android description=" + description)
                }
                lines.add("Descriptions are reported by Android; review before sharing. No trace files or other-app history collected.")
                lines.add("Exit records are limited to retained app process history; absence does not exclude a system security incident.")
            } catch (error: Exception) {
                lines.add("Android own-app exit history unavailable: " + error.javaClass.simpleName)
            }
        } else {
            lines.add("Android own-app exit history unavailable before API 30")
        }
        val checkpoints = diagnosticJournal()
        lines.add("Local app diagnostic checkpoints: " + checkpoints.size)
        lines.add("Checkpoints record lifecycle and approved probe requests/returns only; availableMiB is system available memory, heapUsedMiB is Java heap usage, not total native memory.")
        lines.addAll(checkpoints.map { "Checkpoint: " + it })
        lines.add("No background sampling; an abrupt exit may not leave a final checkpoint. Older incidents cannot be reconstructed.")
        val base = filesDir.canonicalFile
        for ((relative, size, expected) in entries) {
            val file = File(base, relative)
            if (file.canonicalPath != File(base, relative).absolutePath || !file.isFile) {
                lines.add("$relative: missing or redirected")
                continue
            }
            val digest = MessageDigest.getInstance("SHA-256")
            file.inputStream().use { input ->
                val buffer = ByteArray(65536)
                while (true) {
                    val count = input.read(buffer)
                    if (count < 0) break
                    digest.update(buffer, 0, count)
                }
            }
            val actual = digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
            lines.add("$relative: " + if (file.length() == size && actual == expected) "MATCH" else "MISMATCH")
            lines.add("SHA256: $actual")
        }
        for (relative in listOf("runtimes/linux-host/rootfs-arm64.complete", "runtimes/wine/rootfs-bookworm-4.complete", "runtimes/x11/rootfs-arm64.complete")) {
            val file = File(base, relative)
            lines.add("$relative: " + if (file.canonicalPath == file.absolutePath && file.isFile) "present" else "missing or redirected")
        }
        // Read-only inventory: never follow symbolic links or open special files.
        for (relative in listOf("runtimes/linux-host/rootfs-arm64", "runtimes/wine/rootfs-bookworm-4", "runtimes/x11/rootfs-arm64")) {
            val root = File(base, relative)
            if (root.canonicalPath != root.absolutePath || !root.isDirectory) {
                lines.add("$relative: missing or redirected")
                continue
            }
            var regular = 0L
            var directories = 0L
            var links = 0L
            var absoluteLinks = 0L
            var lexicalEscapes = 0L
            val linkExamples = mutableListOf<String>()
            val linkTargets = mutableMapOf<String, String>()
            val entryTypes = mutableMapOf<String, Int>()
            var special = 0L
            var errors = 0L
            var executable = 0L
            val pending = java.util.ArrayDeque<File>()
            pending.add(root)
            while (!pending.isEmpty()) {
                val entry = pending.removeLast()
                try {
                    val stat = android.system.Os.lstat(entry.absolutePath)
                    val mode = stat.st_mode
                    val guestPath = entry.absolutePath.removePrefix(root.absolutePath).trimStart('/')
                    entryTypes[guestPath] = mode
                    when {
                        android.system.OsConstants.S_ISLNK(mode) -> {
                            links++
                            val target = android.system.Os.readlink(entry.absolutePath)
                            if (target.startsWith("/")) absoluteLinks++
                            val relativeEntry = entry.absolutePath.removePrefix(root.absolutePath + "/")
                            linkTargets[relativeEntry] = target
                            val components = java.util.ArrayDeque<String>()
                            if (!target.startsWith("/")) {
                                relativeEntry.substringBeforeLast("/", "").split("/").filter { it.isNotEmpty() }.forEach { components.addLast(it) }
                            }
                            var escapes = false
                            for (part in target.split("/")) {
                                when (part) {
                                    "", "." -> Unit
                                    ".." -> if (components.isEmpty()) escapes = true else components.removeLast()
                                    else -> components.addLast(part)
                                }
                            }
                            if (escapes) {
                                lexicalEscapes++
                                if (linkExamples.size < 20) linkExamples.add("$relativeEntry -> $target")
                            }
                        }
                        android.system.OsConstants.S_ISDIR(mode) -> {
                            directories++
                            val children = entry.listFiles()
                            if (children == null) errors++ else children.forEach { pending.add(it) }
                        }
                        android.system.OsConstants.S_ISREG(mode) -> {
                            regular++
                            if ((mode and 73) != 0) executable++
                        }
                        else -> special++
                    }
                } catch (error: Exception) { errors++ }
            }
            lines.add("$relative: files=$regular directories=$directories symlinks=$links absoluteLinks=$absoluteLinks executable=$executable special=$special errors=$errors")
            lines.add("$relative: lexical root escapes=$lexicalEscapes (guest-root interpretation; no link traversal)")
            linkExamples.forEach { lines.add("lexical escape example: $it") }
            val referenceName = when {
                relative.contains("linux-host") -> "linux-host"
                relative.contains("wine") -> "wine"
                else -> "x11"
            }
            val expectedLinks = mutableMapOf<String, String>()
            var hardLinks = 0
            var hardSameInode = 0
            var hardSeparate = 0
            var hardMissingOrInvalid = 0
            var referenceErrors = 0
            try {
                assets.open("reference/$referenceName.links.jsonl").bufferedReader().useLines { rows ->
                    rows.forEach { row ->
                        try {
                            val item = org.json.JSONObject(row)
                            val path = item.getString("path").removePrefix("./")
                            val target = item.getString("target")
                            fun valid(p: String) = p.isNotEmpty() && !p.startsWith("/") && p.split('/').none { it == ".." || it == "." || it.isEmpty() }
                            check(valid(path))
                            when (item.getString("kind")) {
                                "symlink" -> check(expectedLinks.put(path, target) == null)
                                "hardlink" -> {
                                    hardLinks++
                                    val destination = target.removePrefix("./")
                                    if (!valid(destination) || entryTypes[path]?.let { android.system.OsConstants.S_ISREG(it) } != true ||
                                        entryTypes[destination]?.let { android.system.OsConstants.S_ISREG(it) } != true) {
                                        hardMissingOrInvalid++
                                    } else {
                                        val a = File(root, path)
                                        val b = File(root, destination)
                                        if (a.canonicalPath != a.absolutePath || b.canonicalPath != b.absolutePath) {
                                            hardMissingOrInvalid++
                                        } else {
                                            val sa = android.system.Os.lstat(a.absolutePath)
                                            val sb = android.system.Os.lstat(b.absolutePath)
                                            if (sa.st_dev == sb.st_dev && sa.st_ino == sb.st_ino) hardSameInode++ else hardSeparate++
                                            lines.add("$referenceName archive hardlink: $path -> $destination")
                                        }
                                    }
                                }
                                else -> referenceErrors++
                            }
                        } catch (error: Exception) { referenceErrors++ }
                    }
                }
            } catch (error: Exception) { referenceErrors++ }
            val missingLinks = expectedLinks.keys - linkTargets.keys
            val extraLinks = linkTargets.keys - expectedLinks.keys
            val changedLinks = expectedLinks.keys.intersect(linkTargets.keys).filter { expectedLinks[it] != linkTargets[it] }
            lines.add("$referenceName archive symlink comparison: expected=${expectedLinks.size} matched=${expectedLinks.size - missingLinks.size - changedLinks.size} missing=${missingLinks.size} extra=${extraLinks.size} different=${changedLinks.size} errors=$referenceErrors")
            (missingLinks + extraLinks + changedLinks).take(20).forEach { lines.add("archive symlink difference: $it") }
            lines.add("$referenceName archive hardlink comparison: expected=$hardLinks sameInode=$hardSameInode separateInode=$hardSeparate missingOrInvalid=$hardMissingOrInvalid errors=$referenceErrors (separate inode content not verified here)")
            val outcomes = mutableMapOf<String, Int>()
            val chainExamples = mutableListOf<String>()
            for ((source, target) in linkTargets) {
                val resolved = java.util.ArrayDeque<String>()
                val todo = java.util.ArrayDeque<String>()
                if (!target.startsWith("/")) source.substringBeforeLast("/", "").split("/").filter { it.isNotEmpty() }.forEach { resolved.addLast(it) }
                target.split("/").forEach { todo.addLast(it) }
                var hops = 1
                var outcome = "resolved"
                while (todo.isNotEmpty()) {
                    val part = todo.removeFirst()
                    if (part.isEmpty() || part == ".") continue
                    if (part == "..") {
                        if (resolved.isEmpty()) { outcome = "root-clamp"; break }
                        resolved.removeLast()
                        continue
                    }
                    val candidate = (resolved.toList() + part).joinToString("/")
                    val next = linkTargets[candidate]
                    if (next != null) {
                        if (++hops > 40) { outcome = "hop-limit"; break }
                        if (next.startsWith("/")) resolved.clear()
                        next.split("/").asReversed().forEach { todo.addFirst(it) }
                    } else {
                        val type = entryTypes[candidate]
                        if (type == null) { outcome = "missing-target"; break }
                        if (todo.isNotEmpty() && !android.system.OsConstants.S_ISDIR(type)) { outcome = "not-directory"; break }
                        resolved.addLast(part)
                    }
                }
                outcomes[outcome] = (outcomes[outcome] ?: 0) + 1
                if (outcome != "resolved" && chainExamples.size < 20) chainExamples.add("$source -> $target: $outcome")
            }
            lines.add("$relative: virtual link chain audit: " + outcomes.toSortedMap().entries.joinToString(" ") { "${it.key}=${it.value}" })
            chainExamples.forEach { lines.add("virtual link example: $it") }
            lines.add("Virtual inventory only; missing targets may require guest mounts. No filesystem link traversal.")
        }
        lines.add("Inventory stage: absolute Linux links may be legitimate. Reference comparison follows.")
        for ((name, relative) in listOf("linux-host" to "runtimes/linux-host/rootfs-arm64", "wine" to "runtimes/wine/rootfs-bookworm-4", "x11" to "runtimes/x11/rootfs-arm64")) {
            val root = File(base, relative)
            if (root.canonicalPath != root.absolutePath || !root.isDirectory) {
                lines.add("$name reference comparison: root missing or redirected")
                continue
            }
            var matched = 0
            var missing = 0
            var different = 0
            var skipped = 0
            var errors = 0
            val examples = mutableListOf<String>()
            val referencePaths = mutableSetOf<String>()
            val referenceHashes = mutableMapOf<String, MutableList<String>>()
            assets.open("reference/$name.jsonl").bufferedReader().useLines { rows ->
                rows.forEach { row ->
                    try {
                        val item = org.json.JSONObject(row)
                        val path = item.getString("path").removePrefix("./")
                        referencePaths.add(path)
                        if (path.startsWith("/") || path.split('/').any { it == ".." || it.isEmpty() }) {
                            skipped++
                        } else {
                            val file = File(root, path)
                            if (file.canonicalPath != file.absolutePath) {
                                skipped++
                            } else if (!file.exists()) {
                                missing++
                                if (examples.size < 8) examples.add("missing: $path")
                            } else if (!android.system.OsConstants.S_ISREG(android.system.Os.lstat(file.absolutePath).st_mode)) {
                                skipped++
                            } else {
                                val digest = MessageDigest.getInstance("SHA-256")
                                file.inputStream().use { input ->
                                    val buffer = ByteArray(65536)
                                    while (true) {
                                        val count = input.read(buffer)
                                        if (count < 0) break
                                        digest.update(buffer, 0, count)
                                    }
                                }
                                val actual = digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
                                if (actual == item.getString("sha256") && file.length() == item.getLong("size")) {
                                    matched++
                                    referenceHashes.getOrPut(actual) { mutableListOf() }.add(path)
                                }
                                else {
                                    different++
                                    if (examples.size < 8) examples.add("different: $path")
                                }
                            }
                        }
                    } catch (error: Exception) { errors++ }
                }
            }
            lines.add("$name reference comparison: matched=$matched missing=$missing different=$different skipped=$skipped errors=$errors")
            lines.addAll(examples)
            val pending = java.util.ArrayDeque<File>()
            pending.add(root)
            var extra = 0
            var inventoryErrors = 0
            while (!pending.isEmpty()) {
                val entry = pending.removeLast()
                try {
                    val mode = android.system.Os.lstat(entry.absolutePath).st_mode
                    if (android.system.OsConstants.S_ISDIR(mode)) {
                        val children = entry.listFiles()
                        if (children == null) inventoryErrors++ else children.forEach { pending.add(it) }
                    } else if (android.system.OsConstants.S_ISREG(mode)) {
                        val relativePath = entry.relativeTo(root).invariantSeparatorsPath
                        if (!referencePaths.contains(relativePath)) {
                            extra++
                            if (extra <= 30) {
                                val stat = android.system.Os.lstat(entry.absolutePath)
                                val digest = MessageDigest.getInstance("SHA-256")
                                if (entry.canonicalPath == entry.absolutePath && stat.st_size <= 67108864L) {
                                    entry.inputStream().use { input ->
                                        val buffer = ByteArray(65536)
                                        var remaining = stat.st_size
                                        while (remaining > 0) {
                                            val count = input.read(buffer, 0, minOf(buffer.size.toLong(), remaining).toInt())
                                            check(count > 0) { "Unexpected end of extra file" }
                                            digest.update(buffer, 0, count)
                                            remaining -= count
                                        }
                                        check(input.read() == -1) { "Extra file changed during audit" }
                                    }
                                    val hash = digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
                                    lines.add("$name unlisted regular file: $relativePath size=${stat.st_size} mode=${(stat.st_mode and 511).toString(8)} links=${stat.st_nlink} SHA256=$hash")
                                    val candidates = referenceHashes[hash].orEmpty()
                                    lines.add("$name extra content matches: $relativePath -> " + if (candidates.isEmpty()) "none" else candidates.take(8).joinToString(", "))
                                } else {
                                    lines.add("$name unlisted regular file: $relativePath hash skipped (size or redirected path)")
                                }
                            }
                        }
                    }
                } catch (error: Exception) { inventoryErrors++ }
            }
            lines.add("$name unlisted regular files=$extra inventoryErrors=$inventoryErrors (may include archive hard links)")

        }
        lines.add("Regular archive files compared; extra-file hashes are diagnostic only. Link metadata comparison is diagnostic only; runtime safety is not verified.")
        lines.add("Archive matches do not establish extracted file integrity or safety.")
        return mapOf("status" to "audit complete", "message" to lines.joinToString("\n"))
    }

    // Minimal static Linux x86-64 ELF: exit(42), no external libraries.
    // Fixed bundled ELF, no user-supplied executable or shell command.
    private fun testPinnedX86Guest(): String {
        var process: Process? = null
        var workspace: File? = null
        return try {
            fun hash(file: File): String {
                val digest = MessageDigest.getInstance("SHA-256")
                file.inputStream().use { input ->
                    val buffer = ByteArray(65536)
                    while (true) {
                        val n = input.read(buffer)
                        if (n < 0) break
                        digest.update(buffer, 0, n)
                    }
                }
                return digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
            }
            val box = File(applicationInfo.nativeLibraryDir, "libbox64.so")
            check(box.isFile && box.canonicalPath == box.absolutePath && box.length() == 27513208L &&
                hash(box) == "4ee6cb1356c038002e79f13760243ec6ed9c8d223a7ee2d5a908c80de853a46c") { "Box64 integrity failure" }
            val expected = assets.open("diagnostic/x86-probe.sha256").bufferedReader().use { it.readLine() }.trim()
            check(expected.matches(Regex("[0-9a-f]{64}"))) { "Invalid probe reference" }
            val dir = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "x86-fixed-").toFile()
            workspace = dir
            val guest = File(dir, "probe.elf")
            assets.open("diagnostic/x86-probe.elf").use { input ->
                guest.outputStream().use { out ->
                    val buffer = ByteArray(4096)
                    var size = 0
                    while (true) {
                        val n = input.read(buffer)
                        if (n < 0) break
                        size += n
                        check(size <= 65536) { "Probe size limit" }
                        out.write(buffer, 0, n)
                    }
                }
            }
            check(hash(guest) == expected) { "Probe SHA256 mismatch" }
            check(guest.setExecutable(true, true) && guest.canExecute()) { "Guest file mode unavailable" }
            val builder = ProcessBuilder(box.absolutePath, guest.absolutePath)
                .directory(dir).redirectErrorStream(true)
            val env = builder.environment()
            env.keys.filter { it.startsWith("BOX64_") || it.startsWith("LD_") }.toList().forEach { env.remove(it) }
            env["HOME"] = dir.absolutePath
            env["TMPDIR"] = dir.absolutePath
            env["LC_ALL"] = "C"
            val child = builder.start()
            process = child
            child.outputStream.close()
            val bytes = java.io.ByteArrayOutputStream()
            val overflow = java.util.concurrent.atomic.AtomicBoolean(false)
            val readFailed = java.util.concurrent.atomic.AtomicBoolean(false)
            val reader = Thread {
                try {
                    child.inputStream.use { input ->
                        val buffer = ByteArray(1024)
                        while (true) {
                            val n = input.read(buffer)
                            if (n < 0) break
                            if (bytes.size() + n > 8192) { overflow.set(true); child.destroyForcibly(); break }
                            bytes.write(buffer, 0, n)
                        }
                    }
                } catch (_: Exception) { readFailed.set(true) }
            }
            reader.isDaemon = true
            reader.start()
            val finished = child.waitFor(10, TimeUnit.SECONDS)
            if (!finished) child.destroyForcibly()
            reader.join(1000)
            check(finished && !reader.isAlive && !overflow.get() && !readFailed.get()) { "Probe timed out or output unavailable" }
            val output = bytes.toString("UTF-8").trim()
            val exit = child.exitValue()
            val ok = exit == 42 && output.lineSequence().any { it.trim() == "PLAYFORGE_X86_64_ARITHMETIC_OK" }
            (if (ok) "PLAYFORGE_X86_64_EXEC_OK" else "PLAYFORGE_X86_64_EXEC_FAILED") +
                "\nExit code: " + exit + "\nProbe SHA256: " + expected + "\nOutput:\n" + output +
                "\nFixed static guest only; no PRoot, Wine or X11 execution. Dynarec mode not independently verified."
        } catch (error: Exception) {
            "PLAYFORGE_X86_64_EXEC_FAILED: " + (error.message ?: error.javaClass.simpleName)
        } finally {
            process?.destroyForcibly()
            workspace?.let { File(it, "probe.elf").delete(); it.delete() }
        }
    }

    private fun testX86Guest(): Map<String, Any> {
        val guest = File.createTempFile("x86-guest-", ".elf", cacheDir)
        val output = File.createTempFile("x86-output-", ".txt", cacheDir)
        try {
            val code = byteArrayOf(0xb8.toByte(), 60, 0, 0, 0, 0xbf.toByte(), 42, 0, 0, 0, 0x0f, 0x05)
            val elf = java.nio.ByteBuffer.allocate(120 + code.size).order(java.nio.ByteOrder.LITTLE_ENDIAN)
            elf.put(byteArrayOf(0x7f, 69, 76, 70, 2, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0))
            elf.putShort(2).putShort(62).putInt(1).putLong(0x400078L)
            elf.putLong(64).putLong(0).putInt(0).putShort(64).putShort(56)
            elf.putShort(1).putShort(0).putShort(0).putShort(0)
            elf.putInt(1).putInt(5).putLong(0).putLong(0x400000L).putLong(0x400000L)
            elf.putLong(elf.capacity().toLong()).putLong(elf.capacity().toLong()).putLong(4096)
            elf.put(code)
            guest.writeBytes(elf.array())
            if (!guest.setExecutable(true, true) || !guest.canExecute()) {
                throw IllegalStateException("Guest executable permission could not be set")
            }
            val process = ProcessBuilder(File(applicationInfo.nativeLibraryDir, "libbox64.so").absolutePath, guest.absolutePath)
                .redirectErrorStream(true).redirectOutput(output).start()
            val finished = process.waitFor(20, TimeUnit.SECONDS)
            if (!finished) process.destroyForcibly()
            val exit = if (finished) process.exitValue() else -1
            return mapOf("name" to "x86_64 guest (expected exit 42)", "exitCode" to exit,
                "status" to if (exit == 42) "success" else "failed",
                "output" to output.readText().take(4000))
        } catch (error: Exception) {
            return mapOf("name" to "x86_64 guest", "exitCode" to -1, "status" to "failed", "output" to error.toString())
        } finally {
            guest.delete()
            output.delete()
        }
    }

    // Inspect the existing failed prefix; never run Wine or create another workspace.
    private fun auditWine11PrefixMemory(): String {
        val lines = mutableListOf("WINE 11 MEMORY AUDIT — no guest execution")
        try {
            val page = android.system.Os.sysconf(android.system.OsConstants._SC_PAGESIZE)
            check(page in 4096L..65536L) { "Unexpected host page size: " + page }
            lines.add("Android page size: " + page)
            lines.add("Android target SDK: " + applicationInfo.targetSdkVersion)
            fun flags(label: String, file: File) {
                val stat = android.system.Os.statvfs(file.absolutePath)
                lines.add(label + " mount flags=0x" + stat.f_flag.toString(16) +
                    " noexec=" + ((stat.f_flag and android.system.OsConstants.ST_NOEXEC.toLong()) != 0L))
            }
            flags("App cache", cacheDir)
            flags("App files", filesDir)
            val cache = cacheDir.canonicalFile
            val workspace = cache.listFiles()?.filter {
                it.name.matches(Regex("wine11-prefix-[0-9]+")) &&
                    it.canonicalPath == it.absolutePath && it.isDirectory
            }?.maxByOrNull { it.lastModified() }
            if (workspace == null) {
                lines.add("PLAYFORGE_WINE11_MEMORY_AUDIT_INCOMPLETE: No retained prefix diagnostic workspace")
                return lines.joinToString("\n")
            }
            lines.add("Workspace: " + workspace.name)
            val root = File(workspace, "root")
            check(root.isDirectory && root.canonicalPath == root.absolutePath)
            flags("Workspace root", root)
            // lstat each path component; never traverse a guest symlink.
            fun inspect(relative: String): File? {
                var file = root
                val parts = relative.split("/")
                for ((index, part) in parts.withIndex()) {
                    file = File(file, part)
                    val stat = try { android.system.Os.lstat(file.absolutePath) }
                    catch (e: android.system.ErrnoException) {
                        lines.add(relative + ": lstat " + part + " errno=" + e.errno)
                        return null
                    }
                    if (android.system.OsConstants.S_ISLNK(stat.st_mode)) {
                        val target = android.system.Os.readlink(file.absolutePath)
                        lines.add(relative + ": symbolic link at " + part + " -> " + target.take(512) + " (not followed)")
                        return null
                    }
                    if (index < parts.lastIndex && !android.system.OsConstants.S_ISDIR(stat.st_mode)) {
                        lines.add(relative + ": non-directory parent " + part)
                        return null
                    }
                    if (index == parts.lastIndex) {
                        lines.add(relative + ": mode=" + stat.st_mode.toString(8) + " bytes=" + stat.st_size)
                        return if (android.system.OsConstants.S_ISREG(stat.st_mode)) file else null
                    }
                }
                return null
            }
            for (path in listOf("home/prefix/system.reg", "home/prefix/user.reg",
                "home/prefix/drive_c/windows/system32/ntdll.dll", "home/prefix/drive_c/windows/system32/kernel32.dll",
                "home/prefix/drive_c/windows/system32/cmd.exe", "home/prefix/drive_c/windows/syswow64/ntdll.dll")) inspect(path)
            val relative = "wine-wow64/lib/wine/x86_64-windows/ntdll.dll"
            val source = inspect(relative) ?: error("Reviewed ntdll source is missing")
            val inventory = File(wineCandidateDirectory(), "nested-quarantine/inventory.tsv")
            check(inventory.isFile && inventory.canonicalPath == inventory.absolutePath)
            val pins = mutableListOf<Pair<Long,String>>()
            inventory.bufferedReader().useLines { rows ->
                rows.forEach { row ->
                    val v = row.split("\t")
                    if (v.size == 5 && v[0] == "file" && v[1] == "wine" && v[2] == relative)
                        pins.add(v[3].toLong() to v[4])
                }
            }
            val pin = pins.single()
            check(pin.first == source.length() && pin.first in page..67108864L && pin.second.matches(Regex("[0-9a-f]{64}"))) { "Invalid DLL reference" }
            val md = MessageDigest.getInstance("SHA-256")
            source.inputStream().use { input ->
                val buf = ByteArray(65536)
                while (true) { val n = input.read(buf); if (n < 0) break; md.update(buf, 0, n) }
            }
            val digest = md.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
            check(digest == pin.second) { "DLL reference mismatch" }
            lines.add("Source ntdll SHA256: " + digest)
            java.io.RandomAccessFile(source, "r").use { pe ->
                fun u16(): Int = java.lang.Short.toUnsignedInt(java.lang.Short.reverseBytes(pe.readShort()))
                fun u32(): Long = java.lang.Integer.toUnsignedLong(java.lang.Integer.reverseBytes(pe.readInt()))
                check(u16() == 0x5a4d)
                pe.seek(60); val offset = u32()
                check(offset in 64L..(pe.length()-64))
                pe.seek(offset); check(u32() == 0x4550L)
                val machine = u16(); val sections = u16()
                pe.seek(offset+20); val optionalSize = u16()
                pe.seek(offset+24); val magic = u16()
                check(machine == 0x8664 && magic == 0x20b && sections in 1..96 && optionalSize >= 40)
                pe.seek(offset+24+32); val sectionAlign = u32(); val fileAlign = u32()
                lines.add("PE machine=0x" + machine.toString(16) + " section alignment=" + sectionAlign + " file alignment=" + fileAlign)
                lines.add("PE section alignment below host page: " + (sectionAlign < page))
                val table = offset+24+optionalSize
                check(table+sections*40L <= pe.length())
                for(i in 0 until sections) {
                    pe.seek(table+i*40L)
                    val name = ByteArray(8); pe.readFully(name)
                    val sectionName = String(name, Charsets.US_ASCII).trimEnd('\u0000')
                    val virtualSize=u32(); val rva=u32(); val rawSize=u32(); val rawOffset=u32()
                    pe.skipBytes(12); val characteristics=u32()
                    if ((characteristics and 0x20000000L) != 0L)
                        lines.add("Executable PE section " + sectionName + " RVA=" + rva + " raw offset=" + rawOffset + " raw size=" + rawSize + " virtual size=" + virtualSize + " host-page-aligned=" + (rva%page==0L && rawOffset%page==0L))
                }
            }
            // Ask the OS for an ordinary file-backed mapping; never call into it.
            // A refusal is reported as-is. No alternate mapping or security-policy change.
            val fd = android.system.Os.open(source.absolutePath,
                android.system.OsConstants.O_RDONLY or android.system.OsConstants.O_NOFOLLOW, 0)
            try {
                for ((label, prot) in listOf("READ" to android.system.OsConstants.PROT_READ,
                    "READ_EXEC" to (android.system.OsConstants.PROT_READ or android.system.OsConstants.PROT_EXEC))) {
                    try {
                        val addr = android.system.Os.mmap(0, page, prot, android.system.OsConstants.MAP_PRIVATE, fd, 0)
                        try { lines.add("ntdll file-backed mmap " + label + ": permitted (not executed)") }
                        finally { android.system.Os.munmap(addr,page) }
                    } catch (e: android.system.ErrnoException) {
                        lines.add("ntdll file-backed mmap " + label + ": errno=" + e.errno + " " + android.system.Os.strerror(e.errno))
                    }
                }
            } finally { android.system.Os.close(fd) }
            lines.add("PLAYFORGE_WINE11_MEMORY_AUDIT_OK")
        } catch (e: Exception) { lines.add("PLAYFORGE_WINE11_MEMORY_AUDIT_FAILED: " + (e.message ?: e.javaClass.simpleName)) }
        lines.add("No guest execution, no file modification, no permission change. Android mapping result alone does not prove guest mprotect compatibility.")
        return lines.joinToString("\n")
    }

    private fun testWine11VersionBridge(): String {
        return runWine11Diagnostic(false)
    }

    // A failed or incomplete capability test must never trigger full prefix staging.
    private fun runWine11PrefixWithMemoryGate(): String {
        val report = runWine11Diagnostic(false, true)
        val markers = report.lineSequence().map { it.trim() }.toSet()
        val allowed = markers.contains("PLAYFORGE_WINE11_GUEST_MEMORY_AUDIT_COMPLETE") &&
            markers.contains("PLAYFORGE_GUEST_MPROTECT_BOTH_PERMITTED") &&
            !markers.contains("PLAYFORGE_GUEST_MPROTECT_REFUSED_OR_FAILED")
        if (!allowed) return "WINE 11 PREFIX — memory compatibility preflight\n" + report +
            "\nPLAYFORGE_WINE11_PREFIX_BLOCKED_MEMORY\n" +
            "Current memory compatibility is unsupported or unverified. No full prefix workspace created; WineBoot not started. Android security policy unchanged."
        return runWine11Diagnostic(true)
    }

    private fun runWine11Diagnostic(prefixMode: Boolean, memoryOnly: Boolean = false): String {
        val lines = mutableListOf(if (memoryOnly) "WINE 11 GUEST MEMORY — fixed mapping diagnostic" else if (prefixMode) "WINE 11 PREFIX — private headless diagnostic" else "WINE 11 BRIDGE — fixed version-only diagnostic")
        return try {
            fun sha(file: File): String {
                val md = MessageDigest.getInstance("SHA-256")
                file.inputStream().use { input ->
                    val buf = ByteArray(65536)
                    while (true) { val n = input.read(buf); if (n < 0) break; md.update(buf, 0, n) }
                }
                return md.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
            }
            val native = File(applicationInfo.nativeLibraryDir)
            fun pin(name: String, size: Long, digest: String): File {
                val file = File(native, name)
                check(file.isFile && file.canonicalPath == file.absolutePath && file.length() == size && sha(file) == digest) { "Native integrity failure: " + name }
                return file
            }
            val proot = pin("libproot.so", 213368L, "297abc237247682a84a3fd4283b28f69506502b4b852faf71fd726fb5d955d60")
            val loader = pin("libproot-loader.so", 5560L, "de0ace1adc76ab0555b3dbbfbff0e78c1ac14017b255262707867aea70c49437")
            val host = File(filesDir.canonicalFile, "runtimes/linux-host/rootfs-arm64")
            val box = File(host, "usr/local/bin/box64")
            var boxRef: org.json.JSONObject? = null
            assets.open("reference/linux-host.jsonl").bufferedReader().useLines { rows ->
                rows.forEach { row ->
                    val ref = org.json.JSONObject(row)
                    if (ref.getString("path").removePrefix("./") == "usr/local/bin/box64") {
                        check(boxRef == null) { "Duplicate Linux Box64 reference" }
                        boxRef = ref
                    }
                }
            }
            val reference = checkNotNull(boxRef) { "Linux Box64 reference missing" }
            val base = wineCandidateDirectory()
            val workspace = java.nio.file.Files.createTempDirectory(cacheDir.canonicalFile.toPath(), if (prefixMode) "wine11-prefix-" else "wine11-bridge-").toFile()
            if (prefixMode) lines.add("Fresh diagnostic workspace: " + workspace.name)
            val root = File(workspace, "root")
            check(root.mkdir())
            val fixture = File(workspace, "dynamic.elf")
            val expected = assets.open("diagnostic/x86-dynamic.sha256").bufferedReader().use { it.readLine() }.trim()
            check(expected.matches(Regex("[0-9a-f]{64}"))) { "Invalid dynamic fixture pin" }
            assets.open("diagnostic/x86-dynamic.elf").use { input ->
                fixture.outputStream().use { out ->
                    val buf = ByteArray(4096); var total = 0
                    while (true) { val n = input.read(buf); if (n < 0) break; total += n; check(total <= 65536); out.write(buf, 0, n) }
                }
            }
            check(sha(fixture) == expected) { "Dynamic fixture hash mismatch" }
            lines.add(WineVersionWorkspace.prepare(root, File(base, "inert-layout-v1"),
                arrayOf(File(base, "nested-quarantine"), File(base, "base-supplement-arm64"), File(base, "base-supplement-amd64")),
                box, reference.getString("sha256"), reference.getLong("size"), fixture, expected, prefixMode))
            lines.add("PLAYFORGE_WINE11_BRIDGE_WORKSPACE_OK")
            if (prefixMode) lines.add("PLAYFORGE_WINE11_PREFIX_WORKSPACE_OK")
            fun runFixed(label: String, arguments: List<String>, expectedExit: Int, timeoutSeconds: Long = 15, marker: (String) -> Boolean): Boolean {
                val builder = ProcessBuilder(listOf(proot.absolutePath, "-r", root.absolutePath, "-w", "/",
                    "/usr/local/bin/box64") + arguments).directory(workspace).redirectErrorStream(true)
                val env = builder.environment()
                env.keys.filter { it.startsWith("PROOT_") || it.startsWith("BOX64_") || it.startsWith("LD_") || it.startsWith("WINE") }.toList().forEach { env.remove(it) }
                listOf("DISPLAY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS").forEach { env.remove(it) }
                env["PROOT_LOADER"] = loader.absolutePath
                env["PROOT_TMP_DIR"] = workspace.absolutePath
                env.remove("PROOT_NO_SECCOMP")
                env["HOME"] = "/home"
                env["TMPDIR"] = "/tmp"
                env["PATH"] = "/usr/local/bin:/usr/bin:/bin"
                env["LC_ALL"] = "C"
                // Native dlopen uses ARM64 directories; Box64 guest lookup uses AMD64 only.
                env["LD_LIBRARY_PATH"] = "/lib/aarch64-linux-gnu:/usr/lib/aarch64-linux-gnu"
                env["BOX64_LD_LIBRARY_PATH"] = "/lib/x86_64-linux-gnu:/usr/lib/x86_64-linux-gnu:/wine-wow64/lib/wine/x86_64-unix"
                env["BOX64_PATH"] = "/probe:/wine-wow64/bin"
                env["WINEDLLPATH"] = "/wine-wow64/lib/wine/x86_64-unix"
                env["WINEPREFIX"] = if (prefixMode) "/home/prefix" else "/home/version-only"
                if (prefixMode) {
                    env["PATH"] = "/wine-wow64/bin:/usr/local/bin:/usr/bin:/bin"
                    env["BOX64_PATH"] = "/usr/local/bin:/wine-wow64/bin:/probe"
                    env["WINELOADER"] = "/wine-wow64/bin/wine"
                    env["WINESERVER"] = "/wine-wow64/bin/wineserver"
                    env["WINEDLLOVERRIDES"] = "mscoree,mshtml="
                    env["WINEDEBUG"] = "-all,err+all"
                }
                val child = builder.start()
                try {
                    child.outputStream.close()
                    val output = java.io.ByteArrayOutputStream()
                    val overflow = java.util.concurrent.atomic.AtomicBoolean(false)
                    val readFailed = java.util.concurrent.atomic.AtomicBoolean(false)
                    val reader = Thread {
                        try {
                            child.inputStream.use { input ->
                                val buf = ByteArray(1024)
                                while (true) {
                                    val n = input.read(buf); if (n < 0) break
                                    if (output.size() + n > (if (prefixMode) 262144 else 32768)) { overflow.set(true); child.destroyForcibly(); break }
                                    output.write(buf, 0, n)
                                }
                            }
                        } catch (_: Exception) { readFailed.set(true) }
                    }
                    reader.isDaemon = true; reader.start()
                    val finished = child.waitFor(timeoutSeconds, TimeUnit.SECONDS)
                    if (!finished) child.destroyForcibly()
                    reader.join(1000)
                    val complete = finished && !reader.isAlive && !overflow.get() && !readFailed.get()
                    val text = if (reader.isAlive) "" else output.toString("UTF-8").trim()
                    val exit = if (finished) child.exitValue() else -1
                    val plain = text.replace(Regex("\u001b\\[[0-9;]*m"), "")
                    val linkErrors = plain.lineSequence().filter { line ->
                        line.contains("Error initializing native", ignoreCase = true) ||
                        line.contains("Error: loading a needed", ignoreCase = true) ||
                        line.contains("cannot apply R_X86_64_", ignoreCase = true) ||
                        line.contains("Error: relocating", ignoreCase = true)
                    }.count()
                    val virtualErrors = plain.lineSequence().count { line ->
                        line.contains("err:virtual:", ignoreCase = true) ||
                        line.contains("stack overflow", ignoreCase = true) ||
                        line.contains("failed to set", ignoreCase = true) && line.contains("protection", ignoreCase = true)
                    }
                    val ok = complete && exit == expectedExit && marker(plain) && linkErrors == 0 && virtualErrors == 0
                    lines.add(label + " virtual memory errors=" + virtualErrors)
                    lines.add(label + " loader errors=" + linkErrors)
                    lines.add(label + " exit=" + exit + " complete=" + complete + "\n" + (if (prefixMode) text.takeLast(16000) else text))
                    lines.add(label + if (ok) "_OK" else "_FAILED")
                    return ok
                } finally { if (child.isAlive) child.destroyForcibly() }
            }
            if (memoryOnly) {
                val data = File(root, "probe/memory-data.bin")
                check(data.canonicalPath == data.absolutePath && !data.exists())
                fixture.copyTo(data, overwrite = false)
                check(data.setExecutable(false, false) && !data.canExecute() && sha(data) == expected) { "Invalid inert memory test data" }
                val complete = runFixed("PLAYFORGE_GUEST_MEMORY_PROBE", listOf("/probe/dynamic.elf", "--memory-audit", "/probe/memory-data.bin"), 0) {
                    it.lineSequence().any { line -> line.trim() == "PLAYFORGE_GUEST_MEMORY_AUDIT_COMPLETE" }
                }
                check(sha(data) == expected) { "Memory test data changed on disk" }
                lines.add("Data SHA256 unchanged: " + expected)
                lines.add(if (complete) "PLAYFORGE_WINE11_GUEST_MEMORY_AUDIT_COMPLETE" else "PLAYFORGE_WINE11_GUEST_MEMORY_AUDIT_INCOMPLETE")
                lines.add("Memory audit only; no Wine or mapped-byte execution. No policy changes or alternate mapping on refusal.")
                return lines.joinToString("\n")
            }
            val dynamic = runFixed("PLAYFORGE_X86_DYNAMIC", listOf("/probe/dynamic.elf"), 42) {
                it.lineSequence().any { line -> line.trim() == "PLAYFORGE_X86_DYNAMIC_LIBC_OK" } &&
                    it.lineSequence().any { line -> line.trim() == "PLAYFORGE_X86_PTHREAD_LZMA_OK" }
            }
            if (dynamic) {
                val wine = runFixed("PLAYFORGE_WINE11_VERSION", listOf("/wine-wow64/bin/wine", "--version"), 0) {
                    Regex("(?i)\\bwine[- ]11\\.0\\b").containsMatchIn(it)
                }
                if (wine) {
                    val server = runFixed("PLAYFORGE_WINESERVER11_VERSION", listOf("/wine-wow64/bin/wineserver", "--version"), 0) {
                        Regex("(?i)\\b(?:wine|wineserver)[- ]11\\.0\\b").containsMatchIn(it)
                    }
                    if (server) {
                        lines.add("PLAYFORGE_WINE11_BRIDGE_OK")
                        if (prefixMode) {
                            try {
                                val boot = runFixed("PLAYFORGE_WINE11_BOOT", listOf("/wine-wow64/bin/wine", "wineboot.exe", "--init"), 0, 180) { true }
                                if (boot && runFixed("PLAYFORGE_WINE11_SERVER_WAIT", listOf("/wine-wow64/bin/wineserver", "-w"), 0, 60) { true }) {
                                    val prefix = File(root, "home/prefix")
                                    val required = listOf("system.reg", "user.reg",
                                        "drive_c/windows/system32/ntdll.dll", "drive_c/windows/system32/kernel32.dll",
                                        "drive_c/windows/system32/cmd.exe", "drive_c/windows/syswow64/ntdll.dll")
                                    val valid = required.all { path ->
                                        val file = File(prefix, path)
                                        file.isFile && file.length() > 0 && file.canonicalPath == file.absolutePath
                                    }
                                    if (valid) {
                                        lines.add("PLAYFORGE_WINE11_PREFIX_OK")
                                        val cmd = runFixed("PLAYFORGE_WINE11_CMD", listOf("/wine-wow64/bin/wine", "cmd.exe", "/c", "echo PLAYFORGE_WINDOWS_CMD_OK"), 0, 60) {
                                            it.lineSequence().any { line -> line.trim() == "PLAYFORGE_WINDOWS_CMD_OK" }
                                        }
                                        if (cmd) lines.add("PLAYFORGE_WINE11_WINDOWS_PROBE_OK")
                                    } else {
                                        lines.add("PLAYFORGE_WINE11_PREFIX_FAILED: required registry or Windows components absent")
                                        for (path in required) {
                                            val file = File(prefix, path)
                                            lines.add(path + ": " + if (file.canonicalPath == file.absolutePath && file.isFile) "present bytes=" + file.length() else "missing or redirected")
                                        }
                                    }
                                }
                            } finally {
                                runFixed("PLAYFORGE_WINE11_SERVER_STOP", listOf("/wine-wow64/bin/wineserver", "-k"), 0, 15) { true }
                            }
                        }
                    }
                }
            }
            lines.add(if (prefixMode) "Headless fixed commands in a fresh private workspace. No host binds, X11 or arbitrary game execution. Original environments unchanged. PRoot is not a security sandbox." else "Version-only diagnostic. No wineboot, Windows application, host bind or X11 execution. Original environments unchanged.")
            lines.joinToString("\n")
        } catch (error: Exception) {
            lines.add("PLAYFORGE_WINE11_BRIDGE_FAILED: " + (error.message ?: error.javaClass.simpleName))
            lines.joinToString("\n")
        }
    }

    private fun testWineVersionProbe(): String {
        val root = File(filesDir, "runtimes/wine/rootfs-bookworm-4")
        val wine = File(root, "usr/lib/wine/wine64")
        if (!File(root.parentFile, "rootfs-bookworm-4.complete").isFile || !wine.isFile)
            return "PLAYFORGE_WINE_NOT_READY"
        val host = File(filesDir, "runtimes/linux-host/rootfs-arm64")
        if (!File(host.parentFile, "rootfs-arm64.complete").isFile || !File(host, "usr/local/bin/box64").isFile)
            return "PLAYFORGE_LINUX_BOX64_NOT_READY"
        val native = File(applicationInfo.nativeLibraryDir)
        val server = listOf("wineserver64", "wineserver").firstOrNull { File(root, "usr/lib/wine/$it").isFile }
            ?: return "PLAYFORGE_WINESERVER_NOT_READY"
        val wineReport = runWineVersionStage(host, root, native, "wine64", "WINE")
        if (!wineReport.startsWith("PLAYFORGE_WINE_VERSION_OK:")) return wineReport
        val serverReport = runWineVersionStage(host, root, native, server, "WINESERVER")
        if (!serverReport.startsWith("PLAYFORGE_WINESERVER_VERSION_OK:")) return wineReport + "\n\n" + serverReport
        return wineReport + "\n\n" + serverReport + "\n\n" + testWindowsPrefix(host, root, native, server)
    }

    private fun testWindowsPrefix(host: File, root: File, native: File, server: String): String {
        var child: Process? = null
        var log: File? = null
        return try {
            val home = java.nio.file.Files.createTempDirectory(filesDir.toPath(), "windows-probe-").toFile()
            val tmp = File(home, "tmp")
            check(tmp.mkdir())
            val wrapper = File(home, "wineserver")
            wrapper.writeText("#!/bin/sh\nexec /usr/local/bin/box64 /mnt/usr/lib/wine/" + server + " \"\$@\"\n")
            check(wrapper.setExecutable(true, true))
            val output = File.createTempFile("windows-probe-", ".log", cacheDir)
            log = output
            val script = """
                /bin/sh /root/wineserver --version || exit 19
                echo PLAYFORGE_WINESERVER_WRAPPER_OK
                mkdir -p /root/prefix || exit 17
                /bin/sh /root/wineserver -p60 || exit 18
                echo PLAYFORGE_WINESERVER_START_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 wineboot.exe -u
                boot_status=${'$'}?
                echo "WineBoot actual exit: ${'$'}boot_status"
                test "${'$'}boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /bin/sh /root/wineserver -k || exit 25
                /bin/sh /root/wineserver -w || exit 26
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
                "WINEDLLOVERRIDES=mscoree,mshtml=", "/bin/sh", "-c", script)
                .redirectErrorStream(true).redirectOutput(output)
            builder.environment().apply {
                put("PROOT_LOADER", File(native, "libproot-loader.so").absolutePath)
                put("PROOT_TMP_DIR", cacheDir.absolutePath)
                remove("PROOT_NO_SECCOMP")
                remove("LD_LIBRARY_PATH")
                remove("DISPLAY")
                put("HOME", "/root")
                put("TMPDIR", "/tmp")
                put("PATH", "/root:/mnt/usr/lib/wine:/usr/local/bin:/usr/bin:/bin")
            }
            val process = builder.start()
            child = process
            val done = process.waitFor(180, TimeUnit.SECONDS)
            if (!done) process.destroyForcibly()
            val markers = mutableSetOf<String>()
            val tail = StringBuilder()
            output.useLines { lines -> lines.forEach { line ->
                markers.add(line.trim().takeIf { it in setOf("PLAYFORGE_WINEBOOT_OK", "PLAYFORGE_PREFIX_OK", "PLAYFORGE_WINDOWS_CMD_OK") } ?: "")
                tail.append(line.take(4000)).append('\n')
                if (tail.length > 18000) tail.delete(0, tail.length - 18000)
            } }
            val ok = done && process.exitValue() == 0 && markers.containsAll(listOf("PLAYFORGE_WINEBOOT_OK", "PLAYFORGE_PREFIX_OK", "PLAYFORGE_WINDOWS_CMD_OK"))
            (if (ok) "PLAYFORGE_WINDOWS_PROBE_OK" else "PLAYFORGE_WINDOWS_PROBE_FAILED") +
                ": exit=" + (if (done) process.exitValue() else -1) + "\n" + markers.filter { it.isNotEmpty() }.joinToString("\n") + "\n" + tail
        } catch (error: Exception) {
            "PLAYFORGE_WINDOWS_PROBE_FAILED: " + error.message
        } finally {
            child?.let { if (it.isAlive) it.destroyForcibly() }
            log?.delete()
        }
    }

    private fun runWineVersionStage(host: File, root: File, native: File, binary: String, label: String): String {
        var log: File? = null
        var child: Process? = null
        return try {
            val output = File.createTempFile("wine-version-", ".log", cacheDir)
            log = output
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/sys", "-b", "/proc", "-b", root.absolutePath + ":/mnt",
                "-w", "/", "/usr/bin/env",
                "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "/usr/local/bin/box64", "/mnt/usr/lib/wine/$binary", "--version")
                .redirectErrorStream(true).redirectOutput(output)
            builder.environment().apply {
                put("PROOT_LOADER", File(native, "libproot-loader.so").absolutePath)
                put("PROOT_TMP_DIR", cacheDir.absolutePath)
                remove("PROOT_NO_SECCOMP")
                remove("LD_LIBRARY_PATH")
                put("PATH", "/usr/local/bin:/usr/bin:/bin")
                put("HOME", "/root")
            }
            val process = builder.start()
            child = process
            if (!process.waitFor(30, TimeUnit.SECONDS)) {
                "PLAYFORGE_${label}_VERSION_TIMEOUT"
            } else {
                val versionPattern = Regex("""^\s*(?:wine(?:server)?[- ]+)([0-9]+(?:\.[0-9]+)+)(?:\s.*)?$""", RegexOption.IGNORE_CASE)
                var versionLine: String? = null
                val tail = StringBuilder()
                output.useLines { lines ->
                    lines.forEach { line ->
                        if (versionPattern.matches(line)) versionLine = line.trim()
                        tail.append(line.take(4000)).append('\n')
                        if (tail.length > 16000) tail.delete(0, tail.length - 16000)
                    }
                }
                val report = "Detected version: " + (versionLine ?: "not recognized") + "\n" +
                    "Android available processors: " + Runtime.getRuntime().availableProcessors() + "\n" + tail.toString()
                val ok = process.exitValue() == 0 && versionLine != null
                (if (ok) "PLAYFORGE_${label}_VERSION_OK" else "PLAYFORGE_${label}_VERSION_FAILED") +
                    ": exit=${process.exitValue()}\nRoute: Debian / Linux Box64\n" + report
            }
        } catch (error: Exception) {
            "PLAYFORGE_${label}_VERSION_FAILED: ${error.message}"
        } finally {
            child?.let { if (it.isAlive) it.destroyForcibly() }
            log?.delete()
        }
    }

    // A fixed minimal Debian probe, not a shell or arbitrary guest launcher.
    // PRoot is a compatibility tool, not a security sandbox.
    private fun testDebianProbe(): String {
        return try {
            val root = File(filesDir.canonicalFile, "runtimes/linux-host/rootfs-arm64")
            check(root.isDirectory && root.canonicalPath == root.absolutePath) { "Debian source missing or redirected" }
            check(File(root.parentFile, "rootfs-arm64.complete").isFile) { "Debian source not ready" }
            fun hash(file: File): String {
                val digest = MessageDigest.getInstance("SHA-256")
                file.inputStream().use { input ->
                    val buffer = ByteArray(65536)
                    while (true) {
                        val n = input.read(buffer)
                        if (n < 0) break
                        digest.update(buffer, 0, n)
                    }
                }
                return digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
            }
            fun verifyNative(name: String, size: Long, sha: String): File {
                val f = File(applicationInfo.nativeLibraryDir, name)
                check(f.isFile && f.canonicalPath == f.absolutePath && f.length() == size && hash(f) == sha) { "Native integrity failure: " + name }
                return f
            }
            val proot = verifyNative("libproot.so", 213368L, "297abc237247682a84a3fd4283b28f69506502b4b852faf71fd726fb5d955d60")
            val loader = verifyNative("libproot-loader.so", 5560L, "de0ace1adc76ab0555b3dbbfbff0e78c1ac14017b255262707867aea70c49437")
            val specs = linkedMapOf(
                "usr/bin/uname" to setOf("usr/bin/uname", "bin/uname"),
                "usr/bin/cat" to setOf("usr/bin/cat", "bin/cat"),
                "etc/debian_version" to setOf("etc/debian_version"),
                "lib/aarch64-linux-gnu/libc.so.6" to setOf("lib/aarch64-linux-gnu/libc.so.6", "usr/lib/aarch64-linux-gnu/libc.so.6"),
                "lib/ld-linux-aarch64.so.1" to setOf("lib/aarch64-linux-gnu/ld-linux-aarch64.so.1", "usr/lib/aarch64-linux-gnu/ld-linux-aarch64.so.1", "lib/ld-linux-aarch64.so.1", "usr/lib/ld-linux-aarch64.so.1")
            )
            val refs = mutableMapOf<String, org.json.JSONObject>()
            assets.open("reference/linux-host.jsonl").bufferedReader().useLines { lines ->
                lines.forEach { row ->
                    val item = org.json.JSONObject(row)
                    val path = item.getString("path").removePrefix("./")
                    if (specs.values.any { path in it }) check(refs.put(path, item) == null) { "Duplicate reference path" }
                }
            }
            val dir = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "debian-minimal-").toFile()
            val guest = File(dir, "root")
            check(guest.mkdir())
            var copied = 0
            for ((target, options) in specs) {
                val found = options.filter { refs.containsKey(it) }
                check(found.isNotEmpty()) { "Reference missing: " + target }
                val ref = refs.getValue(found.first())
                check(found.all { refs.getValue(it).getString("sha256") == ref.getString("sha256") }) { "Ambiguous reference: " + target }
                val source = File(root, found.first())
                val size = ref.getLong("size")
                val sha = ref.getString("sha256")
                check(size in 1L..16777216L && source.isFile && source.canonicalPath == source.absolutePath &&
                    android.system.OsConstants.S_ISREG(android.system.Os.lstat(source.absolutePath).st_mode) &&
                    source.length() == size && hash(source) == sha) { "Source integrity failure: " + target }
                val dest = File(guest, target)
                check(dest.parentFile!!.isDirectory || dest.parentFile!!.mkdirs())
                source.copyTo(dest, overwrite = false)
                check(dest.length() == size && hash(dest) == sha) { "Copy integrity failure: " + target }
                if (target != "etc/debian_version") check(dest.setExecutable(true, true)) { "Guest executable permission unavailable" }
                copied++
                if (target == "lib/ld-linux-aarch64.so.1") {
                    val alias = File(guest, "lib/aarch64-linux-gnu/ld-linux-aarch64.so.1")
                    dest.copyTo(alias, overwrite = false)
                    check(hash(alias) == sha && alias.setExecutable(true, true))
                    copied++
                }
            }
            fun runFixed(command: List<String>): String {
                val builder = ProcessBuilder(listOf(proot.absolutePath, "-r", guest.absolutePath, "-w", "/") + command)
                    .directory(dir).redirectErrorStream(true)
                val env = builder.environment()
                env.keys.filter { it.startsWith("PROOT_") || it.startsWith("LD_") || it.startsWith("BOX64_") }.toList().forEach { env.remove(it) }
                env["PROOT_LOADER"] = loader.absolutePath
                env["PROOT_TMP_DIR"] = dir.absolutePath
                env.remove("PROOT_NO_SECCOMP")
                env["PATH"] = "/usr/bin:/bin"
                env["HOME"] = "/"
                env["TMPDIR"] = "/"
                env["LC_ALL"] = "C"
                val child = builder.start()
                try {
                    child.outputStream.close()
                    val bytes = java.io.ByteArrayOutputStream()
                    val overflow = java.util.concurrent.atomic.AtomicBoolean(false)
                    val failed = java.util.concurrent.atomic.AtomicBoolean(false)
                    val reader = Thread {
                        try {
                            child.inputStream.use { input ->
                                val buf = ByteArray(1024)
                                while (true) {
                                    val n = input.read(buf)
                                    if (n < 0) break
                                    if (bytes.size() + n > 8192) { overflow.set(true); child.destroyForcibly(); break }
                                    bytes.write(buf, 0, n)
                                }
                            }
                        } catch (_: Exception) { failed.set(true) }
                    }
                    reader.isDaemon = true
                    reader.start()
                    val finished = child.waitFor(10, TimeUnit.SECONDS)
                    if (!finished) child.destroyForcibly()
                    reader.join(1000)
                    check(finished && !reader.isAlive && !overflow.get() && !failed.get()) { "Probe timed out or output unavailable" }
                    val output = bytes.toString("UTF-8").trim()
                    check(child.exitValue() == 0) { "Guest exit=" + child.exitValue() + "\n" + output }
                    return output
                } finally { if (child.isAlive) child.destroyForcibly() }
            }
            val arch = runFixed(listOf("/usr/bin/uname", "-m"))
            val version = runFixed(listOf("/usr/bin/cat", "/etc/debian_version"))
            check(arch == "aarch64" && version.matches(Regex("12(?:\\.\\d+)*"))) { "Unexpected Debian probe output: " + arch + " / " + version }
            "PLAYFORGE_DEBIAN_MINIMAL_OK\nArchitecture: " + arch + "\nDebian version: " + version +
                "\nVerified copies: " + copied + "\nPRoot default policy; no shell, host binds or Wine/X11 execution."
        } catch (error: Exception) {
            "PLAYFORGE_DEBIAN_MINIMAL_FAILED: " + (error.message ?: error.javaClass.simpleName)
        } finally {
            // No recursive traversal of files created by a guest.
            // Small isolated diagnostic directory retained for review.
        }
    }

    private fun testProotExecution(): Map<String, Any> {
        val log = File.createTempFile("proot-exec-", ".log", cacheDir)
        try {
            val builder = ProcessBuilder(File(applicationInfo.nativeLibraryDir, "libproot.so").absolutePath,
                "-r", "/", "-w", "/", "/system/bin/sh", "-c", "echo PLAYFORGE_PROOT_OK")
                .redirectErrorStream(true).redirectOutput(log)
            val loader = File(applicationInfo.nativeLibraryDir, "libproot-loader.so")
            check(loader.isFile) { "PRoot loader missing from APK" }
            builder.environment()["PROOT_LOADER"] = loader.absolutePath
            builder.environment()["PROOT_TMP_DIR"] = cacheDir.absolutePath
            builder.environment().remove("PROOT_NO_SECCOMP")
            val process = builder.start()
            try {
                val finished = process.waitFor(30, TimeUnit.SECONDS)
                val code = if (finished) process.exitValue() else -1
                val output = log.readText().take(4000)
                return mapOf("name" to "PRoot actual execution", "exitCode" to code,
                    "status" to if (code == 0 && output.contains("PLAYFORGE_PROOT_OK")) "success" else "failed",
                    "output" to output)
            } finally { if (process.isAlive) process.destroyForcibly() }
        } catch (error: Exception) {
            return mapOf("name" to "PRoot actual execution", "exitCode" to -1, "status" to "failed", "output" to error.toString())
        } finally { log.delete() }
    }

    private fun testTool(name: String): Map<String, Any> {
        val binary = File(applicationInfo.nativeLibraryDir, name)
        val output = File.createTempFile("runtime-test-", ".txt", cacheDir)
        try {
            val process = ProcessBuilder(binary.absolutePath, "--version")
                .redirectErrorStream(true).redirectOutput(output).start()
            val finished = process.waitFor(20, TimeUnit.SECONDS)
            if (!finished) process.destroyForcibly()
            val code = if (finished) process.exitValue() else -1
            return mapOf("name" to name, "exitCode" to code,
                "status" to if (code == 0) "success" else "failed",
                "output" to output.readText().take(4000))
        } catch (error: Exception) {
            return mapOf("name" to name, "status" to "failed", "exitCode" to -1,
                "output" to error.toString())
        } finally {
            output.delete()
        }
    }

    private fun testBox64Execution(): Map<String, Any> {
        val binary = File(applicationInfo.nativeLibraryDir, "libbox64.so")
        if (!binary.isFile || binary.length() == 0L) {
            return mapOf(
                "status" to "not-packaged",
                "message" to "The executable Box64 runtime is not bundled in this app build. Install the latest PlayForge preview APK."
            )
        }
        val outputFile = File(cacheDir, "box64-version-output.txt")
        try {
            val process = ProcessBuilder(binary.absolutePath, "--version")
                .directory(binary.parentFile)
                .redirectErrorStream(true)
                .redirectOutput(outputFile)
                .start()
            if (!process.waitFor(20, TimeUnit.SECONDS)) {
                process.destroyForcibly()
                process.waitFor()
                val output = if (outputFile.exists()) outputFile.readText().take(4000) else ""
                return mapOf("status" to "timeout", "exitCode" to -1, "output" to output,
                    "path" to binary.absolutePath, "message" to "Box64 did not finish --version within 20 seconds.")
            }
            val exitCode = process.exitValue()
            val output = if (outputFile.exists()) outputFile.readText().take(4000) else ""
            return mapOf("status" to if (exitCode == 0) "success" else "failed",
                "exitCode" to exitCode, "output" to output, "path" to binary.absolutePath,
                "message" to if (exitCode == 0) "Box64 executed successfully from Android nativeLibraryDir and returned exit code 0." else "Box64 started but returned a non-zero exit code.")
        } catch (error: Exception) {
            return mapOf("status" to "failed", "exitCode" to -1, "output" to "",
                "path" to binary.absolutePath, "message" to error.javaClass.simpleName + ": " + (error.message ?: "Unknown execution error"))
        } finally {
            outputFile.delete()
        }
    }

    @Synchronized
    private fun downloadX11(): Map<String, Any> {
        val dir = File(filesDir, "runtimes/x11")
        check(dir.isDirectory || dir.mkdirs()) { "Cannot create X11 directory" }
        val target = File(dir, "x11-arm64.tar.zst")
        val expected = "fb5853fa25a3c0b71580e648aa1c0477ab0a844e3fe4bbb721f288be6283fc83"
        val size = 632605646L
        fun hash(file: File): String {
            val digest = MessageDigest.getInstance("SHA-256")
            file.inputStream().use { input ->
                val buffer = ByteArray(65536)
                while (true) {
                    val n = input.read(buffer)
                    if (n < 0) break
                    digest.update(buffer, 0, n)
                }
            }
            return digest.digest().joinToString("") { "%02x".format(it) }
        }
        if (!target.isFile || target.length() != size || hash(target) != expected) {
            check(dir.usableSpace > size + 100000000L) { "Insufficient storage for X11 archive" }
            val temp = File.createTempFile("host-", ".part", dir)
            val connection = URL("https://github.com/sameerwade99-beep/PlayForge-Runtimes/releases/download/x11-bookworm-46874101068/playforge-x11-arm64.tar.zst").openConnection() as HttpURLConnection
            try {
                connection.connectTimeout = 20000
                connection.readTimeout = 60000
                check(connection.responseCode == 200) { "X11 download HTTP " + connection.responseCode }
                connection.inputStream.use { input ->
                    temp.outputStream().use { output ->
                        val buffer = ByteArray(65536)
                        var total = 0L
                        while (true) {
                            val n = input.read(buffer)
                            if (n < 0) break
                            total += n
                            check(total <= size) { "X11 archive exceeds expected size" }
                            output.write(buffer, 0, n)
                        }
                    }
                }
                check(temp.length() == size && hash(temp) == expected) { "X11 archive checksum mismatch" }
                check(temp.renameTo(target)) { "Cannot save verified X11 archive" }
            } finally {
                connection.disconnect()
                temp.delete()
            }
        }
        return mapOf("status" to "verified-download", "path" to target.absolutePath, "sha256" to expected, "message" to "X11 archive verified. Extraction and execution not yet tested.")
    }

    @Synchronized
    private fun extractX11(): Map<String, Any> {
        val dir = File(filesDir, "runtimes/x11")
        val archive = File(dir, "x11-arm64.tar.zst")
        check(archive.isFile && archive.length() == 632605646L) { "Download X11 first" }
        val digest = MessageDigest.getInstance("SHA-256")
        archive.inputStream().use { input ->
            val buffer = ByteArray(65536)
            while (true) {
                val n = input.read(buffer)
                if (n < 0) break
                digest.update(buffer, 0, n)
            }
        }
        check(digest.digest().joinToString("") { "%02x".format(it) } ==
            "fb5853fa25a3c0b71580e648aa1c0477ab0a844e3fe4bbb721f288be6283fc83") { "X11 archive checksum mismatch" }
        val root = File(dir, "rootfs-arm64")
        val marker = File(dir, "rootfs-arm64.complete")
        if (marker.isFile && File(root, "usr/bin/Xvfb").isFile) {
            return mapOf("status" to "extracted", "message" to "Existing verified rootfs retained. X11 execution not tested.")
        }
        check(!root.exists()) { "Existing incomplete rootfs retained; inspection required" }
        check(dir.usableSpace > 6000000000L) { "At least 6 GB free storage required" }
        val stage = java.nio.file.Files.createTempDirectory(dir.toPath(), "extract-").toFile()
        val tar = File.createTempFile("host-", ".tar", dir)
        val log = File.createTempFile("host-extract-", ".log", cacheDir)
        fun runTool(vararg args: String) {
            val process = ProcessBuilder(*args).redirectErrorStream(true).redirectOutput(log).start()
            try {
                check(process.waitFor(600, TimeUnit.SECONDS)) { "Extraction tool timed out" }
                check(process.exitValue() == 0) { "Extraction tool failed: " + log.inputStream().bufferedReader().use { it.readText().take(3000) } }
            } finally {
                if (process.isAlive) process.destroyForcibly()
            }
        }
        try {
            // Only the pinned, SHA-256 verified release archive is accepted.
            runTool(File(applicationInfo.nativeLibraryDir, "libzstdtool.so").absolutePath,
                "-d", "-f", archive.absolutePath, "-o", tar.absolutePath)
            // Android may deny hard links even within the app sandbox.
            // Repair only explicitly reported hard-link failures in the pinned archive.
            try {
                runTool("/system/bin/tar", "-xf", tar.absolutePath, "-C", stage.absolutePath)
            } catch (error: IllegalStateException) {
                val lines = log.readLines().filter { it.isNotBlank() }
                val pattern = Regex("^tar: can't link '([^']+)' -> '([^']+)': Permission denied$")
                val failures = lines.mapNotNull { pattern.matchEntire(it) }
                check(failures.isNotEmpty() && lines.all { pattern.matches(it) || it == "tar: had errors" }) {
                    error.message ?: "Unexpected tar failure"
                }
                fun safeFile(path: String): File {
                    check(!path.startsWith("/") && path.split('/').none { it == ".." })
                    val file = File(stage, path)
                    check(file.canonicalPath.startsWith(stage.canonicalPath + "/"))
                    return file
                }
                for (failure in failures) {
                    val first = safeFile(failure.groupValues[1])
                    val second = safeFile(failure.groupValues[2])
                    val source = if (first.isFile && !second.exists()) first else if (second.isFile && !first.exists()) second else error("Cannot resolve hard link")
                    val target = if (source == first) second else first
                    check(!java.nio.file.Files.isSymbolicLink(source.toPath()) && !java.nio.file.Files.isSymbolicLink(target.toPath()))
                    source.copyTo(target, overwrite = false)
                    android.system.Os.chmod(target.absolutePath, android.system.Os.stat(source.absolutePath).st_mode and 511)
                    check(target.length() == source.length())
                }
            }
            check(File(stage, "usr/bin/Xvfb").isFile) { "X11 loader missing after extraction" }
            check(File(stage, "usr/lib/aarch64-linux-gnu/libc.so.6").isFile) { "X11 ntdll.so missing" }
            check(stage.renameTo(root)) { "Cannot publish extracted rootfs" }
            marker.writeText("verified archive extracted")
            return mapOf("status" to "extracted", "message" to "X11 extracted. Execution not yet tested.", "path" to root.absolutePath)
        } finally {
            tar.delete()
            log.delete()
            // Do not recursively follow symlinks in a failed rootfs.
        }
    }

    @Synchronized
    private fun testX11(): Map<String, Any> {
        val root = File(filesDir, "runtimes/x11/rootfs-arm64")
        check(File(root.parentFile, "rootfs-arm64.complete").isFile) { "Extract X11 first" }
        val native = File(applicationInfo.nativeLibraryDir)
        val tmp = java.nio.file.Files.createTempDirectory(cacheDir.toPath(), "x11-").toFile()
        val log = File.createTempFile("x11-test-", ".log", cacheDir)
        val script = "mkdir -p /tmp/.X11-unix; Xvfb :91 -screen 0 1280x720x24 -nolisten tcp -nolock >/tmp/display.log 2>&1 & pid=\$!; trap 'kill \$pid 2>/dev/null || true' EXIT; for i in \$(seq 1 20); do if DISPLAY=:91 xdpyinfo >/dev/null 2>&1; then DISPLAY=:91 xdpyinfo | grep dimensions; echo PLAYFORGE_X11_OK; exit 0; fi; sleep 1; done; cat /tmp/display.log; exit 1"
        val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
            "-r", root.absolutePath, "-b", "/dev/null", "-b", "/dev/urandom", "-b", tmp.absolutePath + ":/tmp", "-w", "/", "/bin/sh", "-c", script)
            .redirectErrorStream(true).redirectOutput(log)
        builder.environment().apply {
            remove("LD_LIBRARY_PATH")
            put("PROOT_LOADER", File(native, "libproot-loader.so").absolutePath)
            put("PROOT_TMP_DIR", cacheDir.absolutePath)
            remove("PROOT_NO_SECCOMP")
            put("PATH", "/usr/bin:/bin")
            put("HOME", "/root")
            put("TMPDIR", "/tmp")
        }
        val process = builder.start()
        try {
            val done = process.waitFor(60, TimeUnit.SECONDS)
            val code = if (done) process.exitValue() else -1
            val output = log.readText().takeLast(12000)
            return mapOf("status" to if (code == 0 && output.contains("PLAYFORGE_X11_OK")) "success" else "failed",
                "message" to output + "\nExit: " + code)
        } finally {
            if (process.isAlive) process.destroyForcibly()
            log.delete()
        }
    }

    @Synchronized
    private fun testWine(): Map<String, Any> {
        val guest = File(filesDir, "runtimes/wine/rootfs-bookworm-4")
        check(File(guest, "usr/lib/wine/wine64").isFile) { "Extract existing Wine first" }
        val host = File(filesDir, "runtimes/linux-host/rootfs-arm64")
        if (!File(host.parentFile, "rootfs-arm64.complete").isFile) {
            downloadLinuxHost()
            extractLinuxHost()
        }
        val native = File(applicationInfo.nativeLibraryDir)
        val server = listOf("wineserver64", "wineserver").map { File(guest, "usr/lib/wine/$it") }.firstOrNull { it.isFile } ?: error("Wine server missing from extracted runtime")
        val home = File(filesDir, "runtimes/linux-host/test-home")
        check(home.isDirectory || home.mkdirs())
        val prefixDir = File(home, "prefix")
        check(prefixDir.isDirectory || prefixDir.mkdirs()) { "Cannot create persistent prefix directory" }
        val wineTmp = File(home, "wine-tmp")
        check(wineTmp.isDirectory || wineTmp.mkdirs())
        val wrapper = File(home, "playforge-wineserver")
        wrapper.writeText("#!/bin/sh\nexec /usr/local/bin/box64 /mnt/usr/lib/wine/wineserver64 \"\$@\"\n")
        check(wrapper.setExecutable(true, true))
        check(server.name == "wineserver64") { "Expected x86-64 WineServer binary" }
        val log = File.createTempFile("linux-wine-", ".log", cacheDir)
        fun runStage(label: String, vararg args: String): Pair<Int, String> {
            val builder = ProcessBuilder(listOf(File(native, "libproot-termux.so").absolutePath,
                "-v", "0",
                "-r", host.absolutePath, "-b", "/dev", "-b", "/proc", "-b", "/sys", "-b", guest.absolutePath + ":/mnt", "-b", File(guest, "usr/lib/wine").absolutePath + ":/usr/lib/wine",
                "-b", home.absolutePath + ":/root", "-b", wrapper.absolutePath + ":/usr/lib/wine/wineserver64", "-b", wineTmp.absolutePath + ":/tmp", "-w", if (label.startsWith("Windows CMD")) "/root/prefix" else "/root") + args.toList())
                .redirectErrorStream(true).redirectOutput(log)
            builder.environment().apply {
                put("LD_LIBRARY_PATH", native.absolutePath)
                remove("BOX64_EMULATED_LIBS")
                put("PROOT_LOADER", File(native, "libproot-termux-loader.so").absolutePath)
                put("PROOT_TMP_DIR", cacheDir.absolutePath)
                remove("PROOT_NO_SECCOMP")
                put("HOME", "/root")
                put("TMPDIR", "/tmp")
                put("TMP", "/tmp")
                put("TEMP", "/tmp")
                remove("XDG_RUNTIME_DIR")
                put("PATH", "/usr/local/bin:/usr/bin:/bin")
                put("BOX64_PATH", "/mnt/usr/lib/wine:/mnt/usr/bin:/usr/local/bin")
                put("WINESERVER", "/root/playforge-wineserver")
                put("WINEARCH", "win64")
            }
            val process = builder.start()
            try {
                val done = process.waitFor(180, TimeUnit.SECONDS)
                val markerFound = log.useLines { lines -> lines.any { it.trim() == "PLAYFORGE_WINDOWS_OK" } }
                val output = (if (markerFound) "PLAYFORGE_WINDOWS_OK\n" else "") + log.readText().takeLast(18000)
                return Pair(if (done) process.exitValue() else -1, label + "\n" + output)
            } finally { if (process.isAlive) process.destroyForcibly() }
        }
        try {
            val shell = runStage("Debian ARM64 shell", "/bin/sh", "-c", "echo PLAYFORGE_LINUX_OK")
            if (shell.first != 0 || !shell.second.contains("PLAYFORGE_LINUX_OK")) return mapOf("status" to "failed", "message" to shell.second + "\nExit: " + shell.first)
            val box = runStage("Linux Box64", "/usr/local/bin/box64", "--version")
            if (box.first != 0) return mapOf("status" to "failed", "message" to box.second + "\nExit: " + box.first)
            val wine = runStage("Linux Box64 Wine", "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINEPREFIX=/root/prefix", "/usr/local/bin/box64", "/mnt/usr/lib/wine/wine64", "--version")
            if (wine.first != 0 || !Regex("wine-[0-9]").containsMatchIn(wine.second))
                return mapOf("status" to "failed", "message" to wine.second + "\nExit: " + wine.first)
            val fs = runStage("Prefix filesystem diagnostic", "/bin/sh", "-c",
                "ls -ld /root /root/prefix; stat /root/prefix; touch /root/prefix/.playforge-probe && rm /root/prefix/.playforge-probe && echo PLAYFORGE_FS_OK; cd /root/prefix && pwd && echo PLAYFORGE_CHDIR_OK")
            val serverTest = runStage("WineServer version", "/usr/bin/env", "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu", "/usr/local/bin/box64", "/mnt/usr/lib/wine/" + server.name, "--version")
            if (serverTest.first != 0) return mapOf("status" to "failed", "message" to serverTest.second + "\nExit: " + serverTest.first)
            val wrapperTest = runStage("WineServer wrapper", "/bin/sh", "/usr/lib/wine/wineserver64", "--version")
            if (wrapperTest.first != 0) return mapOf("status" to "failed", "message" to wrapperTest.second + "\nExit: " + wrapperTest.first)
            val inventory = runStage("Wine runtime inventory", "/bin/sh", "-c",
                "ls -l /usr/lib/wine /mnt/usr/lib/wine; ls -l /mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-windows/cmd.exe /mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-windows/wineboot.exe; ls -la /root/prefix")
            val boot = runStage("Wineboot initialization", "/usr/bin/env",
                "BOX64_LOG=1", "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINEPREFIX=/root/prefix", "WINEDEBUG=-all",
                "/usr/local/bin/box64", "/mnt/usr/lib/wine/wine64", "wineboot.exe", "-u")
            if (boot.first != 0) return mapOf("status" to "failed", "message" to serverTest.second + "\n" + inventory.second + "\n" + boot.second + "\nExit: " + boot.first)
            val cmd = runStage("Windows CMD / prefix initialization", "/usr/bin/env",
                "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINEPREFIX=/root/prefix", "WINEDEBUG=-all",
                "/usr/local/bin/box64", "/mnt/usr/lib/wine/wine64",
                "cmd.exe", "/c", "echo PLAYFORGE_WINDOWS_OK")
            val prefix = File(home, "prefix")
            val ready = File(prefix, "system.reg").isFile && File(prefix, "drive_c/windows/system32/cmd.exe").isFile
            val success = cmd.first == 0 && cmd.second.lineSequence().any { it.trim() == "PLAYFORGE_WINDOWS_OK" } && ready
            return mapOf("status" to if (success) "success" else "failed",
                "message" to "Linux and Wine version passed\nPrefix files ready: " + ready + "\n" + fs.second + "\n" + serverTest.second + "\n" + boot.second + "\n" + cmd.second + "\nExit: " + cmd.first)
        } finally { log.delete() }
    }

    @Synchronized
    private fun downloadLinuxHost(): Map<String, Any> {
        val dir = File(filesDir, "runtimes/linux-host")
        check(dir.isDirectory || dir.mkdirs()) { "Cannot create Linux host directory" }
        val target = File(dir, "debian12-arm64.tar.zst")
        val expected = "0a1543bfcad585f18d7eeb275125cb7269e344760f8332cfb42c2986b41294f6"
        val size = 598917274L
        fun hash(file: File): String {
            val digest = MessageDigest.getInstance("SHA-256")
            file.inputStream().use { input ->
                val buffer = ByteArray(65536)
                while (true) {
                    val n = input.read(buffer)
                    if (n < 0) break
                    digest.update(buffer, 0, n)
                }
            }
            return digest.digest().joinToString("") { "%02x".format(it) }
        }
        if (!target.isFile || target.length() != size || hash(target) != expected) {
            check(dir.usableSpace > size + 100000000L) { "Insufficient storage for Linux host archive" }
            val temp = File.createTempFile("host-", ".part", dir)
            val connection = URL("https://github.com/sameerwade99-beep/PlayForge-Runtimes/releases/download/linux-host-bookworm-46834219456/playforge-debian12-arm64.tar.zst").openConnection() as HttpURLConnection
            try {
                connection.connectTimeout = 20000
                connection.readTimeout = 60000
                check(connection.responseCode == 200) { "Linux host download HTTP " + connection.responseCode }
                connection.inputStream.use { input ->
                    temp.outputStream().use { output ->
                        val buffer = ByteArray(65536)
                        var total = 0L
                        while (true) {
                            val n = input.read(buffer)
                            if (n < 0) break
                            total += n
                            check(total <= size) { "Linux host archive exceeds expected size" }
                            output.write(buffer, 0, n)
                        }
                    }
                }
                check(temp.length() == size && hash(temp) == expected) { "Linux host archive checksum mismatch" }
                check(temp.renameTo(target)) { "Cannot save verified Linux host archive" }
            } finally {
                connection.disconnect()
                temp.delete()
            }
        }
        return mapOf("status" to "verified-download", "path" to target.absolutePath, "sha256" to expected, "message" to "Linux host archive verified. Extraction and execution not yet tested.")
    }

    @Synchronized
    private fun extractLinuxHost(): Map<String, Any> {
        val dir = File(filesDir, "runtimes/linux-host")
        val archive = File(dir, "debian12-arm64.tar.zst")
        check(archive.isFile && archive.length() == 598917274L) { "Download Linux host first" }
        val digest = MessageDigest.getInstance("SHA-256")
        archive.inputStream().use { input ->
            val buffer = ByteArray(65536)
            while (true) {
                val n = input.read(buffer)
                if (n < 0) break
                digest.update(buffer, 0, n)
            }
        }
        check(digest.digest().joinToString("") { "%02x".format(it) } ==
            "0a1543bfcad585f18d7eeb275125cb7269e344760f8332cfb42c2986b41294f6") { "Linux host archive checksum mismatch" }
        val root = File(dir, "rootfs-arm64")
        val marker = File(dir, "rootfs-arm64.complete")
        if (marker.isFile && File(root, "usr/local/bin/box64").isFile) {
            return mapOf("status" to "extracted", "message" to "Existing verified rootfs retained. Linux host execution not tested.")
        }
        check(!root.exists()) { "Existing incomplete rootfs retained; inspection required" }
        check(dir.usableSpace > 6000000000L) { "At least 6 GB free storage required" }
        val stage = java.nio.file.Files.createTempDirectory(dir.toPath(), "extract-").toFile()
        val tar = File.createTempFile("host-", ".tar", dir)
        val log = File.createTempFile("host-extract-", ".log", cacheDir)
        fun runTool(vararg args: String) {
            val process = ProcessBuilder(*args).redirectErrorStream(true).redirectOutput(log).start()
            try {
                check(process.waitFor(600, TimeUnit.SECONDS)) { "Extraction tool timed out" }
                check(process.exitValue() == 0) { "Extraction tool failed: " + log.inputStream().bufferedReader().use { it.readText().take(3000) } }
            } finally {
                if (process.isAlive) process.destroyForcibly()
            }
        }
        try {
            // Only the pinned, SHA-256 verified release archive is accepted.
            runTool(File(applicationInfo.nativeLibraryDir, "libzstdtool.so").absolutePath,
                "-d", "-f", archive.absolutePath, "-o", tar.absolutePath)
            // Android may deny hard links even within the app sandbox.
            // Repair only explicitly reported hard-link failures in the pinned archive.
            try {
                runTool("/system/bin/tar", "-xf", tar.absolutePath, "-C", stage.absolutePath)
            } catch (error: IllegalStateException) {
                val lines = log.readLines().filter { it.isNotBlank() }
                val pattern = Regex("^tar: can't link '([^']+)' -> '([^']+)': Permission denied$")
                val failures = lines.mapNotNull { pattern.matchEntire(it) }
                check(failures.isNotEmpty() && lines.all { pattern.matches(it) || it == "tar: had errors" }) {
                    error.message ?: "Unexpected tar failure"
                }
                fun safeFile(path: String): File {
                    check(!path.startsWith("/") && path.split('/').none { it == ".." })
                    val file = File(stage, path)
                    check(file.canonicalPath.startsWith(stage.canonicalPath + "/"))
                    return file
                }
                for (failure in failures) {
                    val first = safeFile(failure.groupValues[1])
                    val second = safeFile(failure.groupValues[2])
                    val source = if (first.isFile && !second.exists()) first else if (second.isFile && !first.exists()) second else error("Cannot resolve hard link")
                    val target = if (source == first) second else first
                    check(!java.nio.file.Files.isSymbolicLink(source.toPath()) && !java.nio.file.Files.isSymbolicLink(target.toPath()))
                    source.copyTo(target, overwrite = false)
                    android.system.Os.chmod(target.absolutePath, android.system.Os.stat(source.absolutePath).st_mode and 511)
                    check(target.length() == source.length())
                }
            }
            check(File(stage, "usr/local/bin/box64").isFile) { "Linux host loader missing after extraction" }
            check(File(stage, "usr/lib/aarch64-linux-gnu/libc.so.6").isFile) { "Linux host ntdll.so missing" }
            check(stage.renameTo(root)) { "Cannot publish extracted rootfs" }
            marker.writeText("verified archive extracted")
            return mapOf("status" to "extracted", "message" to "Debian and Linux host extracted. Execution not yet tested.", "path" to root.absolutePath)
        } finally {
            tar.delete()
            log.delete()
            // Do not recursively follow symlinks in a failed rootfs.
        }
    }

    @Synchronized
    private fun extractWine(): Map<String, Any> {
        val dir = File(filesDir, "runtimes/wine")
        val archive = File(dir, "debian12-amd64.tar.zst")
        check(archive.isFile && archive.length() == 251176461L) { "Download Wine first" }
        val digest = MessageDigest.getInstance("SHA-256")
        archive.inputStream().use { input ->
            val buffer = ByteArray(65536)
            while (true) {
                val n = input.read(buffer)
                if (n < 0) break
                digest.update(buffer, 0, n)
            }
        }
        check(digest.digest().joinToString("") { "%02x".format(it) } ==
            "cab8f793ed9dbc9e6ad69d54f1bf9bdfa69ff88f55f4b5556ae871bbb44a6364") { "Wine archive checksum mismatch" }
        val root = File(dir, "rootfs-bookworm-4")
        val marker = File(dir, "rootfs-bookworm-4.complete")
        if (marker.isFile && File(root, "usr/lib/wine/wine64").isFile) {
            return mapOf("status" to "extracted", "message" to "Existing verified rootfs retained. Wine execution not tested.")
        }
        check(!root.exists()) { "Existing incomplete rootfs retained; inspection required" }
        check(dir.usableSpace > 3500000000L) { "At least 3.5 GB free storage required" }
        val stage = java.nio.file.Files.createTempDirectory(dir.toPath(), "extract-").toFile()
        val tar = File.createTempFile("wine-", ".tar", dir)
        val log = File.createTempFile("wine-extract-", ".log", cacheDir)
        fun runTool(vararg args: String) {
            val process = ProcessBuilder(*args).redirectErrorStream(true).redirectOutput(log).start()
            try {
                check(process.waitFor(600, TimeUnit.SECONDS)) { "Extraction tool timed out" }
                check(process.exitValue() == 0) { "Extraction tool failed: " + log.inputStream().bufferedReader().use { it.readText().take(3000) } }
            } finally {
                if (process.isAlive) process.destroyForcibly()
            }
        }
        try {
            // Only the pinned, SHA-256 verified release archive is accepted.
            runTool(File(applicationInfo.nativeLibraryDir, "libzstdtool.so").absolutePath,
                "-d", "-f", archive.absolutePath, "-o", tar.absolutePath)
            // Android may deny hard links even within the app sandbox.
            // Repair only explicitly reported hard-link failures in the pinned archive.
            try {
                runTool("/system/bin/tar", "-xf", tar.absolutePath, "-C", stage.absolutePath)
            } catch (error: IllegalStateException) {
                val lines = log.readLines().filter { it.isNotBlank() }
                val pattern = Regex("^tar: can't link '([^']+)' -> '([^']+)': Permission denied$")
                val failures = lines.mapNotNull { pattern.matchEntire(it) }
                check(failures.isNotEmpty() && lines.all { pattern.matches(it) || it == "tar: had errors" }) {
                    error.message ?: "Unexpected tar failure"
                }
                fun safeFile(path: String): File {
                    check(!path.startsWith("/") && path.split('/').none { it == ".." })
                    val file = File(stage, path)
                    check(file.canonicalPath.startsWith(stage.canonicalPath + "/"))
                    return file
                }
                for (failure in failures) {
                    val first = safeFile(failure.groupValues[1])
                    val second = safeFile(failure.groupValues[2])
                    val source = if (first.isFile && !second.exists()) first else if (second.isFile && !first.exists()) second else error("Cannot resolve hard link")
                    val target = if (source == first) second else first
                    check(!java.nio.file.Files.isSymbolicLink(source.toPath()) && !java.nio.file.Files.isSymbolicLink(target.toPath()))
                    source.copyTo(target, overwrite = false)
                    android.system.Os.chmod(target.absolutePath, android.system.Os.stat(source.absolutePath).st_mode and 511)
                    check(target.length() == source.length())
                }
            }
            check(File(stage, "usr/lib/wine/wine64").isFile) { "Wine loader missing after extraction" }
            check(File(stage, "usr/lib/x86_64-linux-gnu/wine/x86_64-unix/ntdll.so").isFile) { "Wine ntdll.so missing" }
            check(stage.renameTo(root)) { "Cannot publish extracted rootfs" }
            marker.writeText("verified archive extracted")
            return mapOf("status" to "extracted", "message" to "Debian and Wine extracted. Execution not yet tested.", "path" to root.absolutePath)
        } finally {
            tar.delete()
            log.delete()
            // Do not recursively follow symlinks in a failed rootfs.
        }
    }

    @Synchronized
    private fun downloadWine(): Map<String, Any> {
        val dir = File(filesDir, "runtimes/wine")
        check(dir.isDirectory || dir.mkdirs()) { "Cannot create Wine directory" }
        val target = File(dir, "debian12-amd64.tar.zst")
        val expected = "cab8f793ed9dbc9e6ad69d54f1bf9bdfa69ff88f55f4b5556ae871bbb44a6364"
        val size = 251176461L
        fun hash(file: File): String {
            val digest = MessageDigest.getInstance("SHA-256")
            file.inputStream().use { input ->
                val buffer = ByteArray(65536)
                while (true) {
                    val n = input.read(buffer)
                    if (n < 0) break
                    digest.update(buffer, 0, n)
                }
            }
            return digest.digest().joinToString("") { "%02x".format(it) }
        }
        if (!target.isFile || target.length() != size || hash(target) != expected) {
            check(dir.usableSpace > size + 100000000L) { "Insufficient storage for Wine archive" }
            val temp = File.createTempFile("wine-", ".part", dir)
            val connection = URL("https://github.com/sameerwade99-beep/PlayForge-Runtimes/releases/download/wine-bookworm-amd64-4/playforge-wine-debian12-amd64.tar.zst").openConnection() as HttpURLConnection
            try {
                connection.connectTimeout = 20000
                connection.readTimeout = 60000
                check(connection.responseCode == 200) { "Wine download HTTP " + connection.responseCode }
                connection.inputStream.use { input ->
                    temp.outputStream().use { output ->
                        val buffer = ByteArray(65536)
                        var total = 0L
                        while (true) {
                            val n = input.read(buffer)
                            if (n < 0) break
                            total += n
                            check(total <= size) { "Wine archive exceeds expected size" }
                            output.write(buffer, 0, n)
                        }
                    }
                }
                check(temp.length() == size && hash(temp) == expected) { "Wine archive checksum mismatch" }
                check(temp.renameTo(target)) { "Cannot save verified Wine archive" }
            } finally {
                connection.disconnect()
                temp.delete()
            }
        }
        return mapOf("status" to "verified-download", "path" to target.absolutePath, "sha256" to expected, "message" to "Wine archive verified. Extraction and execution not yet tested.")
    }

    private fun installBox64Package(): Map<String, String> {
        if (!Build.SUPPORTED_ABIS.contains("arm64-v8a")) {
            throw IllegalStateException("This device does not support arm64-v8a.")
        }

        val runtimeDir = File(filesDir, "runtimes/box64")
        if (!runtimeDir.exists() && !runtimeDir.mkdirs()) {
            throw IllegalStateException("Could not create the private runtime directory.")
        }

        val archive = File(cacheDir, "playforge-box64.zip")
        val connection = (URL(box64Url).openConnection() as HttpURLConnection).apply {
            connectTimeout = 20000
            readTimeout = 60000
            instanceFollowRedirects = true
            requestMethod = "GET"
        }
        try {
            connection.connect()
            if (connection.responseCode !in 200..299) {
                throw IllegalStateException("Download failed: HTTP ${connection.responseCode}")
            }
            connection.inputStream.use { input ->
                FileOutputStream(archive).use { output -> input.copyTo(output) }
            }
        } finally {
            connection.disconnect()
        }

        val digest = MessageDigest.getInstance("SHA-256")
        val actualHash = archive.inputStream().use { input ->
            val buffer = ByteArray(8192)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                digest.update(buffer, 0, count)
            }
            digest.digest().joinToString("") { "%02x".format(it) }
        }
        if (!actualHash.equals(box64Sha256, ignoreCase = true)) {
            archive.delete()
            throw SecurityException("Box64 package checksum mismatch.")
        }

        val targetBinary = File(runtimeDir, "bin/box64")
        targetBinary.parentFile?.mkdirs()
        var binaryFound = false
        ZipInputStream(archive.inputStream()).use { zip ->
            while (true) {
                val entry = zip.nextEntry ?: break
                val normalized = entry.name.replace('\\', '/')
                if (normalized.startsWith("/") || normalized.split('/').any { it == ".." }) {
                    throw SecurityException("Unsafe path in Box64 package.")
                }
                if (!entry.isDirectory && normalized == "bin/box64") {
                    FileOutputStream(targetBinary).use { output -> zip.copyTo(output) }
                    binaryFound = true
                }
                zip.closeEntry()
            }
        }
        archive.delete()
        if (!binaryFound || !targetBinary.isFile || targetBinary.length() == 0L) {
            targetBinary.delete()
            throw IllegalStateException("The Box64 executable was not found in the package.")
        }
        if (!targetBinary.setExecutable(true, true) && !targetBinary.canExecute()) {
            targetBinary.delete()
            throw IllegalStateException("Android did not allow the executable permission.")
        }

        return mapOf(
            "status" to "installed-unverified",
            "path" to targetBinary.absolutePath,
            "sha256" to actualHash,
            "message" to "Downloaded, checksum-verified, and installed. Execution has not yet been tested."
        )
    }
}
