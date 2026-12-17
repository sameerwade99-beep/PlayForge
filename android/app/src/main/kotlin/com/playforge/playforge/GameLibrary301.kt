package com.playforge.playforge

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.provider.DocumentsContract
import android.provider.OpenableColumns
import io.flutter.plugin.common.MethodChannel
import org.json.JSONArray
import org.json.JSONObject
import java.io.DataInputStream
import java.io.InputStream
import java.util.UUID
import java.io.File
import java.security.MessageDigest
import java.util.Locale

/** SAF library and explicit private staging. Never executes or modifies source files. */
internal class GameLibrary301(private val activity: Activity) {
    companion object {
        const val CHANNEL = "com.playforge/library301"
        private const val FOLDER = 8301
        private const val EXE = 8302
        private const val MAX_FILES = 10000
        private const val MAX_EXES = 512
    }

    private val resolver = activity.contentResolver
    private val prefs = activity.getSharedPreferences("playforge_game_library_v1", Activity.MODE_PRIVATE)
    private var reply: MethodChannel.Result? = null
    private var selection: Selection? = null
    private var busy = false

    private data class Candidate(val uri: Uri, val path: String)
    private data class Selection(val grant: Uri, val folder: Boolean, val files: List<Candidate>)

    private fun rows(): JSONArray = JSONArray(prefs.getString("games", "[]") ?: "[]")
    private fun save(rows: JSONArray) {
        check(prefs.edit().putString("games", rows.toString()).commit()) { "Library storage unavailable" }
    }
    private fun asMap(row: JSONObject): Map<String, Any> = mapOf(
        "id" to row.getString("id"), "name" to row.getString("name"),
        "path" to row.getString("path"), "folder" to row.getBoolean("folder"),
        "ram" to row.optInt("ram", 3072), "cpu" to row.optInt("cpu", 8),
        "resolution" to row.optString("resolution", "1280x720"),
        "architecture" to row.getString("architecture")
    )
    private fun list(): List<Map<String, Any>> = rows().let { a ->
        (0 until a.length()).map { asMap(a.getJSONObject(it)) }
    }
    private fun find(a: JSONArray, id: String): JSONObject =
        (0 until a.length()).map { a.getJSONObject(it) }.firstOrNull { it.getString("id") == id }
            ?: error("Game not found")
    private fun checkGrant(uri: Uri): Boolean =
        resolver.persistedUriPermissions.any { it.uri == uri && it.isReadPermission }

    fun handle(call: io.flutter.plugin.common.MethodCall, result: MethodChannel.Result) {
        if (busy || reply != null) {
            result.error("BUSY", "Library operation already running", null)
            return
        }
        try {
            when (call.method) {
                "list" -> result.success(list())
                "pickFolder", "pickExe" -> {
                    selection = null
                    val folder = call.method == "pickFolder"
                    val intent = Intent(if (folder) Intent.ACTION_OPEN_DOCUMENT_TREE else Intent.ACTION_OPEN_DOCUMENT)
                    intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION)
                    if (!folder) {
                        intent.type = "*/*"
                        intent.addCategory(Intent.CATEGORY_OPENABLE)
                    }
                    reply = result
                    try { activity.startActivityForResult(intent, if (folder) FOLDER else EXE) }
                    catch (e: Exception) { reply = null; throw e }
                }
                "cancelSelection" -> { selection = null; result.success(null) }
                "add" -> {
                    val selected = checkNotNull(selection) { "No current file selection" }
                    val index = checkNotNull(call.argument<Int>("index"))
                    val candidate = selected.files[index]
                    work(result) {
                        val architecture = inspect(candidate.uri)
                        val a = rows()
                        val existing = (0 until a.length()).map { a.getJSONObject(it) }.firstOrNull {
                            it.getString("uri") == candidate.uri.toString()
                        }
                        val hadGrant = checkGrant(selected.grant)
                        resolver.takePersistableUriPermission(selected.grant, Intent.FLAG_GRANT_READ_URI_PERMISSION)
                        try {
                            if (existing != null) {
                                existing.put("grant", selected.grant.toString()).put("architecture", architecture)
                                save(a)
                                return@work asMap(existing)
                            }
                            val row = JSONObject().put("id", UUID.randomUUID().toString())
                                .put("name", candidate.path.substringAfterLast('/').dropLast(4))
                                .put("uri", candidate.uri.toString()).put("grant", selected.grant.toString())
                                .put("path", candidate.path).put("folder", selected.folder)
                                .put("architecture", architecture)
                                .put("ram", 3072).put("cpu", 8).put("resolution", "1280x720")
                            a.put(row)
                            save(a)
                            asMap(row)
                        } catch (e: Exception) {
                            if (!hadGrant) runCatching { resolver.releasePersistableUriPermission(selected.grant, Intent.FLAG_GRANT_READ_URI_PERMISSION) }
                            throw e
                        }
                    }
                    selection = null
                }
                "settings" -> {
                    val a = rows()
                    val row = find(a, checkNotNull(call.argument<String>("id")))
                    val name = checkNotNull(call.argument<String>("name")).trim()
                    val cpu = checkNotNull(call.argument<Int>("cpu"))
                    val ram = checkNotNull(call.argument<Int>("ram"))
                    val resolution = checkNotNull(call.argument<String>("resolution"))
                    require(name.isNotEmpty() && name.length <= 120)
                    require(cpu in listOf(2, 4, 8) && ram in listOf(2048, 3072, 4096))
                    require(resolution in listOf("960x540", "1280x720", "1920x1080"))
                    row.put("name", name).put("cpu", cpu).put("ram", ram).put("resolution", resolution)
                    save(a)
                    result.success(asMap(row))
                }
                "remove" -> {
                    val a = rows()
                    val row = find(a, checkNotNull(call.argument<String>("id")))
                    val remaining = JSONArray()
                    for (i in 0 until a.length()) {
                        val item = a.getJSONObject(i)
                        if (item.getString("id") != row.getString("id")) remaining.put(item)
                    }
                    save(remaining)
                    // Keep the persisted grant: other library records or runtime imports may share it.
                    // Removing the record never removes source files or other app data.
                    result.success(null)
                }
                "discardPrepared" -> {
                    val row = find(rows(), checkNotNull(call.argument<String>("id")))
                    work(result) {
                        val id = UUID.fromString(row.getString("id")).toString()
                        File(activity.cacheDir, "external-game-306").listFiles()
                            ?.filter { it.name.startsWith("$id-") }?.forEach {
                                check(it.deleteRecursively()) { "Cannot clear staged cache" }
                            }
                        null
                    }
                }
                "prepare" -> {
                    val row = find(rows(), checkNotNull(call.argument<String>("id")))
                    work(result) { prepare(row) }
                }
                "verify" -> {
                    val row = find(rows(), checkNotNull(call.argument<String>("id")))
                    work(result) {
                        check(checkGrant(Uri.parse(row.getString("grant")))) { "Folder or file permission expired; add it again" }
                        val arch = inspect(Uri.parse(row.getString("uri")))
                        check(arch == row.getString("architecture")) { "Executable architecture changed" }
                        mapOf("architecture" to arch, "status" to "verified_header")
                    }
                }
                else -> result.notImplemented()
            }
        } catch (e: Exception) {
            result.error("LIBRARY_ERROR", e.message ?: e.javaClass.simpleName, null)
        }
    }

    private fun work(result: MethodChannel.Result, action: () -> Any?) {
        busy = true
        Thread {
            val outcome = runCatching(action)
            activity.runOnUiThread {
                busy = false
                outcome.fold({ result.success(it) }, { result.error("LIBRARY_ERROR", it.message ?: it.javaClass.simpleName, null) })
            }
        }.start()
    }

    fun onActivityResult(request: Int, code: Int, data: Intent?): Boolean {
        if (request != FOLDER && request != EXE) return false
        val result = reply ?: return true
        reply = null
        val uri = data?.data
        if (code != Activity.RESULT_OK || uri == null) {
            result.success(null)
            return true
        }
        val folder = request == FOLDER
        work(result) {
            require(uri.scheme == "content") { "Unsupported document provider" }
            val files = if (folder) scanFolder(uri) else {
                val name = resolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)
                    ?.use { if (it.moveToFirst()) it.getString(0) else null }
                    ?: error("Cannot read file name")
                require(name.endsWith(".exe", ignoreCase = true)) { "Select a Windows EXE file" }
                listOf(Candidate(uri, name))
            }
            check(files.isNotEmpty()) { "No EXE files found in the selected folder" }
            selection = Selection(uri, folder, files)
            files.map { it.path }
        }
        return true
    }

    private fun scanFolder(tree: Uri): List<Candidate> {
        val root = DocumentsContract.getTreeDocumentId(tree)
        val queue = ArrayDeque<Triple<String, String, Int>>()
        queue.add(Triple(root, "", 0))
        val visited = mutableSetOf(root)
        val files = mutableListOf<Candidate>()
        var count = 0
        val idCol = DocumentsContract.Document.COLUMN_DOCUMENT_ID
        val nameCol = DocumentsContract.Document.COLUMN_DISPLAY_NAME
        val typeCol = DocumentsContract.Document.COLUMN_MIME_TYPE
        while (queue.isNotEmpty()) {
            val (id, prefix, depth) = queue.removeFirst()
            val children = DocumentsContract.buildChildDocumentsUriUsingTree(tree, id)
            val cursor = resolver.query(children, arrayOf(idCol, nameCol, typeCol), null, null, null)
                ?: error("Cannot read folder contents")
            cursor.use {
                while (it.moveToNext()) {
                    check(++count <= MAX_FILES) { "Folder is too large; choose a more specific game folder" }
                    val child = it.getString(0)
                    val name = it.getString(1)
                    val mime = it.getString(2)
                    if (!visited.add(child)) continue
                    val path = prefix + name
                    if (mime == DocumentsContract.Document.MIME_TYPE_DIR) {
                        check(depth < 16) { "Folder is too deeply nested" }
                        queue.add(Triple(child, path + "/", depth + 1))
                    } else if (name.endsWith(".exe", ignoreCase = true)) {
                        check(files.size < MAX_EXES) { "Too many EXE files; choose a more specific folder" }
                        files.add(Candidate(DocumentsContract.buildDocumentUriUsingTree(tree, child), path))
                    }
                }
            }
        }
        return files.sortedBy { it.path.lowercase() }
    }

    /** A fresh private cache snapshot, not guest execution. No host folder is shared with Wine. */
    private fun prepare(row: JSONObject): Map<String, Any> {
        val grant = Uri.parse(row.getString("grant"))
        check(checkGrant(grant)) { "Folder or file permission expired; add it again" }
        val entry = row.getString("path")
        val selected = Uri.parse(row.getString("uri"))
        val candidates = if (row.getBoolean("folder")) stageCandidates(grant) else listOf(Candidate(selected, entry))
        check(candidates.count { it.uri == selected && it.path == entry } == 1) { "Game entry changed; add it again" }
        val id = UUID.fromString(row.getString("id")).toString()
        val root = File(activity.cacheDir, "external-game-306")
        check(root.isDirectory || root.mkdirs()) { "Cannot create private staging cache" }
        val temp = File(root, "$id-${UUID.randomUUID()}")
        check(temp.mkdir()) { "Cannot create fresh staging directory" }
        try {
            val gameDir = File(temp, "files")
            check(gameDir.mkdir())
            val manifest = JSONArray()
            var total = 0L
            val seen = mutableSetOf<String>()
            for (candidate in candidates.sortedBy { it.path }) {
                val normalized = GameStage306.relative(candidate.path)
                require(seen.add(normalized.lowercase(Locale.ROOT))) { "Conflicting Windows game paths" }
                val target = File(gameDir, normalized)
                check(target.parentFile!!.isDirectory || target.parentFile!!.mkdirs()) { "Cannot create game folder" }
                check(target.createNewFile()) { "Duplicate game path" }
                val source = resolver.openInputStream(candidate.uri) ?: error("Cannot open game file")
                val copied = source.use { input ->
                    target.outputStream().use { output ->
                        GameStage306.copy(input, output, GameStage306.MAX_BYTES - total) {
                            check(temp.usableSpace >= 1024L * 1024 * 1024) { "Insufficient staging storage" }
                        }
                    }
                }
                total += copied.first
                manifest.put(JSONObject().put("path", normalized).put("bytes", copied.first).put("sha256", copied.second))
            }
            val stagedEntry = File(gameDir, GameStage306.relative(entry))
            val arch = stagedEntry.inputStream().use(GamePe301::inspect)
            check(arch == row.getString("architecture")) { "Executable architecture changed" }
            val cpu = row.optInt("cpu", 8)
            val ram = row.optInt("ram", 3072)
            val resolution = row.optString("resolution", "1280x720")
            val profile = GameStage306.profile(cpu, ram, resolution)
            val report = JSONObject().put("schema", 1).put("entry", entry).put("architecture", arch)
                .put("files", manifest).put("bytes", total).put("wine", "11")
                .put("cpu", cpu).put("ramMiB", ram).put("resolution", resolution)
                .put("requestedQemuResourceArgs", JSONArray(profile)).put("executed", false)
                .put("executionAuthorized", false)
            File(temp, "manifest.json").writeText(report.toString())
            // Remove only snapshots belonging to this record after the new one succeeds.
            root.listFiles()?.filter { it != temp && it.name.startsWith("$id-") }?.forEach { it.deleteRecursively() }
            return mapOf("status" to "staged_not_executed", "files" to candidates.size, "bytes" to total,
                "cpu" to cpu, "ram" to ram, "resolution" to resolution, "architecture" to arch)
        } catch (e: Exception) {
            temp.deleteRecursively()
            throw e
        }
    }

    private fun stageCandidates(tree: Uri): List<Candidate> {
        val root = DocumentsContract.getTreeDocumentId(tree)
        val queue = ArrayDeque<Triple<String, String, Int>>()
        queue.add(Triple(root, "", 0))
        val visited = mutableSetOf(root)
        val files = mutableListOf<Candidate>()
        val paths = mutableSetOf<String>()
        var count = 0
        val columns = arrayOf(DocumentsContract.Document.COLUMN_DOCUMENT_ID,
            DocumentsContract.Document.COLUMN_DISPLAY_NAME, DocumentsContract.Document.COLUMN_MIME_TYPE)
        while (queue.isNotEmpty()) {
            val (id, prefix, depth) = queue.removeFirst()
            val children = DocumentsContract.buildChildDocumentsUriUsingTree(tree, id)
            val cursor = resolver.query(children, columns, null, null, null) ?: error("Cannot read game folder")
            cursor.use {
                while (it.moveToNext()) {
                    check(++count <= MAX_FILES) { "Game folder exceeds staging file limit" }
                    val child = it.getString(0)
                    val name = it.getString(1)
                    val path = prefix + GameStage306.component(name)
                    require(visited.add(child) && paths.add(path.lowercase(Locale.ROOT))) { "Duplicate or cyclic game folder" }
                    if (it.getString(2) == DocumentsContract.Document.MIME_TYPE_DIR) {
                        check(depth < 16) { "Game folder is too deeply nested" }
                        queue.add(Triple(child, "$path/", depth + 1))
                    } else {
                        files.add(Candidate(DocumentsContract.buildDocumentUriUsingTree(tree, child), path))
                    }
                }
            }
        }
        return files
    }

    private fun inspect(uri: Uri): String = resolver.openInputStream(uri)?.use(GamePe301::inspect)
        ?: error("Cannot open executable")
}

/** Header preflight, not a compatibility or safety verdict. Bounded reads, no execution. */
internal object GamePe301 {
    fun inspect(source: InputStream): String {
        val input = DataInputStream(source)
        val dos = ByteArray(64)
        input.readFully(dos)
        require(dos[0] == 0x4d.toByte() && dos[1] == 0x5a.toByte()) { "Not a Windows PE executable" }
        fun u8(a: ByteArray, i: Int) = a[i].toInt() and 255
        fun u16(a: ByteArray, i: Int) = u8(a, i) or (u8(a, i+1) shl 8)
        val offset = (0..3).fold(0L) { v, i -> v or (u8(dos, 60+i).toLong() shl (8*i)) }
        require(offset in 64L..1048576L) { "Invalid PE header offset" }
        var remaining = offset.toInt() - 64
        while (remaining > 0) {
            val skipped = input.skipBytes(remaining)
            if (skipped == 0) { input.readByte(); remaining-- } else remaining -= skipped
        }
        val pe = ByteArray(26)
        input.readFully(pe)
        require(pe[0] == 0x50.toByte() && pe[1] == 0x45.toByte() && pe[2] == 0.toByte() && pe[3] == 0.toByte()) { "Invalid PE signature" }
        val characteristics = u16(pe, 22)
        require(characteristics and 2 != 0 && characteristics and 0x2000 == 0) { "Not a standalone executable" }
        val optionalSize = u16(pe, 20)
        require(optionalSize >= 2) { "Missing PE optional header" }
        return when (u16(pe, 4) to u16(pe, 24)) {
            0x14c to 0x10b -> "x86"
            0x8664 to 0x20b -> "x86_64"
            else -> error("Unsupported Windows PE architecture")
        }
    }
}

/** Pure JVM helpers used by staging; requested arguments are not an execution authorization. */
internal object GameStage306 {
    const val MAX_BYTES = 128L * 1024 * 1024 * 1024
    fun component(name: String): String {
        require(name.isNotEmpty() && name != "." && name != ".." && name.length <= 255)
        require(name.none { it.code < 32 || it in "/\\:\"<>|?*" } && !name.endsWith(".") && !name.endsWith(" "))
        val stem = name.substringBefore('.').uppercase(Locale.ROOT)
        require(stem !in setOf("CON", "PRN", "AUX", "NUL") && !stem.matches(Regex("(COM|LPT)[1-9]")))
        return name
    }
    fun relative(path: String): String = path.split('/').map(::component).joinToString("/")
    fun profile(cpu: Int, ram: Int, resolution: String): List<String> {
        require(cpu in listOf(2, 4, 8) && ram in listOf(2048, 3072, 4096))
        require(resolution in listOf("960x540", "1280x720", "1920x1080"))
        return listOf("-smp", cpu.toString(), "-m", ram.toString())
    }
    fun copy(source: InputStream, output: java.io.OutputStream, limit: Long, checkSpace: () -> Unit): Pair<Long, String> {
        require(limit >= 0)
        val digest = MessageDigest.getInstance("SHA-256")
        val buffer = ByteArray(1024 * 1024)
        var size = 0L
        while (true) {
            val n = source.read(buffer)
            if (n < 0) break
            check(n > 0) { "Game file provider stalled" }
            check(n.toLong() <= limit - size) { "Game exceeds staging byte limit" }
            checkSpace()
            output.write(buffer, 0, n)
            digest.update(buffer, 0, n)
            size += n
        }
        return size to digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
    }
}
