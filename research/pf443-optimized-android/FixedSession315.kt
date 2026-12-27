package com.playforge.playforge

import android.app.Activity
import android.app.ActivityManager
import android.os.Build
import android.os.PowerManager
import android.os.SystemClock
import android.system.Os
import android.system.OsConstants
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.InputStream
import java.io.OutputStream
import java.security.MessageDigest
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import java.util.zip.GZIPInputStream

/** Reviewed fixed fixtures or explicitly confirmed offline prepared-library process session.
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
    private val release: (Process) -> Unit,
    private val imported: Pair<File, PreparedSession316.Meta>? = null,
    private val worker4: Boolean = false,
    private val newRoot338: Boolean = false,
    private val accelerated353: Boolean = false,
    private val fixture353: Boolean = false,
    private val direct355: AndroidDirectBridge355? = null,
    private val graphicsDiagnostic360: Boolean = false,
    private val zink389: Boolean = false,
    private val desktop393:Boolean=false,
    private val perf426:PerfSession426.State?=null
) {
    private val cpu = 8
    private val ram = if (direct355 != null) DirectConfig355.RAM else 3072
    private val dataPin = imported?.second?.let { FixedProfile309.Pin(it.diskBytes, it.diskSha256) } ?: session.data
    private val label = if (imported == null) session.label else "library"
    private val renderThreads = LibraryRender334.threads(imported != null, worker4)
    private val useNewRoot338 = LibraryRoot338.requireProfile(imported != null, worker4, newRoot338)
    private val activeSourcePin = if (useNewRoot338) FixedProfile309.Pin(LibraryRoot338.compressedBytes, LibraryRoot338.compressedSha) else sourcePin
    private val activeRootPin = if (useNewRoot338) FixedProfile309.Pin(8589934592L, LibraryRoot338.rawSha) else rootPin
    private val trustedPin = if (graphicsDiagnostic360) FixedProfile309.Pin(37094690L, "f03722724c99e537aa3910850de8cc09289f3e9ce07a343c90010320540f34cb") else if (direct355 != null) FixedProfile309.Pin(36994324L, "d7ee2d6d4b60407c6e1b81d52ade6c4070ba4946941ccd024e0456c18509f586") else if (accelerated353) LibraryVirgl353.trustedPin else if (imported == null) session.trusted else if (useNewRoot338) FixedProfile309.Pin(23093011L, "1781f6238a3dfd5e2baf2ce60edd30d77982c719b550a8c1b0b5e7074d7bbee8") else if (renderThreads == 4) FixedProfile309.Pin(23092355L, "b15cbaa696786a15efb951e2bd8a624c6429b48c1939a01b3e5a86cc5ee25436") else FixedProfile309.Pin(23092359L, "2a80715dbe61e3ceb21552f60d268d3b160dd8d25296a55f392102b08bcba3c6")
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
        if (direct355 != null && min >= DirectConfig355.HOST_AVAILABLE) DirectConfig355.requireMemory(info.availMem,info.totalMem,info.lowMemory,foreground())
        check(!info.lowMemory && info.availMem >= min) { "Insufficient host memory: ${info.availMem / 1048576L} MiB" }
        check(Build.VERSION.SDK_INT < 29 || power.currentThermalStatus < PowerManager.THERMAL_STATUS_SEVERE) { "Thermal limit" }
    }
    private fun checkDeadline(deadline: Long, min: Long = 1073741824L) {
        if(graphicsDiagnostic360)SyntheticSession390.require().check()
        if(perf426!=null)perf426.check() else if(desktop393&&!graphicsDiagnostic360)SelectedDesktopSession395.require().check()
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
        var live: LibraryLive328? = null
        var workspace: File? = null
        var guard335: LibraryDiskGuard335? = null
        var nextIdentityCheck335 = 0L
        var reader: Thread? = null
        var directReader355: Thread? = null
        var screen416:LiveScreen416?=null
        var adaptiveScreen435:AdaptiveScreen435?=null
        var keyboardScreen436:KeyboardScreen436?=null
        var optimizedScreen443:KeyboardScreen443?=null
        var perfScreen426:PerfScreen426?=null
        var stop421:LiveStop421?=null
        var workspaceRemoval421="NOT_CREATED"
        var screenReader416:Thread?=null
        val screenError416=AtomicBoolean(false)
        val directError355 = AtomicBoolean(false)
        val directDone355 = AtomicBoolean(false)
        val output = ByteArrayOutputStream()
        val failedRead = AtomicBoolean(false)
        val phases = mutableListOf<String>()
        var ok = false
        var reason = ""
        var guestExit: Int? = null
        var routeVerified353 = false
        var fixtureVerified353 = false
        try {
            val synthetic390=if(graphicsDiagnostic360)SyntheticSession390.require() else null
            val selected395=if(desktop393&&!graphicsDiagnostic360&&perf426==null)SelectedDesktopSession395.require() else null
            val screenMode416=selected395?.liveScreen416==true
            val adaptive435=selected395?.adaptive435==true
            val keyboard436=selected395?.keyboard436==true
            val privateUser438=selected395?.privateUser438==true
            val optimized443=selected395?.optimized443==true
            check(!optimized443||privateUser438&&keyboard436)
            check(!privateUser438||keyboard436&&direct355!=null)
            check(!keyboard436||adaptive435&&screenMode416&&perf426==null)
            check(!adaptive435||screenMode416&&perf426==null)
            val liveMode426=screenMode416||perf426!=null
            val nohash426=perf426!=null&&perf426.run!=PerfAdmission426.Run.TIMING_PFS2
            stop421=selected395?.stop421?:perf426?.ledger
            check(!screenMode416||(direct355!=null&&desktop393&&!graphicsDiagnostic360&&!fixture353))
            val capsulePin416=if(liveMode426)FixedProfile309.Pin(19062L,"b97859c42335e54fefb5e6ac97e76adc662273ae0a1cdd1e9317251fd15c3781") else null
            val productionPin425=if((screenMode416&&!adaptive435)||perf426?.run==PerfAdmission426.Run.TIMING_PFS2)FixedProfile309.Pin(24277L,"e4948a02322e4d075c0246e665afc260c69d3e061d56001c2d0433aac16cbbe0") else null
            val optimizedPin443=if(optimized443)FixedProfile309.Pin(30631L,"b15380d4d3ec7b53fe8012df756baeb5c6164169fb2b7bd347ecc96c9f7ef81a") else null
            val privatePin438=if(privateUser438&&!optimized443)FixedProfile309.Pin(29171L,"2e7f882f82f9e2e41afa335098cb247c0e5ac98501c91d54b87e07a172dc8871") else null
            val keyboardPin436=if(keyboard436&&!privateUser438)FixedProfile309.Pin(27524L,"d2f9456ea33399ca0a33975ed6867232a475a420bfc96def2873dc559a60e8fa") else null
            val adaptivePin435=if(adaptive435&&!keyboard436)FixedProfile309.Pin(25846L,"907c8d70c1115a16142fefc6ecc47d34c4f4bf5b051740dfa6a111b32dcaacdb") else null
            val experimentPin426=if(nohash426)FixedProfile309.Pin(23218L,"0c46804f26df21ca05550f6dbeba42dc3f237ce45f22e4d0642d049ef6d8ee08") else null
            synthetic390?.check()
            if(perf426!=null){perf426.check();check(direct355!=null&&desktop393&&accelerated353&&!graphicsDiagnostic360&&!zink389&&!fixture353&&!screenMode416)}
            else if(zink389||desktop393)DesktopGameRoute395.requireSelection(graphicsDiagnostic360,zink389,desktop393,direct355!=null&&!graphicsDiagnostic360)
            check(!graphicsDiagnostic360 || (direct355 != null && accelerated353 && !fixture353)) { "Unreviewed graphics diagnostic profile" }
            LibraryVirgl353.requireProfile(imported != null, worker4, accelerated353, fixture353)
            if (direct355 != null) {
                check(imported != null && worker4 && useNewRoot338 && accelerated353 && !fixture353)
                check(imported.second.entry == DirectControl355.CONTROL_ENTRY)
                check(dataPin.bytes > DirectControl355.PADDING && dataPin.bytes <= 84L*1024*1024)
            }
            check(!accelerated353 || useNewRoot338) { "PF353 requires the reviewed reconstructed Wine root" }
            check(!fixture353 || (dataPin.bytes == LibraryVirgl353.fixtureDiskBytes && dataPin.sha256 == LibraryVirgl353.fixtureDiskSha))
            check(Build.VERSION.SDK_INT >= 34 && Build.SUPPORTED_ABIS.firstOrNull() == "arm64-v8a")
            check((cpu == 4 && ram == 2048 && scratchPin.bytes == 536870912L) ||
                (cpu == 8 && ram == 3072 && scratchPin.bytes == 3221225472L) ||
                (direct355 != null && cpu == DirectConfig355.CPU && ram == DirectConfig355.RAM && scratchPin.bytes == DirectConfig355.SCRATCH)) { "Unreviewed profile" }
            val bootMemory355 = if (direct355 != null) DirectConfig355.HOST_AVAILABLE else 5368709120L
            resources(bootMemory355)
            val storage335 = LibraryDiskIdentity335.storageRoot(imported != null, activity.cacheDir, activity.noBackupFilesDir).canonicalFile
            check(storage335.isDirectory) { "Private session storage unavailable" }
            check(storage335.usableSpace >= 9663676416L + trustedPin.bytes + (capsulePin416?.bytes?:0L) + (productionPin425?.bytes?:0L) + (privatePin438?.bytes?:0L) + (optimizedPin443?.bytes?:0L) + (experimentPin426?.bytes?:0L) + (if (imported == null) 2 * dataPin.bytes + session.compressed.bytes else dataPin.bytes) + scratchPin.bytes + 33554432L)
            verifyReviewedInputs()
            val deadline = SystemClock.elapsedRealtime() + 900000L
            val nativeDirectory = File(activity.applicationInfo.nativeLibraryDir)
            val engine = File(nativeDirectory, if (accelerated353) LibraryVirgl353.engineName else "libplayforge_qemu_data312.so")
            verifyFile(engine, if (accelerated353) LibraryVirgl353.enginePin else enginePin, deadline)
            if (accelerated353) {
                verifyFile(File(nativeDirectory,"libvirglrende256.so"),LibraryVirgl353.rendererPin,deadline)
                verifyFile(File(nativeDirectory,"libepoxy.so"),LibraryVirgl353.epoxyPin,deadline)
            }
            if(zink389||desktop393)synthetic390?.phase(SyntheticSession390.Phase.MODULE)
            selected395?.phase(SelectedDesktopSession395.Phase.MODULE)
            val zinkModule = if (zink389) ZinkModule389.verify(activity) { checkDeadline(deadline, bootMemory355) } else null
            if (zinkModule != null) phases.add("PF389_ANDROID_INSTALLED_MODULE_CERT_VERSION_HASH_OK")
            val desktopModule=if(desktop393)DesktopModule393.verify(activity){checkDeadline(deadline,bootMemory355)} else null
            if(desktopModule!=null)phases.add("PF394_ANDROID_EXACT_PF394_APK_CERT_VERSION_NATIVE_HASH_OK")
            synthetic390?.phase(SyntheticSession390.Phase.STAGE)
            selected395?.phase(SelectedDesktopSession395.Phase.STAGE)
            verifyFile(source, activeSourcePin, deadline)
            phases.add("PF309_ANDROID_FIXED_INPUTS_OK")
            val dir = java.nio.file.Files.createTempDirectory(storage335.toPath(),
                if (imported == null) "pf309-fixed-" else "pf335-active-").toFile()
            if (imported != null) {
                check(dir.parentFile == storage335 && dir.canonicalFile == dir.absoluteFile)
                phases.add("PF335_ANDROID_PRIVATE_WORKSPACE_OK")
            }
            workspace = dir
            val boot = File(dir, "boot.cpio.gz")
            val trusted = File(dir, "trusted.bin")
            val prefix = "diagnostic/fixed315/"
            stageAsset(if (graphicsDiagnostic360) "library360/trusted-graphics.bin" else if (direct355 != null) "library355/trusted-direct.bin" else if (accelerated353) "library353/trusted.bin" else if (imported == null) prefix + "trusted.bin" else if (useNewRoot338) "library338/trusted.bin" else if (renderThreads == 4) "library334/trusted.bin" else "library330/trusted.bin", trusted, trustedPin, deadline)
            val capsule416=if(capsulePin416!=null)File(dir,"live416.bin").also{
                stageAsset("library416/live-screen-delta.bin",it,capsulePin416,deadline)
                phases.add("PF416_ANDROID_EXACT_ADDITIVE_GUEST_CAPSULE_OK")
            } else null
            val production425=if(productionPin425!=null)File(dir,"production425.bin").also{
                stageAsset("library425/production-screen-delta.bin",it,productionPin425,deadline)
                phases.add("PF425_ANDROID_EXACT_REPLACEMENT_PRODUCTION_CAPSULE_OK")
            } else null
            val keyboardCapsule436=if(keyboardPin436!=null)File(dir,"keyboard436.bin").also{
                stageAsset("library436/keyboard-screen.bin",it,keyboardPin436,deadline)
                phases.add("PF436_ANDROID_EXACT_KEYBOARD_CAPSULE_OK")
            } else null
            val optimizedCapsule443=if(optimizedPin443!=null)File(dir,"optimized443.bin").also{
                stageAsset("library443/optimized-screen.bin",it,optimizedPin443,deadline)
                phases.add("PF443_ANDROID_EXACT_OPTIMIZED_SCREEN_CAPSULE_OK")
            } else null
            val privateCapsule438=if(privatePin438!=null)File(dir,"private438.bin").also{
                stageAsset("library438/private-user-screen.bin",it,privatePin438,deadline)
                phases.add("PF438_ANDROID_EXACT_PRIVATE_USER_CAPSULE_OK")
            } else null
            val adaptiveCapsule435=if(adaptivePin435!=null)File(dir,"adaptive435.bin").also{
                stageAsset("library435/quiet-adaptive-screen.bin",it,adaptivePin435,deadline)
                phases.add("PF435_ANDROID_EXACT_ADAPTIVE_PRODUCTION_CAPSULE_OK")
            } else null
            val experiment426=if(experimentPin426!=null)File(dir,"experiment426.bin").also{
                stageAsset("library426/experiment-screen-delta.bin",it,experimentPin426,deadline)
                phases.add("PF426_ANDROID_EXACT_FIXED_EXPERIMENT_CAPSULE_OK_NO_FRAME_INTEGRITY")
            } else null
            val preparedDir: File
            val staged: PreparedSession316.Staged
            if (imported == null) {
                preparedDir = File(dir, "prepared316")
                check(preparedDir.mkdir())
                val preparedData = File(preparedDir, "game.raw")
                val sums = File(preparedDir, "expected.sha256")
                val reference = File(dir, "reference.bin")
                val compressed = File(dir, "game.raw.gz")
                stageAsset(prefix + session.label + "/expected.sha256", sums, session.sums, deadline)
                stageAsset(prefix + session.label + "/config.bin", reference, session.config, deadline)
                stageAsset(prefix + session.label + "/game.bin", compressed, session.compressed, deadline)
                check(preparedData.createNewFile())
                preparedData.outputStream().use { out ->
                    GZIPInputStream(compressed.inputStream().buffered(), 1024 * 1024).use { verify(it, dataPin, deadline, out) }
                    out.fd.sync()
                }
                verifyFile(preparedData, dataPin, deadline)
                val proof = GameDisk307.Proof(dataPin.bytes, dataPin.sha256, session.sums.sha256)
                val configSha = SessionPreparation314.write(preparedDir, session.entry, proof, cpu, ram, "1280x720")
                val meta = PreparedSession316.Meta(session.entry, dataPin.bytes, dataPin.sha256,
                    session.sums.sha256, configSha, cpu, ram, "1280x720")
                staged = PreparedSession316.stage(preparedDir, File(dir, "launch316"), meta) {
                    checkDeadline(deadline)
                    check(dir.usableSpace >= 1073741824L)
                }
                val decoded = GZIPInputStream(staged.config.inputStream()).use { it.readBytes() }
                val expectedConfig = GZIPInputStream(reference.inputStream()).use { it.readBytes() }
                check(decoded.contentEquals(expectedConfig)) { "Generated session differs from reviewed config" }
            } else {
                preparedDir = imported.first
                staged = PreparedSession316.stage(preparedDir, File(dir, "launch316"), imported.second) {
                    checkDeadline(deadline)
                    check(dir.usableSpace >= 1073741824L)
                }
                phases.add("PF317_ANDROID_LIBRARY_DISK_STAGED_OK")
            }
            val data = staged.disk
            val preparedData = File(preparedDir, "game.raw")
            val actual = if (direct355 == null) staged.config.readBytes() else {
                val sums = File(preparedDir,"expected.sha256")
                check(sums.isFile && sums.canonicalFile == sums.absoluteFile && sums.length() in 1L..(17L*1024*1024))
                verifyFile(sums,FixedProfile309.Pin(sums.length(),checkNotNull(imported).second.sumsSha256),deadline)
                DirectConfig355.write(dataPin.bytes,dataPin.sha256,sums.readText(Charsets.UTF_8))
            }
            phases.add("PF316_ANDROID_PREPARED_DISK_STAGED_OK " + label)
            check(boot.createNewFile())
            boot.outputStream().use { out ->
                trusted.inputStream().use { verify(it, trustedPin, deadline, out) }
                out.write(actual)
                if(capsule416!=null)capsule416.inputStream().use { verify(it,checkNotNull(capsulePin416),deadline,out) }
                if(production425!=null)production425.inputStream().use { verify(it,checkNotNull(productionPin425),deadline,out) }
                if(keyboardCapsule436!=null)keyboardCapsule436.inputStream().use { verify(it,checkNotNull(keyboardPin436),deadline,out) }
                if(optimizedCapsule443!=null)optimizedCapsule443.inputStream().use { verify(it,checkNotNull(optimizedPin443),deadline,out) }
                if(privateCapsule438!=null)privateCapsule438.inputStream().use { verify(it,checkNotNull(privatePin438),deadline,out) }
                if(adaptiveCapsule435!=null)adaptiveCapsule435.inputStream().use { verify(it,checkNotNull(adaptivePin435),deadline,out) }
                if(experiment426!=null)experiment426.inputStream().use { verify(it,checkNotNull(experimentPin426),deadline,out) }
                out.fd.sync()
            }
            val bootPin = FixedProfile309.Pin(boot.length(), boot.inputStream().use {
                MessageDigest.getInstance("SHA-256").digest(it.readBytes()).joinToString("") { b -> "%02x".format(b.toInt() and 255) }
            })
            verifyFile(boot, bootPin, deadline)
            phases.add("PF315_ANDROID_JAVA_SESSION_CONFIG_OK " + label)
            val scratch = File(dir, "scratch.raw")
            check(scratch.createNewFile())
            java.io.RandomAccessFile(scratch, "rw").use { it.setLength(scratchPin.bytes); it.fd.sync() }
            verifyFile(scratch, scratchPin, deadline)
            phases.add("PF309_ANDROID_BLANK_SCRATCH_OK")
            val disk = File(dir, "wine-root.ext4")
            check(disk.createNewFile())
            disk.outputStream().use { out ->
                GZIPInputStream(source.inputStream().buffered(), 1024 * 1024).use { input ->
                    verify(input, activeRootPin, deadline, out)
                }
                out.fd.sync()
            }
            verifyFile(disk, activeRootPin, deadline)
            phases.add("PF309_ANDROID_DISPOSABLE_ROOT_OK")
            phases.add("PF315_ANDROID_DIRECT_DATA_SELECTED")
            val guestCpuModel = LibraryCpu321.model(imported != null)
            if (imported != null) phases.add("PF321_ANDROID_LIBRARY_CPU_REQUESTED=" + guestCpuModel)
            val guestAccelMode = LibraryAccel331.mode(imported != null)
            if (imported != null) {
                phases.add("PF331_ANDROID_LIBRARY_TCG_REQUESTED=" + guestAccelMode)
                phases.add("PF334_ANDROID_LIBRARY_RENDER_WORKERS_REQUESTED=" + renderThreads)
                if (useNewRoot338) phases.add("PF338_ANDROID_RECONSTRUCTED_SERIALIZED_ROOT_PROFILE")
            }
            val firmware353 = if (!accelerated353) File(guestRoot,"firmware") else File(dir,"firmware353").also { firmware ->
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
            val selectedEngine=if(desktopModule!=null)File(desktopModule.directory,DesktopModule393.engineName) else engine
            val displayArgs=LibraryVirgl353.displayArgs(accelerated353).let{if(desktop393)DesktopRoute393.displayArgs(it) else it}
                .let{if(liveMode426)LiveScreen416.displayArgs(it) else it}
            val builder = ProcessBuilder(selectedEngine.absolutePath,
                "-no-user-config", "-L", firmware353.absolutePath,
                "-bios", File(firmware353, "bios-256k.bin").absolutePath,
                "-machine", "pc", "-accel", guestAccelMode, "-cpu", guestCpuModel, "-smp", cpu.toString(), "-m", ram.toString(),
                "-nodefaults", *displayArgs.toTypedArray(), "-monitor", "none", "-serial", "stdio", "-nic", "none",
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
            if (accelerated353) env["LD_LIBRARY_PATH"] = nativeDirectory.absolutePath
            if (zinkModule != null) {
                ZinkModule389.requireCurrent(activity,zinkModule)
                ZinkModule389.configure(env,zinkModule)
                phases.add("PF389_ANDROID_PRIVATE_ZINK_NORP_SELECTED")
            }
            if(desktopModule!=null){
                DesktopModule393.requireCurrent(activity,desktopModule)
                DesktopModule393.configure(env,desktopModule)
                phases.add("PF394_ANDROID_PRIVATE_ZINK_DESKTOP_NORP_SELECTED")
            }
            if (graphicsDiagnostic360) env["PLAYFORGE_PF348_TRACE"] = "1"
            env["PLAYFORGE_FIXED_SYNC_IO"] = "1"
            env["PLAYFORGE_LARGE_DISK_PATH"] = disk.absolutePath
            env["PLAYFORGE_SCRATCH_DISK_PATH"] = scratch.absolutePath
            env["PLAYFORGE_DATA_DISK_PATH"] = data.absolutePath
            env["PLAYFORGE_DATA_DISK_BYTES"] = dataPin.bytes.toString()
            checkDeadline(deadline, bootMemory355)
            if (imported != null) {
                guard335 = LibraryDiskGuard335(listOf(
                    Triple("root", disk, activeRootPin.bytes),
                    Triple("data", data, dataPin.bytes),
                    Triple("scratch", scratch, scratchPin.bytes)))
                guard335.verify()
                phases.add("PF335_ANDROID_DISK_IDENTITIES_PINNED=3")
            }
            if (direct355 != null) {
                builder.command(builder.command().toList()+direct355.qemuArgs())
                if(screenMode416){
                    val selected=checkNotNull(selected395)
                    selected.phase(SelectedDesktopSession395.Phase.BOOT)
                    if(optimized443){
                        val screen=KeyboardScreen443.prepare(activity,dir,{cause->selected.stop(cause)}){checkDeadline(deadline)}
                        optimizedScreen443=screen
                        builder.command(builder.command().toList()+screen.qemuArgs())
                    }else if(keyboard436){
                        val screen=KeyboardScreen436.prepare(activity,dir,{cause->selected.stop(cause)}){checkDeadline(deadline)}
                        keyboardScreen436=screen
                        builder.command(builder.command().toList()+screen.qemuArgs())
                    }else if(adaptive435){
                        val screen=AdaptiveScreen435.prepare(activity,dir,{cause->selected.stop(cause)}){checkDeadline(deadline)}
                        adaptiveScreen435=screen
                        builder.command(builder.command().toList()+screen.qemuArgs())
                    }else{
                        val screen=LiveScreen416.prepare(activity,dir,{cause->selected.stop(cause)}){checkDeadline(deadline)}
                        screen416=screen
                        builder.command(builder.command().toList()+screen.qemuArgs())
                    }
                }
                if(perf426!=null){
                    perf426.enterBoot()
                    val screen=PerfScreen426.prepare(activity,dir,perf426.run,{cause->perf426.stop(cause)}){checkDeadline(deadline)}
                    perfScreen426=screen
                    builder.command(builder.command().toList()+screen.qemuArgs())
                }
                DirectChild355.wrap(builder)
            }
            synthetic390?.check()
            synthetic390?.phase(SyntheticSession390.Phase.BOOT)
            selected395?.phase(SelectedDesktopSession395.Phase.BOOT)
            if(desktopModule!=null)DesktopModule393.requireCurrent(activity,desktopModule)
            selected395?.check()
            val process = start(builder)
            child = process
            if (direct355 != null) {
                val directDeadline355 = synthetic390?.capDeadline(SyntheticSession390.BOOT_MS) ?: perf426?.capDeadline(SyntheticSession390.BOOT_MS) ?: selected395?.capDeadline(3600000L) ?: (SystemClock.elapsedRealtime() + 3600000L)
                val pid = DirectChild355.readPid(process) { checkDeadline(directDeadline355) }
                directReader355 = Thread {
                    try {
                        direct355.serve(pid,8_000_000) { checkDeadline(directDeadline355) }
                        directDone355.set(true)
                    } catch (e: Exception) {
                        stop421?.failure("DIRECT_WORKER",e)
                        directError355.set(true)
                        process.destroyForcibly()
                    }
                }.apply { isDaemon = true; start() }
                screen416?.let { screen ->
                    screenReader416=Thread {
                        try{screen.serve(pid,directDeadline355){checkDeadline(directDeadline355,1107296256L)}}
                        catch(e:Exception){stop421?.failure("SCREEN_WORKER",e);screenError416.set(true);if(process.isAlive)process.destroyForcibly()}
                    }.apply{isDaemon=true;start()}
                    phases.add("PF416_ANDROID_PRIVATE_LIVE_SCREEN_TRANSPORT_STARTED")
                }
                optimizedScreen443?.let{screen->
                    screenReader416=Thread {
                        try{screen.serve(pid,directDeadline355){checkDeadline(directDeadline355,1107296256L)}}
                        catch(e:Exception){stop421?.failure("SCREEN_WORKER",e);screenError416.set(true);if(process.isAlive)process.destroyForcibly()}
                    }.apply{isDaemon=true;start()}
                    phases.add("PF443_ANDROID_PRIVATE_OPTIMIZED_SCREEN_TRANSPORT_STARTED")
                }
                keyboardScreen436?.let{screen->
                    screenReader416=Thread {
                        try{screen.serve(pid,directDeadline355){checkDeadline(directDeadline355,1107296256L)}}
                        catch(e:Exception){stop421?.failure("SCREEN_WORKER",e);screenError416.set(true);if(process.isAlive)process.destroyForcibly()}
                    }.apply{isDaemon=true;start()}
                    phases.add("PF436_ANDROID_PRIVATE_KEYBOARD_SCREEN_TRANSPORT_STARTED")
                }
                adaptiveScreen435?.let{screen->
                    screenReader416=Thread {
                        try{screen.serve(pid,directDeadline355){checkDeadline(directDeadline355,1107296256L)}}
                        catch(e:Exception){stop421?.failure("SCREEN_WORKER",e);screenError416.set(true);if(process.isAlive)process.destroyForcibly()}
                    }.apply{isDaemon=true;start()}
                    phases.add("PF435_ANDROID_PRIVATE_ADAPTIVE_SCREEN_TRANSPORT_STARTED")
                }
                perfScreen426?.let{screen->
                    screenReader416=Thread {
                        try{screen.serve(pid,directDeadline355){checkDeadline(directDeadline355,1107296256L)}}
                        catch(e:Exception){stop421?.failure("SCREEN_WORKER",e);screenError416.set(true);if(process.isAlive)process.destroyForcibly()}
                    }.apply{isDaemon=true;start()}
                    phases.add("PF426_ANDROID_FIXED_PRIVATE_SCREEN_TRANSPORT_STARTED")
                }
                phases.add("PF355_ANDROID_PRIVATE_DIRECT_TRANSPORT_STARTED")
            }
            val bridge = if (imported == null || liveMode426) null else if(synthetic390!=null)synthetic390.live else if(selected395!=null)selected395.live else LibraryLive328.attach()
            live = bridge
            if (bridge == null) process.outputStream.close()
            reader = Thread {
                try {
                    process.inputStream.use { input ->
                        val buf = ByteArray(8192)
                        while (true) {
                            val n = input.read(buf)
                            if (n < 0) break
                            check(n > 0)
                            if (bridge == null) {
                                check(output.size() + n <= (if(liveMode426)4*MAX_OUTPUT else MAX_OUTPUT)) { "Guest output budget exceeded" }
                                screen416?.observe(buf,n)
                                adaptiveScreen435?.observe(buf,n)
                                keyboardScreen436?.observe(buf,n)
                                optimizedScreen443?.observe(buf,n)
                                perfScreen426?.observe(buf,n)
                                output.write(buf, 0, n)
                            } else bridge.filter(buf,n) { bytes,count ->
                                check(output.size() + count <= 4 * MAX_OUTPUT) { "Guest output budget exceeded" }
                                output.write(bytes,0,count)
                            }
                        }
                        bridge?.finish { bytes,count ->
                            check(output.size() + count <= 4 * MAX_OUTPUT)
                            output.write(bytes,0,count)
                        }
                    }
                } catch (e: Exception) {
                    stop421?.failure("OUTPUT_WORKER",e)
                    failedRead.set(true)
                    process.destroyForcibly()
                }
            }.apply { isDaemon = true; start() }
            val bootDeadline = synthetic390?.capDeadline(SyntheticSession390.BOOT_MS) ?: perf426?.capDeadline(SyntheticSession390.BOOT_MS) ?: selected395?.capDeadline(3600000L) ?: (SystemClock.elapsedRealtime() + (if (imported == null) 1800000L else 3600000L))
            while (!process.waitFor(200, TimeUnit.MILLISECONDS)) {
                checkDeadline(bootDeadline)
                if (guard335 != null && SystemClock.elapsedRealtime() >= nextIdentityCheck335) {
                    guard335.verify()
                    if(desktopModule!=null)DesktopModule393.requireCurrent(activity,desktopModule)
                    nextIdentityCheck335 = SystemClock.elapsedRealtime() + 1000L
                }
                check(!failedRead.get() && !directError355.get() && !screenError416.get())
                check(bridge?.stopRequested != true) { "Session stopped by user" }
                bridge?.command(SystemClock.elapsedRealtime())?.let { command ->
                    process.outputStream.write(command.toByteArray(Charsets.US_ASCII))
                    process.outputStream.flush()
                }
            }
            stop421?.check()
            synthetic390?.phase(SyntheticSession390.Phase.VERIFY)
            selected395?.phase(SelectedDesktopSession395.Phase.VERIFY)
            reader.join(5000)
            check(!reader.isAlive && !failedRead.get()) { "Guest output incomplete" }
            if (direct355 != null) {
                directReader355?.join(5000)
                check(directReader355?.isAlive == false && directDone355.get() && !directError355.get()) { "Direct source transport incomplete" }
            }
            if(liveMode426){
                screenReader416?.join(10000)
                check(screenReader416?.isAlive==false&&!screenError416.get()){ "Live screen reader incomplete" }
            }
            check(process.exitValue() == 0) { "QEMU exit: ${process.exitValue()}" }
            guard335?.let {
                it.verify()
                phases.add("PF335_ANDROID_ACTIVE_DISK_IDENTITY_OK")
            }
            val raw = output.toString("UTF-8")
            if(screenMode416){
                if(optimized443){
                    checkNotNull(optimizedScreen443).requireClean(raw)
                    PrivateUser438.verify(raw,checkNotNull(selected395).privateRoots438())
                    phases.add("PF438_ANDROID_PRIVATE_USER_SESSION_ONLY_CAP_AND_CLEANUP_VERIFIED")
                    phases.add("PF443_ANDROID_VERIFIED_ADAPTIVE_SCREEN_AND_ESCAPE_NO_GAME_CERTIFICATION")
                    phases.add("PF435_ANDROID_WINE_TRACE_DISABLED_NO_TRACE_CLAIM")
                }else if(keyboard436){
                    checkNotNull(keyboardScreen436).requireClean(raw)
                    if(privateUser438){
                        PrivateUser438.verify(raw,checkNotNull(selected395).privateRoots438())
                        phases.add("PF438_ANDROID_PRIVATE_USER_SESSION_ONLY_CAP_AND_CLEANUP_VERIFIED")
                    }
                    phases.add("PF436_ANDROID_REAL_720P_PFK2_KEYBOARD_TERMINAL_VERIFIED_NO_GAME_CERTIFICATION")
                    phases.add("PF435_ANDROID_WINE_TRACE_DISABLED_NO_TRACE_CLAIM")
                }else if(adaptive435){
                    checkNotNull(adaptiveScreen435).requireClean(raw)
                    phases.add("PF435_ANDROID_REAL_720P_ADAPTIVE_SURFACE_AND_GUEST_TERMINAL_VERIFIED_NO_GAME_CERTIFICATION")
                    phases.add("PF435_ANDROID_WINE_TRACE_DISABLED_NO_TRACE_CLAIM")
                }else{
                    checkNotNull(screen416).requireClean(raw)
                    phases.add("PF416_ANDROID_REAL_720P_SURFACE_AND_GUEST_TERMINAL_VERIFIED_NO_GAME_CERTIFICATION")
                }
            }
            if(perf426!=null){checkNotNull(perfScreen426).requireClean(raw);phases.add("PF426_ANDROID_FIXED_TRANSPORT_TERMINAL_OK_NO_GAME_CERTIFICATION")}
            val serial = if (imported == null) raw else LibraryOutput318.evidence(raw)
            val routeSerial391 = if (graphicsDiagnostic360) GraphicsRoute391.scope(serial,zinkModule!=null||desktopModule!=null) else serial
            guestExit = FixedSessionEvidence315.requireSuccess(serial, if (imported == null) session.expectedExit else null, dataPin.bytes)
            if (direct355 != null) {
                DirectSessionEvidence355.requireSuccess(serial)
                phases.add("PF355_ANDROID_METADATA_CONTROL_AND_DIRECT_SOURCE_OK")
                if (graphicsDiagnostic360) {
                    direct355.requireSyntheticNoReads390()
                    phases.add("PF390_ANDROID_SYNTHETIC_ZERO_SELECTED_SOURCE_REQUESTS")
                    check(GraphicsInventory360.report(serial,desktop393).startsWith("PF360_GRAPHICS_INVENTORY status=COMPLETE ")) { "Bounded graphics inventory incomplete" }
                    phases.add("PF360_ANDROID_SYNTHETIC_GRAPHICS_INVENTORY_OK")
                    if(desktopModule!=null){
                        DesktopModule393.requireCurrent(activity,desktopModule)
                        DesktopCallbackEvidence394.requireProof(raw)
                        phases.add("PF394_ANDROID_DESKTOP_CALLBACK_TWO_ACTUAL_CONTEXTS_OK")
                        DesktopRoute393.requireRoute(serial)
                        phases.add("PF394_ANDROID_DESKTOP_NATIVE_AND_GUEST_ROUTE_READY")
                        DesktopRoute393.requireMatrix(serial)
                        phases.add("PF394_ANDROID_WINE_D3D11_FL11_0_16_PIXEL_MATRIX_COMPLETE_NO_GAME_CERTIFICATION")
                    }
                    if (zinkModule != null) {
                        ZinkModule389.requireCurrent(activity,zinkModule)
                        check(ZinkModule389.actualHardware(raw,routeSerial391)) { "Zink Adreno host/guest/fixed-sync evidence incomplete" }
                        phases.add("PF389_ANDROID_WINE_ZINK_ADRENO_SYNTHETIC_MATRIX_COMPLETE_NO_GAME_CERTIFICATION")
                    }
                }
            }
            if (imported != null) phases.add("PF318_ANDROID_LIBRARY_OUTPUT_OK bytes=" + LibraryOutput318.requireCapture(raw))
            phases.add("PF315_ANDROID_DATA_SYNC_IO_PROVEN")
            phases.add("PF311_ANDROID_SCRATCH_SYNC_IO_PROVEN")
            val finalDeadline = SystemClock.elapsedRealtime() + 360000L
            checkDeadline(finalDeadline)
            check(scratch.isFile && scratch.canonicalPath == scratch.absolutePath)
            java.io.RandomAccessFile(scratch, "r").use { FixedSessionEvidence315.requireFormattedScratch(it, scratchPin.bytes) }
            phases.add("PF311_ANDROID_DIRECT_SCRATCH_EXT4_OK")
            verifyFile(data, dataPin, finalDeadline)
            verifyFile(preparedData, dataPin, finalDeadline)
            verifyFile(boot, bootPin, finalDeadline)
            if(capsule416!=null)verifyFile(capsule416,checkNotNull(capsulePin416),finalDeadline)
            if(production425!=null)verifyFile(production425,checkNotNull(productionPin425),finalDeadline)
            if(keyboardCapsule436!=null)verifyFile(keyboardCapsule436,checkNotNull(keyboardPin436),finalDeadline)
            if(optimizedCapsule443!=null)verifyFile(optimizedCapsule443,checkNotNull(optimizedPin443),finalDeadline)
            if(privateCapsule438!=null)verifyFile(privateCapsule438,checkNotNull(privatePin438),finalDeadline)
            if(adaptiveCapsule435!=null)verifyFile(adaptiveCapsule435,checkNotNull(adaptivePin435),finalDeadline)
            if(experiment426!=null)verifyFile(experiment426,checkNotNull(experimentPin426),finalDeadline)
            verifyFile(source, activeSourcePin, finalDeadline)
            verifyReviewedInputs()
            if (accelerated353) {
                if(desktop393){
                    if(graphicsDiagnostic360)DesktopRoute393.requireRoute(serial)
                    else {
                        if(perf426!=null){DesktopGameRoute416.requireRoute(raw,serial);phases.add("PF426_ANDROID_FIXED_DESKTOP_ROUTE_OK_NO_GAME_CERTIFICATION")}
                        else if(screenMode416){
                            DesktopGameRoute416.requireRoute(raw,serial)
                            phases.add("PF416_ANDROID_SELECTED_GAME_DESKTOP_ROUTE_VERIFIED_NO_GAME_CERTIFICATION")
                        }else{
                            DesktopGameRoute395.requireRoute(raw,serial)
                            phases.add("PF395_ANDROID_SELECTED_GAME_DESKTOP_ROUTE_VERIFIED_NO_GAME_CERTIFICATION")
                        }
                    }
                } else LibraryVirgl353.requireRoute(routeSerial391)
                if(graphicsDiagnostic360)phases.add("PF391_ANDROID_STRUCTURED_GPU_ROUTE_EVIDENCE_OK")
                routeVerified353 = true
                phases.add("PF353_ANDROID_NATIVE_AND_GUEST_ROUTE_READY")
                if (fixture353) {
                    LibraryVirgl353.requireFixture(serial,checkNotNull(guestExit))
                    fixtureVerified353 = true
                    phases.add("PF353_ANDROID_FIXED_WINDOWS_D3D11_PRESENT_CLICK_OK")
                }
            }
            phases.add("PF315_ANDROID_GENERIC_PROCESS_OK " + label + " exit=" + guestExit)
            phases.add("PF316_ANDROID_PREPARED_SESSION_WINE_OK " + label + " exit=" + guestExit)
            if (imported != null) phases.add("PF317_ANDROID_LIBRARY_PROCESS_COMPLETE exit=" + guestExit)
            ok = true
        } catch (e: Exception) {
            stop421?.failure("MAIN",e)
            reason = e.message ?: e.javaClass.simpleName
            guard335?.let {
                val status335 = if (runCatching { it.verify() }.isSuccess) "stable" else "changed_or_missing"
                phases.add("PF335_ANDROID_DISK_PATHS_AT_FAILURE=" + status335)
            }
        } finally {
            child?.let { process ->
                if (process.isAlive) runCatching { process.destroyForcibly(); process.waitFor(5, TimeUnit.SECONDS) }
                if (!process.isAlive) release(process)
            }
            if (direct355 != null) {
                runCatching { direct355?.close() }
                directReader355?.join(1000)
                phases.add(direct355.diagnosticReport356())
            }
            screen416?.let{
                runCatching{it.close()}
                screenReader416?.join(5000)
                phases.add(it.summary())
                if(screenReader416?.isAlive==true)phases.add("PF416_ANDROID_LIVE_SCREEN_WORKER_CLEANUP_INCOMPLETE")
            }
            optimizedScreen443?.let{
                runCatching{it.close()}
                screenReader416?.join(5000)
                phases.add(it.summary())
                if(screenReader416?.isAlive==true)phases.add("PF443_ANDROID_OPTIMIZED_SCREEN_WORKER_CLEANUP_INCOMPLETE")
            }
            keyboardScreen436?.let{
                runCatching{it.close()}
                screenReader416?.join(5000)
                phases.add(it.summary())
                if(screenReader416?.isAlive==true)phases.add("PF436_ANDROID_KEYBOARD_SCREEN_WORKER_CLEANUP_INCOMPLETE")
            }
            adaptiveScreen435?.let{
                runCatching{it.close()}
                screenReader416?.join(5000)
                phases.add(it.summary())
                if(screenReader416?.isAlive==true)phases.add("PF435_ANDROID_ADAPTIVE_SCREEN_WORKER_CLEANUP_INCOMPLETE")
            }
            perfScreen426?.let{
                runCatching{it.close()}
                screenReader416?.join(5000)
                phases.add(it.summary())
                if(screenReader416?.isAlive==true)phases.add("PF426_ANDROID_FIXED_SCREEN_WORKER_CLEANUP_INCOMPLETE")
            }
            reader?.join(1000)
            LibraryLive328.detach(live)
            live?.let { phases.add(it.summary()) }
            if (child?.isAlive != true&&screenReader416?.isAlive!=true) workspace?.let {
                val removed = runCatching { it.deleteRecursively() }.getOrDefault(false)
                if(stop421!=null)workspaceRemoval421=if(removed||!it.exists())"REMOVED_OR_ABSENT" else "DELETE_FAILED"
                if (imported != null && !removed && it.exists())
                    phases.add("PF335_ANDROID_PRIVATE_WORKSPACE_CLEANUP_INCOMPLETE")
            }
        }
        stop421?.let{ledger->
            fun alive(t:Thread?)=if(t==null)"NOT_STARTED" else if(t.isAlive)"ALIVE" else "STOPPED"
            val childState=if(child==null)"NOT_STARTED" else if(child?.isAlive==true)"ALIVE" else "STOPPED"
            if(workspace!=null&&workspaceRemoval421=="NOT_CREATED")workspaceRemoval421="RETAINED"
            if(childState=="ALIVE"||screenReader416?.isAlive==true||directReader355?.isAlive==true||reader?.isAlive==true||workspaceRemoval421=="DELETE_FAILED"||workspaceRemoval421=="RETAINED")
                ledger.fault("CLEANUP","IncompleteTermination")
            phases.add("PF421_ANDROID_LIVE_TERMINATION_FACTS child="+childState+
                " screen_worker="+alive(screenReader416)+" direct_worker="+alive(directReader355)+
                " output_worker="+alive(reader)+" workspace="+workspaceRemoval421)
        }
        if((perf426!=null||adaptiveScreen435!=null||keyboardScreen436!=null||optimizedScreen443!=null)&&stop421?.snapshot()?.fault!=null){ok=false;reason="Fixed diagnostic cleanup or transport incomplete"}
        val rawLog = if (reader?.isAlive == true) "" else output.toString("UTF-8")
        val readback = if (imported != null && ok) LibraryFrame325.parse(rawLog) else null
        val snapshots = readback?.frames?.mapNotNull { frame ->
            runCatching {
                val bitmap = android.graphics.Bitmap.createBitmap(frame.argb(),128,72,android.graphics.Bitmap.Config.ARGB_8888)
                try {
                    val png = ByteArrayOutputStream()
                    check(bitmap.compress(android.graphics.Bitmap.CompressFormat.PNG,100,png))
                    val bytes = png.toByteArray()
                    check(bytes.size in 1..100000)
                    mapOf("sequence" to frame.sequence,"png" to bytes)
                } finally { bitmap.recycle() }
            }.getOrNull()
        } ?: emptyList()
        val ordinaryLog = if (imported == null) rawLog.takeLast(12000) else LibraryFrame325.report(rawLog,readback) + "\n\n" + LibraryX11324.report(rawLog, renderThreads) + "\n\n" + LibraryObservation323.report(rawLog, renderThreads) + "\n\n" + LibraryLaunch322.report(rawLog) + "\n\n" + LibraryGraphics320.report(rawLog) + "\n\n" + LibraryGraphics319.report(rawLog) + "\n\n" + LibraryOutput318.report(rawLog)
        val originalLog360 = if (accelerated353) LibraryVirgl353.report(rawLog,fixture353) + "\n\n" + ordinaryLog else ordinaryLog
        val log = if (graphicsDiagnostic360) (if(desktop393)DesktopCallbackEvidence394.report(rawLog)+"\n"+DesktopRoute393.report(rawLog)+"\n\n" else "")+GraphicsInventory360.report(rawLog,desktop393) + "\n\n" + originalLog360 else if(desktop393)DesktopCallbackEvidence394.report(rawLog)+"\n\n"+originalLog360 else originalLog360
        if (imported != null) return mapOf(
            "status" to if (ok) "library_session_complete" else "library_session_incomplete",
            "phases" to phases.joinToString("\n"), "reason" to reason, "log" to log,
            "exitCode" to (guestExit ?: -1), "controlsVerified" to false, "graphicsVerified" to false, "rootSnapshots" to snapshots) + (if (accelerated353)
                mapOf("acceleratedRouteReady" to routeVerified353,"fixedFixtureVerified" to fixtureVerified353)
                else emptyMap<String,Any>())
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
    fun requireSuccess(raw: String, expectedExit: Int?, dataBytes: Long? = null): Int {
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
        check(expectedExit == null || expectedExit == 0 || expectedExit == 23)
        val status = lines.filter { it.startsWith("PF315_GUEST_PROCESS_EXIT=") }.singleOrNull()
            ?: error("Missing or duplicate Windows process exit")
        val value = Regex("PF315_GUEST_PROCESS_EXIT=(0|[1-9][0-9]{0,2})").matchEntire(status)
            ?.groupValues?.get(1)?.toInt() ?: error("Invalid Windows process exit")
        check(value in 0..255 && (expectedExit == null || value == expectedExit)) { "Unexpected Windows process exit" }
        check(lines.indexOf("PF315_GUEST_EXEC_BEGIN") < lines.indexOf(status) && lines.indexOf(status) < lines.indexOf("PF315_GUEST_WINESERVER_DRAINED"))
        return value
    }
}

internal object LibraryOutput318 {
    private const val PREFIX = "PF318_APP_LOG: "
    private const val SIZE = "PF318_GUEST_LOG_BYTES="
    private fun lines(raw: String) = raw.replace("\r", "").lines()
    fun evidence(raw: String): String = lines(raw).filterNot { it.startsWith(PREFIX) || it.startsWith("PF325_APP_TRACE: ") || it.startsWith("PF325_GUEST_FRAME_") }.joinToString("\n")
    fun requireCapture(raw: String): Int {
        val lines = lines(raw)
        val marker = lines.filter { it.startsWith(SIZE) }.singleOrNull() ?: error("Missing or duplicate Wine output size")
        val count = marker.removePrefix(SIZE).toIntOrNull() ?: error("Invalid Wine output size")
        check(count in 0..8192 && marker == SIZE + count)
        val drain = lines.indexOf("PF315_GUEST_WINESERVER_DRAINED")
        val end = lines.indexOf("PF315_GUEST_SESSION_COMPLETE")
        val index = lines.indexOf(marker)
        check(drain >= 0 && drain < index && index < end)
        check(lines.withIndex().filter { it.value.startsWith(PREFIX) }.all { it.index > index && it.index < end })
        check(lines.any { it.startsWith(PREFIX) })
        return count
    }
    fun report(raw: String): String {
        val report = lines(raw).filter { it.startsWith(PREFIX) }.joinToString("\n") { it.removePrefix(PREFIX) }.take(8193)
        val size = lines(raw).filter { it.startsWith(SIZE) }.singleOrNull() ?: "Wine output capture incomplete"
        return "Wine diagnostic output (first 8192 bytes; terminal controls removed)\n$size\n" +
            (if (report.isBlank()) "(No printable output captured)" else report) +
            "\n\nGuest serial log (tail)\n" + evidence(raw).takeLast(12000)
    }
}

internal object LibraryGraphics319 {
    private const val BEGIN = "PF319_GUEST_GRAPHICS_PREFLIGHT_BEGIN"
    private const val REQUESTED = "PF319_GUEST_SOFTPIPE_REQUESTED"
    private const val EXEC = "PF315_GUEST_EXEC_BEGIN"
    private val sonames = listOf("libEGL.so.1", "libGL.so.1", "libGLX.so.0")

    // Reports trusted configuration evidence only, never a claim of actual gameplay/graphics.
    fun report(raw: String): String {
        val lines = LibraryOutput318.evidence(raw).lines()
        val begin = lines.indexOf(BEGIN)
        val requested = lines.indexOf(REQUESTED)
        val exec = lines.indexOf(EXEC)
        val header = "Guest graphics preflight (configuration only; Android rendering not verified)"
        if (begin < 0 || requested <= begin || exec <= requested ||
            lines.count { it == BEGIN } != 1 || lines.count { it == REQUESTED } != 1 ||
            lines.count { it == EXEC } != 1) return header + "\nPF319_ANDROID_GRAPHICS_PREFLIGHT_UNVERIFIED"
        val region = lines.subList(begin + 1, requested)
        val entries = sonames.map { name ->
            val key = "PF319_GUEST_SONAME=$name "
            val found = region.filter { it == key + "present" || it == key + "missing-from-cache" }
            if (region.count { it.startsWith(key) } != 1 || found.size != 1)
                return header + "\nPF319_ANDROID_GRAPHICS_PREFLIGHT_UNVERIFIED"
            found.single()
        }
        return header + "\nPF319_ANDROID_SOFTPIPE_REQUEST_REPORTED\n" + entries.joinToString("\n")
    }
}

internal object LibraryGraphics320 {
    private const val STAGED = "PF320_GUEST_SUPPLEMENT_STAGED"
    private const val CACHE = "PF320_GUEST_LIBRARY_CACHE_REBUILT"
    private const val EGL = "PF320_GUEST_EGL_INITIALIZE_OK"
    private const val EXEC = "PF315_GUEST_EXEC_BEGIN"
    private val versionPattern = Regex("PF320_GUEST_EGL_VERSION=[0-9]+\\.[0-9]+ vendor=[ -~]{1,96}")
    fun report(raw: String): String {
        val header = "Guest EGL supplement (Vulkan/game rendering on Android not verified)"
        val lines = LibraryOutput318.evidence(raw).lines()
        val ordered = listOf(STAGED, CACHE, EGL, EXEC)
        if (ordered.any { item -> lines.count { it == item } != 1 })
            return header + "\nPF320_ANDROID_EGL_PREFLIGHT_UNVERIFIED"
        val indices = ordered.map { lines.indexOf(it) }
        if (indices != indices.sorted() || indices.distinct().size != indices.size)
            return header + "\nPF320_ANDROID_EGL_PREFLIGHT_UNVERIFIED"
        val versions = lines.subList(indices[1] + 1, indices[2]).filter { versionPattern.matches(it) }
        if (versions.size != 1)
            return header + "\nPF320_ANDROID_EGL_PREFLIGHT_UNVERIFIED"
        return header + "\nPF320_ANDROID_GUEST_EGL_INITIALIZED_REPORTED\n" + versions.single()
    }
}

internal object LibraryCpu321 {
    fun model(imported: Boolean): String = if (imported) "Nehalem,-vmx" else "max"
}

internal object LibraryLaunch322 {
    private const val PROFILE = "PF322_GUEST_LAUNCH_PROFILE="
    private const val START = "PF315_GUEST_EXEC_BEGIN"
    private const val EXIT = "PF315_GUEST_PROCESS_EXIT="
    private const val DRAIN = "PF315_GUEST_WINESERVER_DRAINED"
    private const val FAULT_BEGIN = "PF322_GUEST_SIGSEGV_DIAGNOSTIC_BEGIN"
    private const val FAULT_END = "PF322_GUEST_SIGSEGV_DIAGNOSTIC_END"
    private const val FAULT = "PF322_GUEST_KERNEL_FAULT: "
    fun report(raw: String): String {
        val header = "Guest launch profile (request only; Android game rendering not verified)"
        val lines = LibraryOutput318.evidence(raw).lines()
        val profiles = lines.filter { it.startsWith(PROFILE) }
        val exits = lines.filter { it.startsWith(EXIT) }
        val profile = profiles.singleOrNull()
        val exit = exits.singleOrNull()
        if (profile == null || exit == null || lines.count { it == START } != 1 ||
            profile !in listOf(PROFILE + "generic", PROFILE + "godot-gl-compatibility") ||
            !(lines.indexOf(START) < lines.indexOf(profile) && lines.indexOf(profile) < lines.indexOf(exit))) {
            return header + "\nPF322_ANDROID_LAUNCH_PROFILE_UNVERIFIED"
        }
        val report = mutableListOf(header, "PF322_ANDROID_GUEST_LAUNCH_PROFILE_REPORTED=" + profile.removePrefix(PROFILE))
        if (exit == EXIT + "139") {
            val a = lines.indexOf(FAULT_BEGIN)
            val b = lines.indexOf(FAULT_END)
            val drain = lines.indexOf(DRAIN)
            if (lines.count { it == DRAIN } == 1 && lines.count { it == FAULT_BEGIN } == 1 &&
                lines.count { it == FAULT_END } == 1 && lines.indexOf(exit) < drain && drain < a && a < b) {
                val faults = lines.subList(a + 1, b).filter { it.startsWith(FAULT) }
                report.add("PF322_ANDROID_GUEST_SIGSEGV_DIAGNOSTIC_REPORTED")
                if (faults.isEmpty()) report.add("(No matching guest kernel fault lines reported.)")
                else report.addAll(faults.takeLast(10).map { it.take(270) })
            } else report.add("PF322_ANDROID_GUEST_SIGSEGV_DIAGNOSTIC_UNVERIFIED")
        }
        return report.joinToString("\n")
    }
}

internal object LibraryObservation323 {
    private const val PROFILE = "PF322_GUEST_LAUNCH_PROFILE="
    private const val SAMPLE = "PF323_GUEST_OBSERVATION="
    private const val DONE = "PF323_GUEST_OBSERVATION_COMPLETE"
    private const val START = "PF315_GUEST_EXEC_BEGIN"
    private const val EXIT = "PF315_GUEST_PROCESS_EXIT="
    private val observation = Regex("""PF323_GUEST_OBSERVATION=(\d+) uptime=(\d+(?:\.\d+)?) guest_busy_ticks=(\d+) x11_root_children=(\d+|unavailable) x11_root_hash=([0-9a-f]{64}|unavailable)""")
    fun report(raw: String, renderThreads: Int = 2): String {
        require(renderThreads == 2 || renderThreads == 4)
        val POLICY = "PF323_GUEST_GODOT_CLIENT_POLICY=llvmpipe,threads=$renderThreads,resolution=640x360,audio=Dummy"
        val header = "Guest observation (guest-wide CPU counters and optional X11 root fingerprint only; Android game frames not verified)"
        val lines = LibraryOutput318.evidence(raw).lines()
        val profile = lines.filter { it.startsWith(PROFILE) }.singleOrNull()
        val exit = lines.filter { it.startsWith(EXIT) }.singleOrNull()
        val policies = lines.filter { it.startsWith("PF323_GUEST_GODOT_CLIENT_POLICY=") }
        val samples = lines.filter { it.startsWith(SAMPLE) }
        if (profile == PROFILE + "generic" && exit != null && lines.count { it == START } == 1 &&
            lines.indexOf(START) < lines.indexOf(profile) && lines.indexOf(profile) < lines.indexOf(exit) &&
            policies.isEmpty() && samples.isEmpty() && DONE !in lines) {
            return header + "\nPF323_ANDROID_GENERIC_POLICY_UNCHANGED_REPORTED"
        }
        val unverified = header + "\nPF323_ANDROID_OBSERVATION_UNVERIFIED"
        if (profile != PROFILE + "godot-gl-compatibility" || exit == null || policies != listOf(POLICY) ||
            lines.count { it == START } != 1 || lines.count { it == DONE } != 1 || samples.size !in 1..120) return unverified
        val begin = lines.indexOf(POLICY)
        val end = lines.indexOf(DONE)
        if (!(lines.indexOf(START) < lines.indexOf(profile) && lines.indexOf(profile) < begin &&
            begin < end && end < lines.indexOf(exit))) return unverified
        if (lines.subList(begin + 1, end).filter { it.startsWith(SAMPLE) } != samples) return unverified
        val matches = samples.map { observation.matchEntire(it) ?: return unverified }
        val uptimes = matches.map { it.groupValues[2].toDoubleOrNull()?.takeIf { x -> x.isFinite() } ?: return unverified }
        val busy = matches.map { it.groupValues[3].toLongOrNull() ?: return unverified }
        if (matches.map { it.groupValues[1].toIntOrNull() } != matches.indices.toList() ||
            uptimes.zipWithNext().any { (a,b) -> b < a } || busy.zipWithNext().any { (a,b) -> b < a }) return unverified
        val hashes = matches.map { it.groupValues[5] }.filter { it != "unavailable" }
        val windows = matches.map { it.groupValues[4] }.filter { it != "unavailable" }
        return listOf(header,
            "PF323_ANDROID_GODOT_CLIENT_POLICY_REPORTED=llvmpipe,threads=$renderThreads,resolution=640x360,audio=Dummy",
            "PF323_ANDROID_GUEST_OBSERVATIONS_REPORTED=" + samples.size,
            "PF323_ANDROID_GUEST_BUSY_TICK_DELTA=" + (busy.last() - busy.first()),
            "PF323_ANDROID_X11_ROOT_HASH_SAMPLES=" + hashes.size + " distinct=" + hashes.distinct().size,
            "PF323_ANDROID_X11_ROOT_WINDOW_COUNT_SAMPLES=" + windows.size,
            "First/last observations:").plus(samples.take(1)).plus(samples.takeLast(1).filter { it != samples.first() }).joinToString("\n")
    }
}

internal object LibraryX11324 {
    private const val PREFIX = "PF324_GUEST_X11_OBSERVATION="
    private const val STAGED = "PF324_GUEST_X11_PROBE_STAGED"
    private const val START = "PF315_GUEST_EXEC_BEGIN"
    private const val PROFILE = "PF322_GUEST_LAUNCH_PROFILE="
    private const val DONE = "PF323_GUEST_OBSERVATION_COMPLETE"
    private const val EXIT = "PF315_GUEST_PROCESS_EXIT="
    private val ok = Regex("""PF324_GUEST_X11_OBSERVATION=(\d+) x11=ok root=(\d+)x(\d+) children=(\d+) scanned=(\d+) mapped=(\d+) samples=576 fnv64=([a-f0-9]{16}) green=(\d+) red=(\d+) comm_matches=(\d+) comm_ticks=(\d+) tck=(\d+)""")
    private val unavailable = Regex("""PF324_GUEST_X11_OBSERVATION=(\d+) x11=unavailable comm_matches=(\d+) comm_ticks=(\d+) tck=(\d+)""")
    private val failed = Regex("""PF324_GUEST_X11_OBSERVATION=(\d+) x11=probe-failed""")
    private val prior = Regex("""PF323_GUEST_OBSERVATION=(\d+) .*""")
    private data class Reading(val index: Int, val line: String, val hash: String?, val mapped: Int, val matches: Int?, val ticks: Long?, val tck: Long?)
    private fun parse(line: String): Reading? {
        val m = ok.matchEntire(line)
        if (m != null) {
            val g = m.groupValues
            val idx = g[1].toIntOrNull() ?: return null
            val w = g[2].toIntOrNull() ?: return null
            val h = g[3].toIntOrNull() ?: return null
            val children = g[4].toIntOrNull() ?: return null
            val scanned = g[5].toIntOrNull() ?: return null
            val mapped = g[6].toIntOrNull() ?: return null
            val green = g[8].toIntOrNull() ?: return null
            val red = g[9].toIntOrNull() ?: return null
            val matches = g[10].toIntOrNull() ?: return null
            val ticks = g[11].toLongOrNull() ?: return null
            val tck = g[12].toLongOrNull() ?: return null
            if (w !in 1..4096 || h !in 1..4096 || w.toLong()*h > 4194304 ||
                scanned !in 0..minOf(children,256) || mapped !in 0..scanned ||
                green !in 0..576 || red !in 0..576 || green+red > 576 || tck <= 0) return null
            return Reading(idx,line,g[7],mapped,matches,ticks,tck)
        }
        val u = unavailable.matchEntire(line)
        if (u != null) {
            val g = u.groupValues
            return Reading(g[1].toIntOrNull() ?: return null,line,null,0,
                g[2].toIntOrNull() ?: return null,g[3].toLongOrNull() ?: return null,g[4].toLongOrNull() ?: return null)
        }
        val bad = failed.matchEntire(line) ?: return null
        return Reading(bad.groupValues[1].toIntOrNull() ?: return null,line,null,0,null,null,null)
    }
    fun report(raw: String, renderThreads: Int = 2): String {
        require(renderThreads == 2 || renderThreads == 4)
        val POLICY = "PF323_GUEST_GODOT_CLIENT_POLICY=llvmpipe,threads=$renderThreads,resolution=640x360,audio=Dummy"
        val header = "Guest X11 root samples and comm-matched process counters (not game FPS, not Android display)"
        val invalid = header + "\nPF324_ANDROID_X11_OBSERVATION_UNVERIFIED"
        val lines = LibraryOutput318.evidence(raw).lines()
        val profile = lines.filter { it.startsWith(PROFILE) }.singleOrNull() ?: return invalid
        val exit = lines.filter { it.startsWith(EXIT) }.singleOrNull() ?: return invalid
        val start = lines.indexOf(START)
        val end = lines.indexOf(exit)
        val samples = lines.filter { it.startsWith(PREFIX) }
        if (lines.count { it == START } != 1 || lines.count { it == STAGED } != 1 ||
            !(lines.indexOf(STAGED)<start && start<lines.indexOf(profile) && lines.indexOf(profile)<end)) return invalid
        if (profile == PROFILE+"generic" && samples.isEmpty()) return header+"\nPF324_ANDROID_GENERIC_NO_X11_OBSERVATION_REPORTED"
        val begin = lines.indexOf(POLICY)
        val done = lines.indexOf(DONE)
        if (profile != PROFILE+"godot-gl-compatibility" || lines.filter { it.startsWith("PF323_GUEST_GODOT_CLIENT_POLICY=") } != listOf(POLICY) ||
            lines.count { it == DONE } != 1 || !(lines.indexOf(profile)<begin && begin<done && done<end) ||
            samples.size !in 1..120 || lines.subList(begin+1,done).filter { it.startsWith(PREFIX) } != samples) return invalid
        val readings = samples.map { parse(it) ?: return invalid }
        val baseline = lines.filter { it.startsWith("PF323_GUEST_OBSERVATION=") }.map {
            prior.matchEntire(it)?.groupValues?.get(1)?.toIntOrNull() ?: return invalid
        }
        if (readings.map { it.index } != readings.indices.toList() || baseline != readings.indices.toList()) return invalid
        val valid = readings.filter { it.hash != null }
        val hashes = valid.mapNotNull { it.hash }
        val mapped = valid.filter { it.mapped>0 }
        val process = readings.filter { (it.matches ?: 0)>0 && it.ticks != null && (it.tck ?: 0)>0 }
        val transition = valid.zipWithNext().lastOrNull { (a,b) -> a.hash!=b.hash }
        val summary = mutableListOf(header,
            "PF324_ANDROID_X11_OBSERVATIONS_REPORTED="+readings.size,
            "PF324_ANDROID_X11_VALID_ROOT_SAMPLES="+valid.size,
            "PF324_ANDROID_X11_MAPPED_WINDOW_SAMPLES="+mapped.size+" max="+(valid.maxOfOrNull { it.mapped } ?: 0),
            "PF324_ANDROID_X11_ROOT_DISTINCT_FINGERPRINTS="+hashes.distinct().size,
            "PF324_ANDROID_X11_ROOT_SAMPLE_TRANSITIONS="+hashes.zipWithNext().count { (a,b) -> a!=b },
            "PF324_ANDROID_COMM_MATCHED_PROCESS_SAMPLES="+process.size)
        if (process.isNotEmpty()) {
            val last=process.last()
            summary.add("PF324_ANDROID_COMM_LAST_MATCHED_TICKS="+last.ticks+" tck="+last.tck+" matches="+last.matches)
        }
        summary.add("First, first mapped, last root transition and last observations (where available):")
        val chosen = listOfNotNull(readings.firstOrNull(),mapped.firstOrNull(),transition?.first,transition?.second,readings.lastOrNull()).distinctBy { it.index }.sortedBy { it.index }
        summary.addAll(chosen.map { it.line })
        return summary.joinToString("\n")
    }
}

// Selected launch request; real Android performance must be measured separately.
internal object LibraryAccel331 {
    fun mode(imported: Boolean): String = if (imported) "tcg,thread=multi" else "tcg,thread=single"
}

// A per-launch choice only; fixed diagnostics and ordinary library launch remain unchanged.
internal object LibraryRender334 {
    fun threads(imported: Boolean, worker4: Boolean): Int {
        require(imported || !worker4)
        return if (worker4) 4 else 2
    }
}

// Snapshot the directory entry, not the mutable sectors. A disk pathname must
// continue resolving to the original regular, single-link, app-owned inode.
internal object LibraryDiskIdentity335 {
    data class Identity(val device: Long, val inode: Long, val bytes: Long,
        val regular: Boolean, val links: Long, val uid: Int)
    fun storageRoot(imported: Boolean, cache: File, privateRoot: File): File =
        if (imported) privateRoot else cache
    fun acceptable(value: Identity, bytes: Long, uid: Int): Boolean =
        value.regular && value.bytes == bytes && bytes > 0 &&
            value.links == 1L && value.uid == uid
    fun unchanged(expected: Identity, actual: Identity?, uid: Int): Boolean =
        actual != null && acceptable(expected, expected.bytes, uid) &&
            acceptable(actual, expected.bytes, uid) && expected == actual
}
internal class LibraryDiskGuard335(entries: List<Triple<String, File, Long>>) {
    private val uid = Os.getuid()
    private data class Pin(val label: String, val file: File, val identity: LibraryDiskIdentity335.Identity)
    private fun stat(file: File): LibraryDiskIdentity335.Identity? = runCatching {
        check(file.canonicalFile == file.absoluteFile)
        val s = Os.lstat(file.absolutePath)
        LibraryDiskIdentity335.Identity(s.st_dev, s.st_ino, s.st_size,
            OsConstants.S_ISREG(s.st_mode), s.st_nlink, s.st_uid)
    }.getOrNull()
    private val pins = entries.map { (label, file, bytes) ->
        val value = checkNotNull(stat(file)) { "PF335 disk path missing: " + label }
        check(LibraryDiskIdentity335.acceptable(value, bytes, uid)) { "PF335 disk path invalid: " + label }
        Pin(label, file, value)
    }
    init {
        check(pins.size == 3 && pins.map { it.identity.device to it.identity.inode }.distinct().size == 3)
    }
    fun verify() {
        for (pin in pins) {
            check(LibraryDiskIdentity335.unchanged(pin.identity, stat(pin.file), uid)) {
                "PF335 disk path identity changed or missing: " + pin.label
            }
        }
    }
}

// New root is separately pinned, never accepted by the fixed PF170 diagnostics.
internal object LibraryRoot338 {
    const val compressedBytes = 1453638791L
    const val compressedSha = "c5e08f22b496dc99a0f1f978726eb4f4f4450763cc15609ae123b0b0978ca310"
    const val rawSha = "c61c431ac58d4a821e16e5a50e148a1c3c814fad501ddf24ebe5b19bfa6e7e64"
    fun identity(bytes: Long, sha: String): String? = when {
        bytes == 1453540373L && sha == "2e080b53d4af88a96215221e9a987735730ae9dbc558cb6df6432252bc36fa85" -> "legacy"
        bytes == compressedBytes && sha == compressedSha -> "reconstructed"
        else -> null
    }
    fun requireProfile(imported: Boolean, worker4: Boolean, newRoot: Boolean): Boolean {
        require(!newRoot || (imported && worker4))
        return newRoot
    }
}
