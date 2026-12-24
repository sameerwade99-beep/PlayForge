"""Add PF355 direct mode only to the exact reviewed PF353 session sources.
This patch is not enabled by an APK build until its guest and app integration gates pass.
"""
import pathlib,sys

def once(s,a,b):
    if s.count(a)!=1: raise ValueError("ambiguous or missing reviewed anchor: "+a[:180])
    return s.replace(a,b)

def fixed(s):
    s=once(s,"    private val fixture353: Boolean = false\n","    private val fixture353: Boolean = false,\n    private val direct355: AndroidDirectBridge355? = null\n")
    s=once(s,"    private val ram = 3072","    private val ram = if (direct355 != null) DirectConfig355.RAM else 3072")
    s=once(s,"    private val trustedPin = if (accelerated353)","    private val trustedPin = if (direct355 != null) FixedProfile309.Pin(36994324L, \"d7ee2d6d4b60407c6e1b81d52ade6c4070ba4946941ccd024e0456c18509f586\") else if (accelerated353)")
    s=once(s,'        check(!info.lowMemory && info.availMem >= min) { "Insufficient host memory: ${info.availMem / 1048576L} MiB" }',
        '        if (direct355 != null && min >= DirectConfig355.HOST_AVAILABLE) DirectConfig355.requireMemory(info.availMem,info.totalMem,info.lowMemory,foreground())\n        check(!info.lowMemory && info.availMem >= min) { "Insufficient host memory: ${info.availMem / 1048576L} MiB" }')
    s=once(s,"        var reader: Thread? = null","        var reader: Thread? = null\n        var directReader355: Thread? = null\n        val directError355 = AtomicBoolean(false)\n        val directDone355 = AtomicBoolean(false)")
    s=once(s,'            LibraryVirgl353.requireProfile(imported != null, worker4, accelerated353, fixture353)',
        '''            LibraryVirgl353.requireProfile(imported != null, worker4, accelerated353, fixture353)
            if (direct355 != null) {
                check(imported != null && worker4 && useNewRoot338 && accelerated353 && !fixture353)
                check(imported.second.entry == DirectControl355.CONTROL_ENTRY)
                check(dataPin.bytes > DirectControl355.PADDING && dataPin.bytes <= 84L*1024*1024)
            }''')
    s=once(s,'                (cpu == 8 && ram == 3072 && scratchPin.bytes == 3221225472L)) { "Unreviewed profile" }\n            resources(5368709120L)',
        '''                (cpu == 8 && ram == 3072 && scratchPin.bytes == 3221225472L) ||
                (direct355 != null && cpu == DirectConfig355.CPU && ram == DirectConfig355.RAM && scratchPin.bytes == DirectConfig355.SCRATCH)) { "Unreviewed profile" }
            val bootMemory355 = if (direct355 != null) DirectConfig355.HOST_AVAILABLE else 5368709120L
            resources(bootMemory355)''')
    s=once(s,'stageAsset(if (accelerated353) "library353/trusted.bin"','stageAsset(if (direct355 != null) "library355/trusted-direct.bin" else if (accelerated353) "library353/trusted.bin"')
    s=once(s,'            val actual = staged.config.readBytes()',
        '''            val actual = if (direct355 == null) staged.config.readBytes() else {
                val sums = File(preparedDir,"expected.sha256")
                check(sums.isFile && sums.canonicalFile == sums.absoluteFile && sums.length() in 1L..(17L*1024*1024))
                verifyFile(sums,FixedProfile309.Pin(sums.length(),checkNotNull(imported).second.checksumsSha256),deadline)
                DirectConfig355.write(dataPin.bytes,dataPin.sha256,sums.readText(Charsets.UTF_8))
            }''')
    s=once(s,'            checkDeadline(deadline, 5368709120L)','            checkDeadline(deadline, bootMemory355)')
    s=once(s,'            val process = start(builder)\n            child = process',
        '''            if (direct355 != null) {
                builder.command(builder.command().toList()+direct355.qemuArgs())
                DirectChild355.wrap(builder)
            }
            val process = start(builder)
            child = process
            if (direct355 != null) {
                val directDeadline355 = SystemClock.elapsedRealtime() + 3600000L
                val pid = DirectChild355.readPid(process) { checkDeadline(directDeadline355) }
                directReader355 = Thread {
                    try {
                        direct355.serve(pid,8_000_000) { checkDeadline(directDeadline355) }
                        directDone355.set(true)
                    } catch (_: Exception) {
                        directError355.set(true)
                        process.destroyForcibly()
                    }
                }.apply { isDaemon = true; start() }
                phases.add("PF355_ANDROID_PRIVATE_DIRECT_TRANSPORT_STARTED")
            }''')
    s=once(s,'                check(!failedRead.get())','                check(!failedRead.get() && !directError355.get())')
    s=once(s,'            reader.join(5000)\n            check(!reader.isAlive && !failedRead.get()) { "Guest output incomplete" }',
        '''            reader.join(5000)
            check(!reader.isAlive && !failedRead.get()) { "Guest output incomplete" }
            if (direct355 != null) {
                directReader355?.join(5000)
                check(directReader355?.isAlive == false && directDone355.get() && !directError355.get()) { "Direct source transport incomplete" }
            }''')
    s=once(s,'            guestExit = FixedSessionEvidence315.requireSuccess(serial, if (imported == null) session.expectedExit else null, dataPin.bytes)',
        '''            guestExit = FixedSessionEvidence315.requireSuccess(serial, if (imported == null) session.expectedExit else null, dataPin.bytes)
            if (direct355 != null) {
                DirectSessionEvidence355.requireSuccess(serial)
                phases.add("PF355_ANDROID_METADATA_CONTROL_AND_DIRECT_SOURCE_OK")
            }''')
    s=once(s,'            reader?.join(1000)\n            LibraryLive328.detach(live)',
        '''            if (direct355 != null) {
                runCatching { direct355.close() }
                directReader355?.join(1000)
            }
            reader?.join(1000)
            LibraryLive328.detach(live)''')
    return s

def activity(s):
    s=once(s,"::runPreparedGame317, ::testAccelerated353)","::runPreparedGame317, ::testAccelerated353, ::runDirectGame355)")
    anchor="    private fun testAccelerated353(): Map<String, Any> {"
    new='''    private fun runDirectGame355(grant: android.net.Uri, documents: List<AndroidDirectBridge355.Document>, entry: String): Map<String, Any> {
        check(wineCandidateBusy.compareAndSet(false,true)) { "Engine operation already running" }
        var dir: File? = null
        var direct: AndroidDirectBridge355? = null
        try {
            val source=raw338Source()
            check(source.exists()) { "Import the reviewed reconstructed Wine root first" }
            val root=File(filesDir.canonicalFile,"linux-guest-review/verified-inert-linux-v1")
            val foreground: () -> Boolean = { synchronized(linuxBootLock) { linuxBootForeground && linuxBootProcess == null } }
            val scanDeadline=android.os.SystemClock.elapsedRealtime()+3600000L
            val guard:()->Unit={
                check(android.os.SystemClock.elapsedRealtime()<scanDeadline) { "Direct source verification timeout" }
                val info=android.app.ActivityManager.MemoryInfo()
                checkNotNull(getSystemService(android.app.ActivityManager::class.java)).getMemoryInfo(info)
                DirectConfig355.requireMemory(info.availMem,info.totalMem,info.lowMemory,foreground())
                val power=checkNotNull(getSystemService(android.os.PowerManager::class.java))
                check(android.os.Build.VERSION.SDK_INT<29||power.currentThermalStatus<android.os.PowerManager.THERMAL_STATUS_SEVERE) {"Thermal limit"}
            }
            guard()
            verifyRaw338Source(source)
            check(verifyLinuxGuestStage(root)==15731354L) {"Linux guest verification failed"}
            val cache=cacheDir.canonicalFile
            check(cache.usableSpace>= 2L*1024*1024*1024) {"Insufficient temporary control storage"}
            val parent=java.nio.file.Files.createTempDirectory(cache.toPath(),"pf355-control-").toFile()
            dir=parent
            check(parent.parentFile==cache&&parent.canonicalFile==parent.absoluteFile)
            val bridge=AndroidDirectBridge355.prepare(contentResolver,cache,grant,documents,guard)
            direct=bridge
            bridge.requireWin64Entry(entry)
            val proof=DirectControl355.pack(parent,bridge.manifestFile,entry,{assets.open("library353/fixture.exe")}) {
                guard()
                check(parent.usableSpace>=1073741824L)
            }
            val oldProof=GameDisk307.Proof(proof.bytes,proof.sha256,proof.sumsSha256)
            val configSha=SessionPreparation314.write(parent,DirectControl355.CONTROL_ENTRY,oldProof,8,3072,"1280x720")
            val meta=PreparedSession316.Meta(DirectControl355.CONTROL_ENTRY,proof.bytes,proof.sha256,proof.sumsSha256,configSha,8,3072,"1280x720")
            val verify:()->Unit={
                verifyRaw338Source(source)
                check(verifyLinuxGuestStage(root)==15731354L) {"Linux guest verification failed"}
            }
            val start:(ProcessBuilder)->Process={builder->synchronized(linuxBootLock){
                check(linuxBootForeground&&linuxBootProcess==null) {"Engine not available"}
                builder.start().also{linuxBootProcess=it}
            }}
            val release:(Process)->Unit={process->synchronized(linuxBootLock){
                if(linuxBootProcess===process)linuxBootProcess=null
                Unit
            }}
            val liveForeground:()->Boolean={synchronized(linuxBootLock){linuxBootForeground}}
            return FixedSession315(this,source,root,FixedProfile309.Pin(3221225472L,"305b66a59d15b252092fbda9d09711230c429f351897cbd430e7b55a35fd3b97"),SessionPins315.root,
                verify,liveForeground,start,release,parent to meta,true,true,true,false,bridge).run()
        } finally {
            try {
                direct?.close()
                dir?.let { d ->
                    check(d.canonicalFile==d.absoluteFile&&d.parentFile==cacheDir.canonicalFile)
                    check(!d.exists()||d.deleteRecursively()) {"Cannot clear private direct control metadata"}
                }
            } finally {
                wineCandidateBusy.set(false)
            }
        }
    }

'''
    return once(s,anchor,new+anchor)

def library(s):
    s=once(s,"private val testAccelerated353: () -> Map<String, Any>) {","private val testAccelerated353: () -> Map<String, Any>, private val runDirectGame355: (Uri, List<AndroidDirectBridge355.Document>, String) -> Map<String, Any>) {")
    anchor='                "launchAcceleratedGame353", "testAccelerated353" -> {'
    route='''                "launchDirectGame355" -> {
                    val row=find(rows(),checkNotNull(call.argument<String>("id")))
                    check(row.getBoolean("folder")) {"Choose the full game folder for direct launch"}
                    var accepted=false
                    busy=true
                    try {
                        android.app.AlertDialog.Builder(activity)
                            .setTitle("Experimental read-only direct game")
                            .setMessage("Read the selected game folder in place, from USB or internal storage. This verifies the original files and creates only separate temporary control/runtime storage. Offline disposable Wine session, 4 GiB guest RAM. No source writes, validated game compatibility, network or FPS proof. Leaving the app or disconnecting storage stops the session. Only run trusted software.")
                            .setNegativeButton("Cancel",null)
                            .setPositiveButton("Run direct") { _,_ ->
                                accepted=true
                                work(result) {
                                    val grant=Uri.parse(row.getString("grant"))
                                    check(checkGrant(grant)) {"Folder permission expired; add it again"}
                                    val entry=row.getString("path")
                                    val selected=Uri.parse(row.getString("uri"))
                                    val candidates=stageCandidates(grant)
                                    check(candidates.count{it.uri==selected&&it.path==entry}==1) {"Game entry changed; add it again"}
                                    val docs=candidates.map{c->
                                        val path=GameStage306.relative(c.path)
                                        check(path==c.path)
                                        val bytes=resolver.query(c.uri,arrayOf(android.provider.OpenableColumns.SIZE),null,null,null)?.use { cursor ->
                                            check(cursor.moveToFirst()&&!cursor.isNull(0)) {"Game document size unavailable"}
                                            cursor.getLong(0)
                                        } ?: error("Game document size unavailable")
                                        check(bytes>=0) {"Invalid game document size"}
                                        AndroidDirectBridge355.Document(path,bytes,c.uri)
                                    }
                                    runDirectGame355(grant,docs,entry)
                                }
                            }
                            .setOnDismissListener {
                                if(!accepted){busy=false;result.success(mapOf("status" to "cancelled"))}
                            }.show()
                    } catch(e:Exception) {
                        busy=false
                        throw e
                    }
                }
'''
    return once(s,anchor,route+anchor)

def flutter(s):
    anchor="""                      TextButton.icon(
                        onPressed:
                            _busy ? null : () => _run(() => _discard(game)),"""
    return once(s,anchor,"""                      if (game['folder'] == true) OutlinedButton.icon(
                        key: ValueKey('pf355-direct-' + game['id'].toString()),
                        onPressed: _busy ? null : () => _run(() => _launchPreparedGame317(game, method: 'launchDirectGame355')),
                        icon: const Icon(Icons.folder_open),
                        label: Text(t('تشغيل مباشر من مجلد اللعبة (تجريبي)', 'Direct folder launch (experimental)')),
                      ),
"""+anchor)

def main():
    root=pathlib.Path(sys.argv[1])
    for name,transform in (("FixedSession315.kt",fixed),("MainActivity.kt",activity),("GameLibrary301.kt",library),("game_library_screen.dart",flutter)):
        p=root/name;s=p.read_text();new=transform(s);assert s!=new;p.write_text(new)
    print("PF355_EXACT_SESSION_ADDITIVE_PATCH_OK")

if __name__=="__main__":main()
