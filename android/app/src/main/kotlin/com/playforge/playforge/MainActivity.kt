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
    private val channelName = "com.playforge/runtime"
    private val box64Url = "https://github.com/sameerwade99-beep/PlayForge-Runtimes/releases/download/box64-android-50da984f1/playforge-box64-android-arm64.zip"
    private val box64Sha256 = "26046d8757de761a00b40d8d176ec38a7cf5b6a22faf8592b657171964de1976"

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, channelName)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "getDeviceInfo" -> result.success(
                        mapOf(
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

    // Minimal static Linux x86-64 ELF: exit(42), no external libraries.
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
            builder.environment()["PROOT_NO_SECCOMP"] = "1"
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
    private fun testWine(): Map<String, Any> {
        val dir = File(filesDir, "runtimes/wine")
        val root = File(dir, "rootfs-bookworm-4")
        val wine = File(root, "usr/lib/wine/wine64")
        check(File(dir, "rootfs-bookworm-4.complete").isFile && wine.isFile) { "Extract Wine first" }
        val libs = File(root, "usr/lib/x86_64-linux-gnu")
        val unix = File(libs, "wine/x86_64-unix")
        check(File(unix, "ntdll.so").isFile) { "Wine ntdll.so missing" }
        val home = File(dir, "test-home")
        check(home.isDirectory || home.mkdirs())
        val log = File.createTempFile("wine-test-", ".log", cacheDir)
        try {
            val builder = ProcessBuilder(File(applicationInfo.nativeLibraryDir, "libbox64.so").absolutePath,
                wine.absolutePath, "--version").directory(root).redirectErrorStream(true).redirectOutput(log)
            builder.environment().apply {
                put("HOME", home.absolutePath)
                put("WINEPREFIX", File(home, "prefix").absolutePath)
                put("WINEDLLPATH", unix.absolutePath)
                put("BOX64_EMULATED_LIBS", "libc.so.6:libpthread.so.0:libdl.so.2:libm.so.6: librt.so.1:libresolv.so.2".replace(" ", ""))
                put("BOX64_LD_LIBRARY_PATH", listOf(libs, unix, File(root, "lib/x86_64-linux-gnu")).joinToString(":") { it.absolutePath })
                put("BOX64_LOG", "1")
            }
            val process = builder.start()
            try {
                val finished = process.waitFor(60, TimeUnit.SECONDS)
                val exit = if (finished) process.exitValue() else -1
                val output = log.inputStream().use { input -> input.bufferedReader().let { reader -> val chars = CharArray(16384); val n = reader.read(chars); if (n > 0) String(chars, 0, n) else "" } }
                val success = exit == 0 && Regex("wine-[0-9]").containsMatchIn(output)
                return mapOf("status" to if (success) "success" else "failed",
                    "message" to "Wine guest glibc diagnostic | Exit: " + exit + "\n" + output)
            } finally {
                if (process.isAlive) process.destroyForcibly()
            }
        } finally {
            log.delete()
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
