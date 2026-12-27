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
internal class GameLibrary301(private val activity: Activity, private val testFixedTransfer308: () -> Map<String, Any>, private val testFixedProfile309: (Int) -> Map<String, Any>, private val runPreparedGame317: (Pair<File, PreparedSession316.Meta>, Boolean, Boolean, Boolean) -> Map<String, Any>, private val testAccelerated353: () -> Map<String, Any>, private val runDirectGame355: (Uri, List<AndroidDirectBridge355.Document>, String, Boolean, Boolean, Boolean) -> Map<String, Any>, private val runPerfNoHash426:(PerfAdmission426.Run)->Map<String,Any>) {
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
        // Only narrow typed control methods may bypass the library's busy guard.
        if (call.method in setOf("libraryLive328Poll","libraryLive328Tap","libraryLive328Stop")) {
            try {
                val session = LibraryLive328.active()
                val now = android.os.SystemClock.elapsedRealtime()
                when (call.method) {
                    "libraryLive328Poll" -> {
                        val map = session?.poll(now,call.argument<Int>("after") ?: 0, call.argument<Boolean>("fast") == true, call.argument<Boolean>("refresh") == true)?.toMutableMap()
                        if(map!=null)SyntheticSession390.active()?.let { if(session===it.live)map["notice"]=it.notice() }
                        val frame = map?.remove("frame") as? LibraryLive328.Frame
                        if (frame != null && map != null) {
                            val bitmap = android.graphics.Bitmap.createBitmap(frame.argb(),256,144,android.graphics.Bitmap.Config.ARGB_8888)
                            try {
                                val png = java.io.ByteArrayOutputStream()
                                check(bitmap.compress(android.graphics.Bitmap.CompressFormat.PNG,100,png))
                                val bytes = png.toByteArray()
                                check(bytes.size in 1..200000)
                                map["png"] = bytes
                            } finally { bitmap.recycle() }
                        }
                        result.success(map)
                    }
                    "libraryLive328Tap" -> {
                        val token = call.argument<Number>("token")?.toLong() ?: -1L
                        result.success(session?.tap(token,call.argument<Int>("sequence") ?: -1,
                            call.argument<Int>("x") ?: -1,call.argument<Int>("y") ?: -1,now) == true)
                    }
                    "libraryLive328Stop" -> {
                        val token=call.argument<Number>("token")?.toLong() ?: -1L
                        val synthetic=SyntheticSession390.active()
                        result.success(if(synthetic!=null && session===synthetic.live && token==-1L)synthetic.live.stop(synthetic.live.token) else session?.stop(token)==true)
                    }
                }
            } catch (e: Exception) {
                result.error("LIVE_PREVIEW_ERROR",e.message ?: e.javaClass.simpleName,null)
            }
            return
        }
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
                "testFixedTransfer308" -> {
                    check(call.arguments == null) { "Fixed test does not accept arguments" }
                    work(result) { testFixedTransfer308() }
                }
                "testFixedProfile309" -> {
                    val cpu = call.arguments as? Int ?: error("Fixed profile must be integer")
                    check(cpu == 4 || cpu == 8 || cpu == 312 || cpu == 313 || cpu == 314 || cpu == 315 || cpu == 316) { "Unreviewed fixed profile" }
                    work(result) { testFixedProfile309(cpu) }
                }
                "buildGuestDisk" -> {
                    val row = find(rows(), checkNotNull(call.argument<String>("id")))
                    work(result) { buildGuestDisk(row) }
                }
                "launchPreparedGame317" -> {
                    val row = find(rows(), checkNotNull(call.argument<String>("id")))
                    var accepted = false
                    busy = true
                    try {
                        android.app.AlertDialog.Builder(activity)
                            .setTitle("Experimental offline Wine session")
                            .setMessage("Run the selected prepared Windows executable? Only use software you trust. Offline disposable Wine VM. Selected Godot sessions can request bounded root previews and single XTEST clicks; not video, validated game controls, sound or persistent saves. VM boot limit 60 minutes. Leaving the app stops the session. Four workers selects the reconstructed root when imported; otherwise it uses the original. Two workers requires the original.")
                            .setNegativeButton("Cancel", null)
                            .setNeutralButton("4 workers (auto root)") { _, _ ->
                                accepted = true
                                work(result) { runPreparedGame317(preparedSelection317(row), true,false,false) }
                            }
                            .setPositiveButton("Run (2 workers)") { _, _ ->
                                accepted = true
                                work(result) { runPreparedGame317(preparedSelection317(row), false,false,false) }
                            }
                            .setOnDismissListener {
                                if (!accepted) {
                                    busy = false
                                    result.success(mapOf("status" to "cancelled"))
                                }
                            }.show()
                    } catch (e: Exception) {
                        busy = false
                        throw e
                    }
                }
                "launchDirectGame355" -> {
                    val row=find(rows(),checkNotNull(call.argument<String>("id")))
                    check(row.getBoolean("folder")) {"Choose the full game folder for direct launch"}
                    // Capture the exact persisted selection once, before confirmation.
                    // Only a safe display basename is shown; URI/path do not appear in reports.
                    val selectedEntry422=row.getString("path")
                    val selectedName422=SelectedLaunch422.basename(selectedEntry422)
                    val selectedUri422=Uri.parse(row.getString("uri"))
                    val selectedGrant422=Uri.parse(row.getString("grant"))
                    var accepted=false
                    busy=true
                    try {
                        val choices=android.widget.RadioGroup(activity).apply { orientation=android.widget.LinearLayout.VERTICAL }
                        val normal=android.widget.RadioButton(activity).apply {
                            id=android.view.View.generateViewId();text="Run selected game (original backend)"
                        }
                        val original=android.widget.RadioButton(activity).apply {
                            id=android.view.View.generateViewId();text="Graphics inventory only (original backend, synthetic, no game scan)"
                        }
                        val zink=android.widget.RadioButton(activity).apply {
                            id=android.view.View.generateViewId();text="Graphics inventory + Zink Adreno (PF388 required, no game scan)"
                        }
                        val desktop=android.widget.RadioButton(activity).apply {
                            id=android.view.View.generateViewId();text="Graphics inventory + Zink Desktop Adreno (PF394 required, no game scan)"
                        }
                        val desktopGame=android.widget.RadioButton(activity).apply {
                            id=android.view.View.generateViewId();text="Run selected game + Zink Desktop Adreno (PF394, experimental offline)"
                        }
                        val liveScreen=android.widget.RadioButton(activity).apply {
                            id=android.view.View.generateViewId();text="Live Screen 720p + Zink Desktop Adreno / الشاشة المباشرة (PF394 module, offline)"
                        }
                        val adaptive=android.widget.RadioButton(activity).apply {
                            id=android.view.View.generateViewId();text="7. Quiet Adaptive PFA4 Live Screen 720p / شاشة مباشرة تكيفية موثقة (PF394, offline)"
                        }
                        val keyboard=android.widget.RadioButton(activity).apply {
                            id=android.view.View.generateViewId();text="8. Quiet Adaptive PFA4 + Keyboard / شاشة ولوحة مفاتيح (ASCII, PF394, offline)"
                        }
                        val privateUser=android.widget.RadioButton(activity).apply {
                            id=android.view.View.generateViewId();text="9. Keyboard + Private user (session only) / لوحة مفاتيح ومجلد مستخدم مؤقت 8MiB"
                        }
                        val optimized=android.widget.RadioButton(activity).apply {
                            id=android.view.View.generateViewId();text="10. Optimized Live Screen + Keyboard + Esc + Private user (session only) / شاشة محسنة ومجلد مؤقت"
                        }
                        choices.addView(normal);choices.addView(original);choices.addView(zink);choices.addView(desktop);choices.addView(desktopGame);choices.addView(liveScreen);choices.addView(adaptive);choices.addView(keyboard);choices.addView(privateUser);choices.addView(optimized);choices.check(normal.id)
                        val launchIds422=listOf(normal.id,original.id,zink.id,desktop.id,desktopGame.id,liveScreen.id,adaptive.id,keyboard.id,privateUser.id,optimized.id)
                        fun mode422()=SelectedLaunch422.mode(choices.checkedRadioButtonId,launchIds422)
                        val commonText422="All seven selected-game options verify the selected folder in place. Quiet PFA4 uses adaptive verified frames without Wine debug tracing; option 6 retains the original verified PFS2 route. Live Screen displays actual 720p guest pixels with bounded single taps and a Stop button; options 8, 9 and 10 support explicit printable ASCII, Backspace and Enter. Option 10 uses optimized verified capture and an explicit guest Esc/Back button. Options 9 and 10 permit writes only in a disposable private user folder (8 MiB maximum backing; less usable), requires a root-level EXE and absent or empty lowercase user folder, and discards all session data on exit; no persistent save. Other paths remain read-only; no passwords, gamepad, sound, gameplay FPS or online certification. All graphics inventory options use a reviewed app-owned fixture only, without reading the selected folder or HDD. Offline reviewed direct profile: 8 vCPU, 4 GiB guest RAM, 1280x720 guest desktop. Saved per-game CPU/RAM/resolution settings are not applied to this direct path. Steam/Rockstar authentication and online play are not supported by this offline path. No source writes, validated game compatibility or FPS proof. Leaving the app or disconnecting storage stops the session. Only run trusted software."
                        val dialog422=android.app.AlertDialog.Builder(activity)
                            .setTitle("Experimental read-only direct game")
                            .setMessage(SelectedLaunch422.Mode.SELECTED_ORIGINAL.detail(selectedName422)+"\n\n"+commonText422)
                            .setView(DirectChoiceStyle394.content(choices,listOf(normal,original,zink,desktop,desktopGame,liveScreen,adaptive,keyboard,privateUser,optimized)))
                            .setNegativeButton("Cancel",null)
                            .setPositiveButton(SelectedLaunch422.Mode.SELECTED_ORIGINAL.button()) { _,_ ->
                                val mode=mode422()
                                if(mode==null){accepted=true;busy=false;result.error("LIBRARY_ERROR","No reviewed launch option selected",null);return@setPositiveButton}
                                val liveOnly416=mode.liveOnly
                                val graphicsOnly=mode.graphicsOnly
                                val zinkOnly=mode.zinkOnly
                                val desktopOnly=mode.desktopOnly
                                accepted=true
                                val synthetic=if(graphicsOnly)try{SyntheticSession390.begin(activity)}catch(e:Exception){busy=false;result.error("LIBRARY_ERROR",e.message?:"Synthetic session unavailable",null);return@setPositiveButton} else null
                                val selected395=if(!graphicsOnly&&desktopOnly)try{SelectedDesktopSession395.begin(activity,liveOnly416,mode.adaptive435,mode.keyboard436,mode.privateUser438,mode.optimized443)}catch(e:Exception){busy=false;result.error("LIBRARY_ERROR",e.message?:"Desktop session unavailable",null);return@setPositiveButton} else null
                                work(result) {
                                    if(synthetic!=null) {
                                        try {
                                            synthetic.check()
                                            val outcome=runDirectGame355(Uri.EMPTY,emptyList(),SyntheticFixture390.ENTRY,true,zinkOnly,desktopOnly)
                                            synthetic.phase(if(outcome["status"]=="library_session_complete")SyntheticSession390.Phase.COMPLETE else SyntheticSession390.Phase.FAILED)
                                            synthetic.report(outcome)
                                        }catch(e:Exception){
                                            synthetic.phase(SyntheticSession390.Phase.FAILED)
                                            synthetic.failure(e)
                                        }finally{SyntheticSession390.end(synthetic)}
                                    }else{
                                    try {
                                    selected395?.let { it.phase(SelectedDesktopSession395.Phase.MODULE);DesktopModule393.verify(activity){it.check()};it.phase(SelectedDesktopSession395.Phase.SCAN) }
                                    val grant=selectedGrant422
                                    check(checkGrant(grant)) {"Folder permission expired; add it again"}
                                    val entry=selectedEntry422
                                    val selected=selectedUri422
                                    if(mode.privateUser438)PrivateUser438.requireRootEntry(entry)
                                    val candidates=if(selected395!=null)stageCandidates(grant,selected395.signal,mode.privateUser438){selected395.check()} else stageCandidates(grant)
                                    check(candidates.count{it.uri==selected&&it.path==entry}==1) {"Game entry changed; add it again"}
                                    if(mode.privateUser438)checkNotNull(selected395).admitPrivateUser438(entry,candidates.map{it.path})
                                    val docs=candidates.map{c->
                                        selected395?.check()
                                        val path=GameStage306.relative(c.path)
                                        check(path==c.path)
                                        val bytes=(if(selected395==null)resolver.query(c.uri,arrayOf(android.provider.OpenableColumns.SIZE),null,null,null) else resolver.query(c.uri,arrayOf(android.provider.OpenableColumns.SIZE),null,null,null,selected395.signal))?.use { cursor ->
                                            check(cursor.moveToFirst()&&!cursor.isNull(0)) {"Game document size unavailable"}
                                            cursor.getLong(0)
                                        } ?: error("Game document size unavailable")
                                        check(bytes>=0) {"Invalid game document size"}
                                        AndroidDirectBridge355.Document(path,bytes,c.uri)
                                    }
                                    val outcome=runDirectGame355(grant,docs,entry,false,false,desktopOnly)
                                    selected395?.phase(if(outcome["status"]=="library_session_complete")SelectedDesktopSession395.Phase.COMPLETE else SelectedDesktopSession395.Phase.FAILED)
                                    selected395?.report(outcome)?:outcome
                                    }catch(e:Exception){
                                        if(selected395==null)throw e
                                        selected395.phase(SelectedDesktopSession395.Phase.FAILED)
                                        selected395.failure(e)
                                    }finally{if(selected395!=null)SelectedDesktopSession395.end(selected395)}
                                    }
                                }
                            }
                            .setOnDismissListener {
                                if(!accepted){busy=false;result.success(mapOf("status" to "cancelled"))}
                            }.show()
                        fun refreshConfirmation422(){
                            val mode=mode422()
                            val action=dialog422.getButton(android.app.AlertDialog.BUTTON_POSITIVE)
                            action.isEnabled=mode!=null
                            action.text=mode?.button()?:"Choose a launch option"
                            dialog422.setMessage((mode?.detail(selectedName422)?:"Choose a reviewed launch option")+"\n\n"+commonText422)
                        }
                        choices.setOnCheckedChangeListener{_,_->refreshConfirmation422()}
                        refreshConfirmation422()
                    } catch(e:Exception) {
                        busy=false
                        throw e
                    }
                }
                "launchAcceleratedGame353", "testAccelerated353" -> {
                    val fixture = call.method == "testAccelerated353"
                    check(!fixture || call.arguments == null) { "Fixed diagnostic accepts no arguments" }
                    val row = if (fixture) null else find(rows(),checkNotNull(call.argument<String>("id")))
                    if (row != null) check(row.optInt("cpu",8)==8 && row.optInt("ram",3072)==3072 &&
                        row.optString("resolution","1280x720")=="1280x720") { "PF353 requires 8 CPU, 3072 MiB and 1280x720" }
                    var accepted = false
                    busy = true
                    try {
                        android.app.AlertDialog.Builder(activity)
                            .setTitle(if (fixture) "PF353 fixed Windows GPU window diagnostic" else "PF353 experimental VirGL launch")
                            .setMessage(if (fixture) "Run a fixed reviewed offline Windows test, not a game? Uses the existing reviewed Wine root and creates temporary files only. Wait for the green window, tap inside it to verify the red window, then copy the report. No audio or FPS proof." else "Launch this trusted prepared Windows executable with experimental VirGL? Uses disposable reviewed Wine root. No network, validated game controls, audio, persistent saves or game compatibility proof. Leaving the app stops the session.")
                            .setNegativeButton("Cancel",null)
                            .apply{if(fixture)setNeutralButton("Fixed PERF test") { _,_ ->
                                accepted=true
                                val runs=if(PerfSession426.canTime())PerfAdmission426.Run.values().toList() else listOf(PerfAdmission426.Run.CORRECTNESS_PFP2)
                                android.app.AlertDialog.Builder(activity).setTitle("PF426 fixed benchmark only / اختبار أداء ثابت")
                                    .setItems(runs.map{when(it){
                                        PerfAdmission426.Run.CORRECTNESS_PFP2->"1. PFP2 correctness (NO frame integrity)"
                                        PerfAdmission426.Run.TIMING_PFS2->"2. PFS2 timing calibration (fixed fixture)"
                                        PerfAdmission426.Run.TIMING_PFP2->"3. PFP2 timing (NO frame integrity)"
                                    }}.toTypedArray()){_,i->work(result){runPerfNoHash426(runs[i])}}
                                    .setOnCancelListener{busy=false;result.success(mapOf("status" to "cancelled"))}.show()
                            }}
                            .setPositiveButton("Run VirGL") { _,_ ->
                                accepted = true
                                work(result) {
                                    if (fixture) testAccelerated353()
                                    else runPreparedGame317(preparedSelection317(checkNotNull(row)),true,true,false)
                                }
                            }
                            .setOnDismissListener {
                                if (!accepted) { busy=false; result.success(mapOf("status" to "cancelled")) }
                            }.show()
                    } catch (e: Exception) { busy=false; throw e }
                }
                "validatePreparedSession" -> {
                    val row = find(rows(), checkNotNull(call.argument<String>("id")))
                    work(result) { validatePreparedSession(row) }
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

    /** Create a data-only USTAR block image from a previously verified private snapshot. */
    private fun buildGuestDisk(row: JSONObject): Map<String, Any> {
        val id = UUID.fromString(row.getString("id")).toString()
        val root = File(activity.cacheDir.canonicalFile, "external-game-306")
        val candidates = root.listFiles()?.filter { it.isDirectory && it.name.startsWith("$id-") &&
            File(it, "manifest.json").isFile } ?: emptyList()
        check(candidates.size == 1) { "Prepare game files again before creating the guest disk" }
        val snapshot = candidates.single()
        check(snapshot.canonicalFile == snapshot.absoluteFile) { "Invalid snapshot path" }
        val manifestFile = File(snapshot, "manifest.json")
        check(manifestFile.canonicalFile == manifestFile.absoluteFile && manifestFile.length() in 1L..16777216L)
        val manifest = JSONObject(manifestFile.readText())
        check(manifest.getInt("schema") == 1 && !manifest.getBoolean("executed") &&
            !manifest.getBoolean("executionAuthorized"))
        val entry = manifest.getString("entry")
        check(entry == row.getString("path") && manifest.getString("architecture") == row.getString("architecture"))
        val cpu = row.optInt("cpu", 8)
        val ram = row.optInt("ram", 3072)
        val resolution = row.optString("resolution", "1280x720")
        GameStage306.profile(cpu, ram, resolution)
        val entries = manifest.getJSONArray("files")
        check(entries.length() in 1..MAX_FILES)
        val files = (0 until entries.length()).map { index ->
            val item = entries.getJSONObject(index)
            GameDisk307.Entry(item.getString("path"), item.getLong("bytes"), item.getString("sha256"))
        }
        check(files.any { it.path == entry })
        val size = GameDisk307.diskBytes(files)
        check(files.sumOf { it.bytes } == manifest.getLong("bytes"))
        check(size <= snapshot.usableSpace - 1073741824L) { "Not enough free storage for the separate guest disk" }
        val temp = File(snapshot, "disk307-${UUID.randomUUID()}")
        check(temp.mkdir())
        try {
            val disk = File(temp, "game.raw")
            val checksums = File(temp, "expected.sha256")
            val proof = GameDisk307.write(File(snapshot, "files"), files, disk, checksums) {
                check(temp.usableSpace >= 1073741824L) { "Insufficient guest disk storage" }
            }
            check(proof.bytes == size)
            val eligibility = SessionPreparation314.eligibility(proof.bytes, cpu, ram, resolution)
            val sessionHash = if (eligibility == "eligible")
                SessionPreparation314.write(temp, entry, proof, cpu, ram, resolution) else ""
            val sessionStatus = if (sessionHash.isNotEmpty()) "config_ready_not_executed" else eligibility
            File(temp, "manifest307.json").writeText(JSONObject()
                .put("schema", 1).put("entry", entry).put("cpu", cpu).put("ramMiB", ram)
                .put("resolution", resolution).put("diskBytes", proof.bytes)
                .put("diskSha256", proof.sha256).put("checksumsSha256", proof.checksumsSha256)
                .put("files", files.size).put("sessionStatus", sessionStatus).put("sessionConfigSha256", sessionHash)
                .put("executed", false).put("executionAuthorized", false).toString())
            snapshot.listFiles()?.filter { it != temp && it.name.startsWith("disk307-") }?.forEach { it.deleteRecursively() }
            return mapOf("status" to "disk_not_executed", "files" to files.size, "bytes" to proof.bytes,
                "sha256" to proof.sha256, "cpu" to cpu, "ram" to ram, "resolution" to resolution,
                "sessionStatus" to sessionStatus, "sessionConfigSha256" to sessionHash)
        } catch (e: Exception) {
            temp.deleteRecursively()
            throw e
        }
    }

    /** Validates a private prepared disk through the reviewed staging bridge, without executing it. */
    private fun preparedSelection317(row: JSONObject): Pair<File, PreparedSession316.Meta> {
        val id = UUID.fromString(row.getString("id")).toString()
        check(checkGrant(Uri.parse(row.getString("grant")))) { "Folder or file permission expired" }
        val root = File(activity.cacheDir.canonicalFile, "external-game-306")
        val snapshots = root.listFiles()?.filter { it.isDirectory && it.name.startsWith("$id-") &&
            File(it, "manifest.json").isFile } ?: emptyList()
        check(snapshots.size == 1) { "Prepare game files first" }
        val snapshot = snapshots.single()
        check(snapshot.canonicalFile == snapshot.absoluteFile)
        val disks = snapshot.listFiles()?.filter { it.isDirectory && it.name.startsWith("disk307-") &&
            File(it, "manifest307.json").isFile } ?: emptyList()
        check(disks.size == 1) { "Create game disk first" }
        val source = disks.single()
        check(source.canonicalFile == source.absoluteFile)
        val manifest = File(source, "manifest307.json")
        check(manifest.canonicalFile == manifest.absoluteFile && manifest.length() in 1L..65536L)
        val m = JSONObject(manifest.readText())
        check(m.getInt("schema") == 1 && !m.getBoolean("executed") && !m.getBoolean("executionAuthorized"))
        check(m.getString("sessionStatus") == "config_ready_not_executed") { "Recreate a compatible game disk" }
        val cpu = row.optInt("cpu", 8)
        val ram = row.optInt("ram", 3072)
        val resolution = row.optString("resolution", "1280x720")
        check(m.getString("entry") == row.getString("path") && m.getInt("cpu") == cpu &&
            m.getInt("ramMiB") == ram && m.getString("resolution") == resolution) { "Game profile changed; recreate disk" }
        val meta = PreparedSession316.Meta(m.getString("entry"), m.getLong("diskBytes"), m.getString("diskSha256"),
            m.getString("checksumsSha256"), m.getString("sessionConfigSha256"), cpu, ram, resolution)
        check(meta.diskBytes <= snapshot.usableSpace - 1073741824L) { "Insufficient free space for verified launch copy" }
        return source to meta
    }

    private fun validatePreparedSession(row: JSONObject): Map<String, Any> {
        val (source, meta) = preparedSelection317(row)
        val snapshot = checkNotNull(source.parentFile)
        val dest = File(snapshot, "verify316-${UUID.randomUUID()}")
        try {
            val staged = PreparedSession316.stage(source, dest, meta) {
                check(snapshot.usableSpace >= 1073741824L) { "Insufficient free space" }
            }
            return mapOf("status" to "prepared_session_verified_not_executed", "bytes" to staged.bytes,
                "sha256" to staged.sha256, "userGameExecuted" to false)
        } finally {
            check(!dest.exists() || dest.deleteRecursively()) { "Cannot clear validation copy" }
        }
    }

    private fun stageCandidates(tree: Uri,signal:android.os.CancellationSignal?=null,privateUser438:Boolean=false,checkStop:()->Unit={}): List<Candidate> {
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
            checkStop()
            val (id, prefix, depth) = queue.removeFirst()
            val children = DocumentsContract.buildChildDocumentsUriUsingTree(tree, id)
            val cursor = (if(signal==null)resolver.query(children, columns, null, null, null) else resolver.query(children, columns, null, null, null,signal)) ?: error("Cannot read game folder")
            cursor.use {
                while (it.moveToNext()) {
                    checkStop()
                    check(++count <= MAX_FILES) { "Game folder exceeds staging file limit" }
                    val child = it.getString(0)
                    val name = it.getString(1)
                    val path = prefix + GameStage306.component(name)
                    require(visited.add(child) && paths.add(path.lowercase(Locale.ROOT))) { "Duplicate or cyclic game folder" }
                    val isDir=it.getString(2)==DocumentsContract.Document.MIME_TYPE_DIR
                    if(privateUser438)PrivateUser438.requireScannedPath(path,isDir)
                    if (isDir) {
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

/** Deterministic data-only USTAR writer compatible with the PF307A/B guest reader. */
internal object GameDisk307 {
    data class Entry(val path: String, val bytes: Long, val sha256: String)
    data class Proof(val bytes: Long, val sha256: String, val checksumsSha256: String)
    private const val BLOCK = 512
    private const val MAX_ENTRY_BYTES = 8589934591L
    private fun digest() = MessageDigest.getInstance("SHA-256")
    private fun hex(bytes: ByteArray) = bytes.joinToString("") { "%02x".format(it.toInt() and 255) }

    private fun nameFields(path: String): Pair<ByteArray, ByteArray> {
        val name = path.toByteArray(Charsets.UTF_8)
        if (name.size <= 100) return name to ByteArray(0)
        for (index in path.indices.reversed()) {
            if (path[index] != '/') continue
            val prefix = path.substring(0, index).toByteArray(Charsets.UTF_8)
            val leaf = path.substring(index + 1).toByteArray(Charsets.UTF_8)
            if (prefix.size <= 155 && leaf.size <= 100) return leaf to prefix
        }
        error("Game path exceeds USTAR limits")
    }
    fun diskBytes(entries: List<Entry>): Long {
        require(entries.size in 1..10000)
        val paths = mutableSetOf<String>()
        var total = 0L
        var disk = 1024L
        for (entry in entries) {
            require(GameStage306.relative(entry.path) == entry.path && entry.path.split('/').size <= 17)
            nameFields(entry.path)
            require(entry.bytes in 0L..MAX_ENTRY_BYTES && entry.sha256.matches(Regex("[0-9a-f]{64}")))
            require(paths.add(entry.path.lowercase(Locale.ROOT))) { "Conflicting game paths" }
            total += entry.bytes
            require(total <= GameStage306.MAX_BYTES)
            disk += BLOCK + ((entry.bytes + BLOCK - 1) / BLOCK) * BLOCK
        }
        for (path in paths) {
            val pieces = path.split('/')
            for (i in 1 until pieces.size) require(pieces.take(i).joinToString("/") !in paths)
        }
        return ((disk + 10239) / 10240) * 10240
    }
    private fun header(entry: Entry): ByteArray {
        val h = ByteArray(BLOCK)
        fun put(offset: Int, bytes: ByteArray) { bytes.copyInto(h, offset) }
        fun ascii(offset: Int, value: String) = put(offset, value.toByteArray(Charsets.US_ASCII))
        fun octal(offset: Int, width: Int, value: Long) {
            val digits = value.toString(8)
            require(digits.length < width)
            ascii(offset, digits.padStart(width - 1, '0'))
        }
        val (name, prefix) = nameFields(entry.path)
        put(0, name); put(345, prefix)
        octal(100, 8, 384); octal(108, 8, 0); octal(116, 8, 0)
        octal(124, 12, entry.bytes); octal(136, 12, 0)
        for (i in 148..155) h[i] = 32
        h[156] = '0'.code.toByte()
        ascii(257, "ustar"); ascii(263, "00")
        val sum = h.sumOf { it.toInt() and 255 }
        ascii(148, sum.toString(8).padStart(6, '0'))
        h[154] = 0; h[155] = 32
        return h
    }
    fun write(root: File, entries: List<Entry>, disk: File, checksums: File, space: () -> Unit): Proof {
        val expectedSize = diskBytes(entries)
        check(root.isDirectory && root.canonicalFile == root.absoluteFile)
        check(disk.canonicalFile != checksums.canonicalFile)
        check(!disk.canonicalPath.startsWith(root.canonicalPath + File.separator) &&
            !checksums.canonicalPath.startsWith(root.canonicalPath + File.separator))
        val hash = digest()
        val checksumBytes = entries.sortedBy { it.path }.joinToString("") { "${it.sha256}  ${it.path}\n" }.toByteArray(Charsets.UTF_8)
        var madeDisk = false
        var madeChecksums = false
        try {
            check(disk.createNewFile()) { "Guest disk already exists" }
            madeDisk = true
            disk.outputStream().use { raw ->
                val out = java.security.DigestOutputStream(raw, hash)
                var written = 0L
                for (entry in entries.sortedBy { it.path }) {
                    val source = File(root, entry.path)
                    check(source.isFile && source.canonicalFile == source.absoluteFile && source.length() == entry.bytes) { "Staged file changed" }
                    space()
                    out.write(header(entry))
                    val copied = source.inputStream().use { GameStage306.copy(it, out, entry.bytes, space) }
                    check(copied.first == entry.bytes && copied.second == entry.sha256) { "Staged file digest changed" }
                    val pad = ((BLOCK - entry.bytes % BLOCK) % BLOCK).toInt()
                    out.write(ByteArray(pad))
                    written += BLOCK + entry.bytes + pad
                }
                check(expectedSize - written in 1024L..11263L)
                out.write(ByteArray((expectedSize - written).toInt()))
                out.flush()
                raw.fd.sync()
            }
            check(disk.length() == expectedSize)
            check(checksums.createNewFile()) { "Guest checksums already exist" }
            madeChecksums = true
            checksums.outputStream().use { it.write(checksumBytes); it.fd.sync() }
            return Proof(expectedSize, hex(hash.digest()), hex(digest().digest(checksumBytes)))
        } catch (e: Exception) {
            if (madeDisk) disk.delete()
            if (madeChecksums) checksums.delete()
            throw e
        }
    }
}
