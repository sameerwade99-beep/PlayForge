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
        return try {
            val native = File(applicationInfo.nativeLibraryDir)
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath, "--version").redirectErrorStream(true)
            builder.environment()["PROOT_LOADER"] = File(native, "libproot-loader.so").absolutePath
            builder.environment()["PROOT_TMP_DIR"] = cacheDir.absolutePath
            builder.environment().remove("PROOT_NO_SECCOMP")
            val child = builder.start()
            process = child
            if (!child.waitFor(3, TimeUnit.SECONDS)) {
                child.destroyForcibly()
                "PLAYFORGE_PROOT_VERSION_TIMEOUT"
            } else {
                val output = child.inputStream.bufferedReader().use { it.readText() }.trim()
                if (child.exitValue() == 0 && output.contains("proot", ignoreCase = true))
                    "PLAYFORGE_PROOT_VERSION_OK: $output"
                else "PLAYFORGE_PROOT_VERSION_FAILED: exit=${child.exitValue()} output=$output"
            }
        } catch (error: Exception) {
            "PLAYFORGE_PROOT_VERSION_FAILED: ${error.message}"
        } finally {
            process?.destroy()
        }
    }

    private fun box64VersionProbe(): String {
        var process: Process? = null
        return try {
            val executable = File(applicationInfo.nativeLibraryDir, "libbox64.so")
            val child = ProcessBuilder(executable.absolutePath, "--version").redirectErrorStream(true).start()
            process = child
            if (!child.waitFor(3, TimeUnit.SECONDS)) {
                child.destroyForcibly()
                "PLAYFORGE_BOX64_VERSION_TIMEOUT"
            } else {
                val output = child.inputStream.bufferedReader().use { it.readText() }.trim()
                if (child.exitValue() == 0 && output.contains("box64", ignoreCase = true))
                    "PLAYFORGE_BOX64_VERSION_OK: $output"
                else "PLAYFORGE_BOX64_VERSION_FAILED: exit=${child.exitValue()} output=$output"
            }
        } catch (error: Exception) {
            "PLAYFORGE_BOX64_VERSION_FAILED: ${error.message}"
        } finally {
            process?.destroy()
        }
    }

    private val channelName = "com.playforge/runtime"
    private val box64Url = "https://github.com/sameerwade99-beep/PlayForge-Runtimes/releases/download/box64-android-50da984f1/playforge-box64-android-arm64.zip"
    private val box64Sha256 = "26046d8757de761a00b40d8d176ec38a7cf5b6a22faf8592b657171964de1976"

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, channelName)
            .setMethodCallHandler { call, result ->
                if (call.method == "auditRuntime") {
                    Thread {
                        try {
                            val report = auditRuntime()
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
                        runOnUiThread { result.success(report) }
                    }.start()
                    return@setMethodCallHandler
                }
                if (call.method == "testX86Probe") {
                    Thread {
                        try {
                            val report = testX86Guest()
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
                            "nativeProbe" to probeResult(),
                            "processProbe" to processProbeResult(),
                            "box64VersionProbe" to box64VersionProbe(),
                            "prootVersionProbe" to prootVersionProbe(),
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

    private fun auditRuntime(): Map<String, Any> {
        val entries = listOf(
            Triple("runtimes/linux-host/debian12-arm64.tar.zst", 598917274L, "0a1543bfcad585f18d7eeb275125cb7269e344760f8332cfb42c2986b41294f6"),
            Triple("runtimes/wine/debian12-amd64.tar.zst", 251176461L, "cab8f793ed9dbc9e6ad69d54f1bf9bdfa69ff88f55f4b5556ae871bbb44a6364"),
            Triple("runtimes/x11/x11-arm64.tar.zst", 632605646L, "fb5853fa25a3c0b71580e648aa1c0477ab0a844e3fe4bbb721f288be6283fc83")
        )
        val lines = mutableListOf("READ ONLY — no runtime execution")
        val packageInfo = packageManager.getPackageInfo(packageName, 0)
        lines.add("APK version: ${packageInfo.versionName} (${if (Build.VERSION.SDK_INT >= 28) packageInfo.longVersionCode else packageInfo.versionCode.toLong()})")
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
                ls -l /root/wineserver /mnt/usr/lib/wine/${'$'}WINESERVER_BINARY
                /bin/sh /root/wineserver --version || exit 19
                echo PLAYFORGE_WINESERVER_WRAPPER_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 wineboot.exe -u
                boot_status=${'$'}?
                echo "WineBoot actual exit: ${'$'}boot_status"
                test "${'$'}boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}{WINESERVER_BINARY}
                /bin/sh /root/wineserver --version || exit 19
                echo PLAYFORGE_WINESERVER_WRAPPER_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 wineboot.exe -u
                boot_status=$?
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}?
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}{WINESERVER_BINARY}
                /bin/sh /root/wineserver --version || exit 19
                echo PLAYFORGE_WINESERVER_WRAPPER_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 wineboot.exe -u
                boot_status=${'
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}?
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}boot_status"
                test "${'" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}{WINESERVER_BINARY}
                /bin/sh /root/wineserver --version || exit 19
                echo PLAYFORGE_WINESERVER_WRAPPER_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 wineboot.exe -u
                boot_status=$?
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}?
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}{WINESERVER_BINARY}
                /bin/sh /root/wineserver --version || exit 19
                echo PLAYFORGE_WINESERVER_WRAPPER_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 wineboot.exe -u
                boot_status=${'
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}?
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}{WINESERVER_BINARY}
                /bin/sh /root/wineserver --version || exit 19
                echo PLAYFORGE_WINESERVER_WRAPPER_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 wineboot.exe -u
                boot_status=$?
                echo "WineBoot actual exit: ${'"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}?
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}{WINESERVER_BINARY}
                /bin/sh /root/wineserver --version || exit 19
                echo PLAYFORGE_WINESERVER_WRAPPER_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 wineboot.exe -u
                boot_status=${'
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}?
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}boot_status"
                test "${'" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}?
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}{WINESERVER_BINARY}
                /bin/sh /root/wineserver --version || exit 19
                echo PLAYFORGE_WINESERVER_WRAPPER_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 wineboot.exe -u
                boot_status=${'
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}?
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}?
                echo "WineBoot actual exit: ${'"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}{WINESERVER_BINARY}
                /bin/sh /root/wineserver --version || exit 19
                echo PLAYFORGE_WINESERVER_WRAPPER_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 wineboot.exe -u
                boot_status=${'
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}?
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}boot_status"
                test "${'" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}{WINESERVER_BINARY}
                /bin/sh /root/wineserver --version || exit 19
                echo PLAYFORGE_WINESERVER_WRAPPER_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 wineboot.exe -u
                boot_status=${'
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}?
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}{WINESERVER_BINARY}
                /bin/sh /root/wineserver --version || exit 19
                echo PLAYFORGE_WINESERVER_WRAPPER_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 wineboot.exe -u
                boot_status=${'
                echo "WineBoot actual exit: ${'"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}?
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}boot_status"
                test "${'" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}?
                echo "WineBoot actual exit: $boot_status"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}?
                echo "WineBoot actual exit: ${'"
                test "$boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}boot_status"
                test "${'" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

}boot_status" -eq 0 || exit 21
                echo PLAYFORGE_WINEBOOT_OK
                test -f /root/prefix/system.reg || exit 22
                test -f /root/prefix/drive_c/windows/system32/cmd.exe || exit 23
                echo PLAYFORGE_PREFIX_OK
                /usr/local/bin/box64 /mnt/usr/lib/wine/wine64 cmd.exe /c "echo PLAYFORGE_WINDOWS_CMD_OK" || exit 24
                /root/wineserver -w || exit 25
            """.trimIndent()
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", host.absolutePath, "-b", "/proc", "-b", "/sys", "-b", "/dev",
                "-b", root.absolutePath + ":/mnt", "-b", home.absolutePath + ":/root",
                "-b", tmp.absolutePath + ":/tmp", "-b", wrapper.absolutePath + ":/usr/bin/wineserver", "-w", "/root",
                "/usr/bin/env", "BOX64_LOG=1",
                "BOX64_LD_LIBRARY_PATH=/mnt/usr/lib/x86_64-linux-gnu:/mnt/lib/x86_64-linux-gnu",
                "WINEDLLPATH=/mnt/usr/lib/x86_64-linux-gnu/wine/x86_64-unix",
                "WINESERVER=/root/wineserver", "WINESERVER_BINARY=" + server, "BOX64_PATH=/root:/mnt/usr/lib/wine:/usr/local/bin", "WINEPREFIX=/root/prefix", "WINEARCH=win64",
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

    private fun testDebianProbe(): String {
        val root = File(filesDir, "runtimes/linux-host/rootfs-arm64")
        if (!root.isDirectory || !File(root.parentFile, "rootfs-arm64.complete").isFile)
            return "PLAYFORGE_DEBIAN_NOT_READY"
        val native = File(applicationInfo.nativeLibraryDir)
        var log: File? = null
        var child: Process? = null
        return try {
            val outputFile = File.createTempFile("debian-probe-", ".log", cacheDir)
            log = outputFile
            val builder = ProcessBuilder(File(native, "libproot.so").absolutePath,
                "-r", root.absolutePath, "-w", "/", "/bin/sh", "-c",
                "set -e; /bin/true; /bin/uname -m; /bin/cat /etc/debian_version; echo PLAYFORGE_DEBIAN_OK")
                .redirectErrorStream(true).redirectOutput(outputFile)
            builder.environment()["PROOT_LOADER"] = File(native, "libproot-loader.so").absolutePath
            builder.environment()["PROOT_TMP_DIR"] = cacheDir.absolutePath
            builder.environment().remove("PROOT_NO_SECCOMP")
            builder.environment()["PATH"] = "/usr/bin:/bin"
            val process = builder.start()
            child = process
            if (!process.waitFor(20, TimeUnit.SECONDS)) {
                "PLAYFORGE_DEBIAN_TIMEOUT"
            } else {
                val output = outputFile.inputStream().bufferedReader().use { reader ->
                    val chars = CharArray(4096)
                    val count = reader.read(chars)
                    if (count > 0) String(chars, 0, count) else ""
                }
                if (process.exitValue() == 0 && output.lineSequence().any { it.trim() == "PLAYFORGE_DEBIAN_OK" })
                    output
                else "PLAYFORGE_DEBIAN_FAILED: exit=${process.exitValue()}\n$output"
            }
        } catch (error: Exception) {
            "PLAYFORGE_DEBIAN_FAILED: ${error.message}"
        } finally {
            child?.let { if (it.isAlive) it.destroyForcibly() }
            log?.delete()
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
        val builder = ProcessBuilder(File(native, "libproot-termux.so").absolutePath,
            "-r", root.absolutePath, "-b", "/dev", "-b", "/proc", "-b", "/sys", "-b", tmp.absolutePath + ":/tmp", "-w", "/", "/bin/sh", "-c", script)
            .redirectErrorStream(true).redirectOutput(log)
        builder.environment().apply {
            put("LD_LIBRARY_PATH", native.absolutePath)
            put("PROOT_LOADER", File(native, "libproot-termux-loader.so").absolutePath)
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
