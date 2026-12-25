"""PF390 synthetic-only app-owned fixture, bounded lifecycle and zero selected-game reads.
Exact PF389 source hashes and exact unchanged PF356 transport source required."""
import hashlib,pathlib,sys
root=pathlib.Path(sys.argv[1]);prior=pathlib.Path(sys.argv[2])
pins={
"MainActivity.kt":"57b05b659b1c2e64aa622b3318cbab0ac04bde7d9f02f2960714c1a7c3d61cf2",
"FixedSession315.kt":"8e9f660ed3f67adc1199164a39a421c7aca199fb385b65325bc24856cad54cfc",
"GameLibrary301.kt":"56c7be524636d646f2eb17e35a2b0d977b03fa4d6f63e62066d07ddff43b0704"}
for line in prior.read_text().splitlines():
    h,path=line.split(maxsplit=1)
    if pathlib.Path(path).name=="AndroidDirectBridge355.kt":pins["AndroidDirectBridge355.kt"]=h
assert len(pins)==4
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def edit(n,f):
    p=root/n;raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==pins[n],n
    s=raw.decode();new=f(s);assert new!=s;p.write_text(new)
def bridge(s):
    s=once(s,"    private val server:LocalServerSocket\n","    private val server:LocalServerSocket,\n    private val syntheticNoReads390:Boolean=false\n")
    s=once(s,'                    onHeader={directHeaders356.incrementAndGet();directStage356.set("HEADER_STARTED")},','                    onHeader={directHeaders356.incrementAndGet();directStage356.set("HEADER_STARTED");if(syntheticNoReads390)throw IOException("Synthetic inventory forbids source read requests")},')
    s=once(s,"    private fun awaitReadable356(peer:LocalSocket,guard:()->Unit){",'''    fun requireSyntheticNoReads390() {
        check(syntheticNoReads390 && directPeer356.get() && directHeaders356.get()==0 && directStage356.get()=="CLEAN_EOF") {"Synthetic source read/peer/close proof failed"}
    }
    private fun awaitReadable356(peer:LocalSocket,guard:()->Unit){''')
    s=once(s,'''            },cancel)
            var dir:File?=null''','''            },cancel)
            return openManifest(cacheDir,manifest,cancel,false)
        }
        fun prepareSynthetic390(cacheDir:File,fixture:()->java.io.InputStream,cancel:()->Unit={}):AndroidDirectBridge355 {
            return openManifest(cacheDir,SyntheticFixture390.manifest(fixture,cancel),cancel,true)
        }
        private fun openManifest(cacheDir:File,manifest:DirectGameManifest355,cancel:()->Unit,synthetic:Boolean):AndroidDirectBridge355 {
            var dir:File?=null''')
    s=once(s,'return AndroidDirectBridge355(table,work,socket,manifest,b,s)','return AndroidDirectBridge355(table,work,socket,manifest,b,s,synthetic)')
    return s
def library(s):
    s=once(s,'                        val frame = map?.remove("frame") as? LibraryLive328.Frame','''                        if(map!=null)SyntheticSession390.active()?.let { if(session===it.live)map["notice"]=it.notice() }
                        val frame = map?.remove("frame") as? LibraryLive328.Frame''')
    s=once(s,'                    "libraryLive328Stop" -> result.success(session?.stop(call.argument<Number>("token")?.toLong() ?: -1L) == true)','''                    "libraryLive328Stop" -> {
                        val token=call.argument<Number>("token")?.toLong() ?: -1L
                        val synthetic=SyntheticSession390.active()
                        result.success(if(synthetic!=null && session===synthetic.live && token==-1L)synthetic.live.stop(synthetic.live.token) else session?.stop(token)==true)
                    }''')
    a='                "launchDirectGame355" -> {';b='                "launchAcceleratedGame353", "testAccelerated353" -> {'
    i=s.index(a);j=s.index(b);block=s[i:j]
    block=once(block,'text="Graphics inventory only (original backend, synthetic)"','text="Graphics inventory only (original backend, synthetic, no game scan)"')
    block=once(block,'text="Graphics inventory + Zink Adreno (PF388 module required, synthetic Wine/Direct3D)"','text="Graphics inventory + Zink Adreno (PF388 required, no game scan)"')
    block=once(block,'Read the selected game folder in place, from USB or internal storage. This verifies the original files and creates only separate temporary control/runtime storage.','Original game launch verifies the selected folder in place. Both graphics inventory options use a reviewed app-owned fixture only, without reading the selected folder or HDD.')
    block=once(block,'''                                accepted=true
                                work(result) {
                                    val grant=Uri.parse(row.getString("grant"))''','''                                accepted=true
                                val synthetic=if(graphicsOnly)try{SyntheticSession390.begin(activity)}catch(e:Exception){busy=false;result.error("LIBRARY_ERROR",e.message?:"Synthetic session unavailable",null);return@setPositiveButton} else null
                                work(result) {
                                    if(synthetic!=null) {
                                        try {
                                            synthetic.check()
                                            val outcome=runDirectGame355(Uri.EMPTY,emptyList(),SyntheticFixture390.ENTRY,true,zinkOnly)
                                            synthetic.phase(if(outcome["status"]=="library_session_complete")SyntheticSession390.Phase.COMPLETE else SyntheticSession390.Phase.FAILED)
                                            synthetic.report(outcome)
                                        }catch(e:Exception){
                                            synthetic.phase(SyntheticSession390.Phase.FAILED)
                                            synthetic.failure(e)
                                        }finally{SyntheticSession390.end(synthetic)}
                                    }else{
                                    val grant=Uri.parse(row.getString("grant"))''')
    block=once(block,'                                    runDirectGame355(grant,docs,entry,graphicsOnly,zinkOnly)\n                                }','                                    runDirectGame355(grant,docs,entry,false,false)\n                                    }\n                                }')
    return s[:i]+block+s[j:]
def activity(s):
    a='    private fun runDirectGame355(';b='    private fun testAccelerated353()'
    i=s.index(a);j=s.index(b);block=s[i:j]
    block=once(block,'        var direct: AndroidDirectBridge355? = null\n        try {','''        var direct: AndroidDirectBridge355? = null
        val synthetic390=if(graphicsDiagnostic360)SyntheticSession390.active() else null
        try {
            check(!graphicsDiagnostic360||synthetic390!=null) {"Synthetic session state unavailable"}
            check(!zink389||synthetic390!=null) {"Unreviewed Zink profile"}
            if(synthetic390!=null)check(grant==android.net.Uri.EMPTY && documents.isEmpty() && entry==SyntheticFixture390.ENTRY) {"Synthetic input boundary"}''')
    block=once(block,'            val scanDeadline=android.os.SystemClock.elapsedRealtime()+3600000L','            val scanDeadline=synthetic390?.capDeadline(SyntheticSession390.PREP_MS) ?: (android.os.SystemClock.elapsedRealtime()+3600000L)')
    block=once(block,'            val guard:()->Unit={\n                check(android.os.SystemClock.elapsedRealtime()<scanDeadline)','            val guard:()->Unit={\n                synthetic390?.check()\n                check(android.os.SystemClock.elapsedRealtime()<scanDeadline)')
    block=once(block,'            verifyRaw338Source(source)\n            check(verifyLinuxGuestStage(root)==15731354L)','            if(synthetic390!=null)verifySyntheticRaw338Source390(source,guard) else verifyRaw338Source(source)\n            if(synthetic390!=null)guard()\n            check(verifyLinuxGuestStage(root)==15731354L)')
    block=once(block,'            val bridge=AndroidDirectBridge355.prepare(contentResolver,cache,grant,documents,guard)','''            synthetic390?.phase(SyntheticSession390.Phase.CONTROL)
            val bridge=if(synthetic390!=null)AndroidDirectBridge355.prepareSynthetic390(cache,{assets.open("library353/fixture.exe")},guard)
                else AndroidDirectBridge355.prepare(contentResolver,cache,grant,documents,guard)''')
    block=once(block,'                verifyRaw338Source(source)\n                check(verifyLinuxGuestStage(root)==15731354L)','                if(synthetic390!=null)verifySyntheticRaw338Source390(source){synthetic390.check()} else verifyRaw338Source(source)\n                synthetic390?.check()\n                check(verifyLinuxGuestStage(root)==15731354L)')
    block=once(block,'            val liveForeground:()->Boolean={synchronized(linuxBootLock){linuxBootForeground}}','            val liveForeground:()->Boolean={synchronized(linuxBootLock){linuxBootForeground} && synthetic390?.live?.stopRequested!=true}')
    block=once(block,'            try {\n                direct?.close()','            try {\n                synthetic390?.phase(SyntheticSession390.Phase.CLEANUP)\n                direct?.close()')
    s=s[:i]+block+s[j:]
    marker='    private fun verifyRaw338Source(source: File) {'
    new='''    private fun verifySyntheticRaw338Source390(source:File,guard:()->Unit) {
        check(source.isFile && source.canonicalPath==source.absolutePath && !source.canExecute() && source.length()==LibraryRoot338.compressedBytes) {"Import reviewed PF337A Wine root first"}
        val md=java.security.MessageDigest.getInstance("SHA-256")
        var total=0L
        source.inputStream().use { input ->
            val bytes=ByteArray(1048576)
            while(true) {
                guard()
                val n=input.read(bytes);if(n<0)break
                check(n>0);total+=n;check(total<=LibraryRoot338.compressedBytes)
                md.update(bytes,0,n)
            }
        }
        guard()
        check(total==LibraryRoot338.compressedBytes && md.digest().joinToString(""){"%02x".format(it.toInt() and 255)}==LibraryRoot338.compressedSha) {"PF338 compressed SHA256 mismatch"}
    }

'''
    return once(s,marker,new+marker)
def fixed(s):
    s=once(s,'            check(!zink389 || graphicsDiagnostic360) { "Zink backend is synthetic diagnostics only" }','            val synthetic390=if(graphicsDiagnostic360)SyntheticSession390.require() else null\n            synthetic390?.check()\n            check(!zink389 || graphicsDiagnostic360) { "Zink backend is synthetic diagnostics only" }')
    s=once(s,'            val zinkModule = if (zink389) ZinkModule389.verify(activity) { checkDeadline(deadline, bootMemory355) } else null','            if(zink389)synthetic390?.phase(SyntheticSession390.Phase.MODULE)\n            val zinkModule = if (zink389) ZinkModule389.verify(activity) { checkDeadline(deadline, bootMemory355) } else null')
    s=once(s,'            verifyFile(source, activeSourcePin, deadline)','            synthetic390?.phase(SyntheticSession390.Phase.STAGE)\n            verifyFile(source, activeSourcePin, deadline)')
    s=once(s,'            val process = start(builder)','            synthetic390?.check()\n            synthetic390?.phase(SyntheticSession390.Phase.BOOT)\n            val process = start(builder)')
    s=once(s,'                val directDeadline355 = SystemClock.elapsedRealtime() + 3600000L','                val directDeadline355 = synthetic390?.capDeadline(SyntheticSession390.BOOT_MS) ?: (SystemClock.elapsedRealtime() + 3600000L)')
    s=once(s,'            val bridge = if (imported == null) null else LibraryLive328.attach()','            val bridge = if (imported == null) null else if(synthetic390!=null)synthetic390.live else LibraryLive328.attach()')
    s=once(s,'            val bootDeadline = SystemClock.elapsedRealtime() + (if (imported == null) 1800000L else 3600000L)','            val bootDeadline = synthetic390?.capDeadline(SyntheticSession390.BOOT_MS) ?: (SystemClock.elapsedRealtime() + (if (imported == null) 1800000L else 3600000L))')
    s=once(s,'            reader.join(5000)','            synthetic390?.phase(SyntheticSession390.Phase.VERIFY)\n            reader.join(5000)')
    s=once(s,'                if (graphicsDiagnostic360) {\n                    check(GraphicsInventory360.report(serial)','                if (graphicsDiagnostic360) {\n                    direct355.requireSyntheticNoReads390()\n                    phases.add("PF390_ANDROID_SYNTHETIC_ZERO_SELECTED_SOURCE_REQUESTS")\n                    check(GraphicsInventory360.report(serial)')
    # Bounded guard in all existing staging/hash/boot loops, only for synthetic.
    marker='    private fun checkDeadline('
    pos=s.index(marker);brace=s.index('{',pos)
    s=s[:brace+1]+'\n        if(graphicsDiagnostic360)SyntheticSession390.require().check()'+s[brace+1:]
    return s
for n,f in (("AndroidDirectBridge355.kt",bridge),("GameLibrary301.kt",library),("MainActivity.kt",activity),("FixedSession315.kt",fixed)):edit(n,f)
print("PF390_EXACT_SYNTHETIC_ONLY_NO_EXTERNAL_SCAN_SOURCE_PATCH_OK")
