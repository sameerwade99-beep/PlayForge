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
                        val tests = listOf("libproot.so", "libzstdtool.so").map { name -> testTool(name) }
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
