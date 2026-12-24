"""Exact signed PF352 source replay; additive PF353 opt-in only."""
import sys,pathlib,hashlib,json
P=pathlib.Path
src,output,native,guest=map(P,sys.argv[1:])
n=json.loads(native.read_text());g=json.loads(guest.read_text())
assert n["bytes"]==68308488 and n["sha256"]=="812dfb56efbd876f5ca95b971557013a7bc0209c60805369ec7a57b7d737520f"
assert g["fixture_sha256"]=="a403a98dd6d9f228f515af072b4984c5c937ed3fdedcd15ae37c418e4419e915" and g["fixture_disk_sha256"]=="a1bd2d7a0351eae295b6cbc246f1514cf92c3badb110cf181ba079817bdbd975"
pins={"FixedSession315.kt":"8496e20dcc5473317f1a6ae885bf028563bff3c01c81888941adc2e971d3b26b","MainActivity.kt":"5ba92804de1130849965c3ed65b734c428bb6a1bcda8aea036baeba9df4e8b79","GameLibrary301.kt":"189d4851b68fc7d0ae2fca89134853d0aeac240fafab7d166a3ba1bf33ebf06e","game_library_screen.dart":"d8a464e48b46534d991a90e2b8103a5a1a516eadcfecf2ac0940758990e00b66","LibraryLive328.kt":"24cfc1e3f2a99244984e2296d3982145e554cff5e4dcbb8233beab14c614b34a"}
def read(name):
    b=(src/("pf352-"+name)).read_bytes()
    assert hashlib.sha256(b).hexdigest()==pins[name],name
    return b.decode()
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def write(name,s):
    output.mkdir(parents=True,exist_ok=True)
    (output/name).write_text(s)
read("LibraryLive328.kt")
s=read("FixedSession315.kt")
s=once(s,"private val newRoot338: Boolean = false","private val newRoot338: Boolean = false,\n    private val accelerated353: Boolean = false,\n    private val fixture353: Boolean = false")
s=once(s,"    private val trustedPin = if (imported == null)","    private val trustedPin = if (accelerated353) LibraryVirgl353.trustedPin else if (imported == null)")
s=once(s,"        var guestExit: Int? = null","        var guestExit: Int? = null\n        var routeVerified353 = false\n        var fixtureVerified353 = false")
s=once(s,'            check(Build.VERSION.SDK_INT >= 34', '''            LibraryVirgl353.requireProfile(imported != null, worker4, accelerated353, fixture353)
            check(!accelerated353 || useNewRoot338) { "PF353 requires the reviewed reconstructed Wine root" }
            check(!fixture353 || (dataPin.bytes == LibraryVirgl353.fixtureDiskBytes && dataPin.sha256 == LibraryVirgl353.fixtureDiskSha))
            check(Build.VERSION.SDK_INT >= 34''')
s=once(s,'''            val engine = File(activity.applicationInfo.nativeLibraryDir, "libplayforge_qemu_data312.so")
            verifyFile(engine, enginePin, deadline)''','''            val nativeDirectory = File(activity.applicationInfo.nativeLibraryDir)
            val engine = File(nativeDirectory, if (accelerated353) LibraryVirgl353.engineName else "libplayforge_qemu_data312.so")
            verifyFile(engine, if (accelerated353) LibraryVirgl353.enginePin else enginePin, deadline)
            if (accelerated353) {
                verifyFile(File(nativeDirectory,"libvirglrende256.so"),LibraryVirgl353.rendererPin,deadline)
                verifyFile(File(nativeDirectory,"libepoxy.so"),LibraryVirgl353.epoxyPin,deadline)
            }''')
s=once(s,'stageAsset(if (imported == null) prefix + "trusted.bin"','stageAsset(if (accelerated353) "library353/trusted.bin" else if (imported == null) prefix + "trusted.bin"')
s=once(s,'''            val builder = ProcessBuilder(engine.absolutePath,
                "-no-user-config", "-L", File(guestRoot, "firmware").absolutePath,
                "-bios", File(guestRoot, "firmware/bios-256k.bin").absolutePath,''','''            val firmware353 = if (!accelerated353) File(guestRoot,"firmware") else File(dir,"firmware353").also { firmware ->
                check(firmware.mkdir())
                for ((name,sha) in LibraryVirgl353.originalFirmware) {
                    val original = File(guestRoot,"firmware/$name")
                    val pin = FixedProfile309.Pin(original.length(),sha)
                    verifyFile(original,pin,deadline)
                    val target = File(firmware,name)
                    check(target.createNewFile())
                    target.outputStream().use { out ->
                        original.inputStream().use { verify(it,pin,deadline,out) }
                        out.fd.sync()
                    }
                    verifyFile(target,pin,deadline)
                }
                for ((name,pin) in LibraryVirgl353.extraFirmware)
                    stageAsset("diagnostic/virgl251/firmware/$name",File(firmware,name),pin,deadline)
            }
            val builder = ProcessBuilder(engine.absolutePath,
                "-no-user-config", "-L", firmware353.absolutePath,
                "-bios", File(firmware353, "bios-256k.bin").absolutePath,''')
s=once(s,'"-nodefaults", "-display", "none", "-monitor"','"-nodefaults", *LibraryVirgl353.displayArgs(accelerated353).toTypedArray(), "-monitor"')
s=once(s,'            env["TMPDIR"] = dir.absolutePath','''            env["TMPDIR"] = dir.absolutePath
            if (accelerated353) env["LD_LIBRARY_PATH"] = nativeDirectory.absolutePath''')
s=once(s,'            verifyReviewedInputs()\n            phases.add("PF315_ANDROID_GENERIC_PROCESS_OK', '''            verifyReviewedInputs()
            if (accelerated353) {
                LibraryVirgl353.requireRoute(serial)
                routeVerified353 = true
                phases.add("PF353_ANDROID_NATIVE_AND_GUEST_ROUTE_READY")
                if (fixture353) {
                    LibraryVirgl353.requireFixture(serial,checkNotNull(guestExit))
                    fixtureVerified353 = true
                    phases.add("PF353_ANDROID_FIXED_WINDOWS_D3D11_PRESENT_CLICK_OK")
                }
            }
            phases.add("PF315_ANDROID_GENERIC_PROCESS_OK''')
s=once(s,'        val log = if (imported == null)','        val ordinaryLog = if (imported == null)')
s=once(s,'        if (imported != null) return mapOf(','''        val log = if (accelerated353) LibraryVirgl353.report(rawLog,fixture353) + "\\n\\n" + ordinaryLog else ordinaryLog
        if (imported != null) return mapOf(''')
s=once(s,'"graphicsVerified" to false, "rootSnapshots" to snapshots)','''"graphicsVerified" to false, "rootSnapshots" to snapshots) + (if (accelerated353)
                mapOf("acceleratedRouteReady" to routeVerified353,"fixedFixtureVerified" to fixtureVerified353)
                else emptyMap<String,Any>())''')
write("FixedSession315.kt",s)
s=read("MainActivity.kt")
s=once(s,"::testFixedProfile309, ::runPreparedGame317)","::testFixedProfile309, ::runPreparedGame317, ::testAccelerated353)")
s=once(s,"worker4: Boolean): Map<String, Any> {\n        check(wineCandidateBusy.compareAndSet", "worker4: Boolean, accelerated353: Boolean, fixture353: Boolean): Map<String, Any> {\n        check(wineCandidateBusy.compareAndSet")
s=once(s,"prepared, worker4, useNewRoot338).run()","prepared, worker4, useNewRoot338, accelerated353, fixture353).run()")
s=once(s,"    private fun raw170Source(): File {",'''    private fun testAccelerated353(): Map<String, Any> {
        check(raw338Source().exists()) { "Import the reviewed reconstructed Wine root first" }
        check(!wineCandidateBusy.get()) { "Engine operation already running" }
        val cache = cacheDir.canonicalFile
        val dir = java.nio.file.Files.createTempDirectory(cache.toPath(),"pf353-fixture-").toFile()
        check(dir.parentFile == cache && dir.canonicalFile == dir.absoluteFile)
        try {
            val root = File(dir,"files")
            val prepared = File(dir,"prepared")
            check(root.mkdir() && prepared.mkdir())
            check(dir.usableSpace >= 1073741824L + LibraryVirgl353.fixtureDiskBytes + LibraryVirgl353.zeroBytes)
            val exe = File(root,"Direct3D.exe")
            check(exe.createNewFile())
            exe.outputStream().use { out ->
                assets.open("library353/fixture.exe").use { input ->
                    check(input.copyTo(out) == LibraryVirgl353.fixturePin.bytes)
                }
                out.fd.sync()
            }
            check(exe.length() == LibraryVirgl353.fixturePin.bytes && exe.inputStream().use {
                candidateComponentHash(it,LibraryVirgl353.fixturePin.bytes)
            } == LibraryVirgl353.fixturePin.sha256)
            val zero = File(root,"fixture.dat")
            check(zero.createNewFile())
            java.io.RandomAccessFile(zero,"rw").use { it.setLength(LibraryVirgl353.zeroBytes); it.fd.sync() }
            val entries = listOf(
                GameDisk307.Entry("Direct3D.exe",LibraryVirgl353.fixturePin.bytes,LibraryVirgl353.fixturePin.sha256),
                GameDisk307.Entry("fixture.dat",LibraryVirgl353.zeroBytes,LibraryVirgl353.zeroSha))
            val proof = GameDisk307.write(root,entries,File(prepared,"game.raw"),File(prepared,"expected.sha256")) {
                check(dir.usableSpace >= 1073741824L)
            }
            check(proof.bytes == LibraryVirgl353.fixtureDiskBytes && proof.sha256 == LibraryVirgl353.fixtureDiskSha &&
                proof.checksumsSha256 == LibraryVirgl353.fixtureSumsSha)
            val config = SessionPreparation314.write(prepared,"Direct3D.exe",proof,8,3072,"1280x720")
            val meta = PreparedSession316.Meta("Direct3D.exe",proof.bytes,proof.sha256,proof.checksumsSha256,config,8,3072,"1280x720")
            return runPreparedGame317(prepared to meta,true,true,true)
        } finally {
            check(dir.parentFile == cache && dir.canonicalFile == dir.absoluteFile)
            check(!dir.exists() || dir.deleteRecursively()) { "Cannot clear fixed diagnostic staging directory" }
        }
    }

    private fun raw170Source(): File {''')
write("MainActivity.kt",s)
s=read("GameLibrary301.kt")
s=once(s,"private val runPreparedGame317: (Pair<File, PreparedSession316.Meta>, Boolean) -> Map<String, Any>)","private val runPreparedGame317: (Pair<File, PreparedSession316.Meta>, Boolean, Boolean, Boolean) -> Map<String, Any>, private val testAccelerated353: () -> Map<String, Any>)")
for w in ("true","false"):
    s=once(s,"runPreparedGame317(preparedSelection317(row), "+w+")","runPreparedGame317(preparedSelection317(row), "+w+",false,false)")
s=once(s,'                "validatePreparedSession" -> {','''                "launchAcceleratedGame353", "testAccelerated353" -> {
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
                "validatePreparedSession" -> {''')
write("GameLibrary301.kt",s)
s=read("game_library_screen.dart")
s=once(s,"Future<void> _launchPreparedGame317(Map<String, dynamic> game) async {","Future<void> _launchPreparedGame317(Map<String, dynamic>? game, {String method = 'launchPreparedGame317'}) async {")
s=once(s,"'launchPreparedGame317', {'id': game['id']});","method, game == null ? null : {'id': game['id']});")
s=once(s,'''                      TextButton.icon(
                        onPressed:
                            _busy ? null : () => _run(() => _discard(game)),''','''                      OutlinedButton.icon(
                        onPressed: _busy ? null : () => _run(() => _launchPreparedGame317(game, method: 'launchAcceleratedGame353')),
                        icon: const Icon(Icons.speed),
                        label: Text(t('تشغيل VirGL تجريبي', 'Experimental VirGL launch')),
                      ),
                      TextButton.icon(
                        onPressed:
                            _busy ? null : () => _run(() => _discard(game)),''')
s=once(s,'''              onTap: _busy ? null : () => _run(() => _testFixedProfile(cpu)),
            )),
        ],''','''              onTap: _busy ? null : () => _run(() => _testFixedProfile(cpu)),
            )),
          Card(
            key: const ValueKey('pf353-fixed-gpu-test'),
            child: ListTile(
              title: Text(t('PF353 اختبار نافذة Windows وتسريع GPU', 'PF353 Windows GPU window test')),
              subtitle: Text(t('اختبار ثابت دون لعبة. انتظر ظهور النافذة الخضراء، ثم اضغط داخلها لتتحول إلى الأحمر وأرسل التقرير.', 'Fixed test, not a game. Wait for the green window, tap inside to turn it red, then copy the report.')),
              onTap: _busy ? null : () => _run(() => _launchPreparedGame317(null, method: 'testAccelerated353')),
              trailing: TextButton(onPressed: _busy ? null : () => _run(() => _launchPreparedGame317(null, method: 'testAccelerated353')), child: Text(t('اختبار', 'Test'))),
            ),
          ),
        ],''')
write("game_library_screen.dart",s)
template=P("research/pf353-android/LibraryVirgl353.kt.in").read_text()
for key,value in {"ENGINE_BYTES":n["bytes"],"ENGINE_SHA":n["sha256"],"TRUSTED_BYTES":g["trusted_bytes"],"TRUSTED_SHA":g["trusted_sha256"],"SUMS_SHA":g["fixture_checksums_sha256"],"ZERO_SHA":g["zero_padding_sha256"]}.items():
    template=once(template,"@"+key+"@",str(value))
write("LibraryVirgl353.kt",template)
print("PF353_EXACT_PRODUCTION_SOURCE_ADDITIVE_OPT_IN_REPLAY_OK")
