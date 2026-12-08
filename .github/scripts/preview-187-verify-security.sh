python3 - <<'PY'
from pathlib import Path
p = Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt").read_text()
assert 'SECURITY_REVIEW' in p
audit = p.split("private fun auditRuntime(): Map<String, Any> {",1)[1].split("private fun testPinnedX86Guest()",1)[0]
assert all(t in audit for t in ("RuntimeAuditEvidence.classify", "declaredTargetContentMatches", "declaredTargetUnverified", "undeclaredInspected", "uninspected"))
assert all(t not in audit for t in ("ProcessBuilder", "Runtime.getRuntime", "deleteRecursively", "setExecutable", "outputStream"))
readiness = p.split("private fun box64ReadinessReport(): List<String> {",1)[1].split("private fun auditRuntime()",1)[0]
assert all(t in readiness for t in ("_SC_PAGESIZE", "27513208L", "PLAYFORGE_BOX64_READINESS_METADATA_OK", "bb387c6e202df10b33ecd5518652c59e774b4b7cf9ed7163515b6e6f3e4b0f2d"))
assert all(t not in readiness for t in ("ProcessBuilder", "Runtime.getRuntime", "System.loadLibrary", "Os.chmod", "setExecutable", "outputStream"))
assert 'lines.addAll(box64ReadinessReport())' in p
handler = p.split(".setMethodCallHandler { call, result ->", 1)[1]
assert handler.index("SECURITY_HOLD_ENTRY") < handler.index('if (call.method in setOf(')
allowed = handler.split("val permitted = setOf(", 1)[1].split(")", 1)[0]
import re
expected = {"testVulkanSurface", "testNativeDisplay144", "getDeviceInfo", "auditRuntime", "reviewWineLibraries", "auditWineIntegration", "importLinuxGuestReview", "verifyLinuxGuestReview", "stageLinuxGuestReview", "auditLinuxGuestReadiness", "testFixedLinuxGuestBoot", "importVmWineReview", "testFixedVmWineBoot", "importVmGuiReview", "testFixedVmGuiBoot", "importVmFrameReview", "testFixedVmFrameBoot", "importVmSequenceReview", "testFixedVmSequenceBoot", "testFixedVmLiveBoot", "pollFixedVmLiveFrame", "cancelFixedVmLiveBoot", "importVmPointerReview", "testFixedVmPointerBoot", "importVmTouchReview", "testFixedVmTouchBoot", "sendFixedVmTouchTap", "importVmPacedReview", "testFixedVmPacedBoot", "ackFixedVmPacedFrame", "sendFixedVmSpace", "openWine11CandidateDownload", "importWine11Candidate", "importWine11Supplement", "verifyWine11Candidate", "stageWine11Candidate", "reviewWine11Nested", "auditWine11Links", "auditWine11Combined", "stageWine11InertLayout", "testPinnedBox64Version", "testPinnedPRootVersion", "testPinnedDebianProbe", "testPinnedX86Guest", "testWine11VersionBridge", "testWine11HeadlessPrefix", "auditWine11PrefixMemory", "auditWine11GuestMemory", "testNativeWineServerVersion", "testNativeWineLoaderVersion", "importNativePrefixData", "verifyNativePrefixData", "stageNativePrefixData", "auditNativePrefixReadiness", "testQemuTciVersion", "testQemuTciArithmetic", "testQemuTciModes", "testFixedQemuDiskSnapshot", "testFixedLinuxDiskBoot"}
expected.update({"importWineRaw170", "testWineRaw170", "testWineGui174", "testWineGui178", "testWineGui180Live", "testWineGui181Live", "testWineGui182Trace", "testWineGui183IoTrace", "testWineGui184Fragment", "testWineGui185Input", "testWineExternal187", "sendWineGui185FixedClick", "pollWineGui180Live", "cancelWineGui180Live"})
assert set(re.findall(r'"([^"]+)"', allowed)) == expected
assert 'if (call.method !in permitted)' in handler
assert handler.index('if (call.method !in permitted)') < handler.index('if (call.method == "testNativeDisplay144")')
probe = Path("android/app/src/main/kotlin/com/playforge/playforge/NativeDisplayProbeActivity.kt").read_text()
assert all(t in probe for t in ("preferredDisplayModeId", "Choreographer", "FrameMetrics", "THERMAL_STATUS_SEVERE", "removeFrameCallback", "removeOnFrameMetricsAvailableListener", "15_000L", "10_000_000_000L", "No physical presentation"))
assert all(t not in probe for t in ("ProcessBuilder", "Runtime.getRuntime", "java.io.File", "java.net", "System.loadLibrary", "Os.chmod"))
assert handler.index('if (call.method !in permitted)') < handler.index('if (call.method == "testVulkanSurface")')
source = Path("android/app/src/main/cpp/vulkan_surface_probe.c").read_text()
assert all(t in source for t in ("vkCreateAndroidSurfaceKHR", "vkCreateSwapchainKHR", "vkCmdClearColorImage", "vkQueuePresentKHR", "VK_PRESENT_MODE_FIFO_KHR", "10000000000ULL", "ANativeWindow_release", "VK_PRESENT_MODE_MAILBOX_KHR", "vkGetPhysicalDeviceSurfacePresentModesKHR", "VkFence fences[2]", "bins[66]", "slot=(slot+1)%slots", "PF_PERIOD_NS", "60000000000ULL", "CLOCK_MONOTONIC,TIMER_ABSTIME", "PF_TIMING_ID_LIMIT", "vkGetPastPresentationTimingGOOGLE", "actualPresentTime", "collect_detailed_timing", "get(dev,swap,&available,NULL)", "profile==5", "200000000ULL"))
assert all(t not in source for t in ("system(", "execve(", "dlopen(", "fopen(", "socket("))
updater = Path("android/app/src/main/kotlin/com/playforge/playforge/UpdateCenterActivity.kt").read_text()
policy = Path("android/app/src/main/kotlin/com/playforge/playforge/ApprovedUpdatePolicy.kt").read_text()
assert all(t in updater for t in ("ApprovedUpdates.verify(this, apk, u)", "GET_SIGNING_CERTIFICATES", "archive.packageName == context.packageName", "archive.longVersionCode == u.version", "SHA256 mismatch", "ACTION_MANAGE_UNKNOWN_APP_SOURCES", "FLAG_GRANT_READ_URI_PERMISSION", "FileProvider.getUriForFile", "instanceFollowRedirects = false", "cancel.set(true)"))
assert all(t not in updater for t in ("ProcessBuilder", "Runtime.getRuntime", "System.loadLibrary", "Authorization", "setExecutable(", "Os.chmod"))
assert all(t in updater for t in ("WindowCompat.setDecorFitsSystemWindows", "ViewCompat.setOnApplyWindowInsetsListener", "WindowInsetsCompat.Type.systemBars()", "WindowInsetsCompat.Type.displayCutout()", "ViewCompat.requestApplyInsets(scroll)", "layout.addView(heading)", "layout.addView(installed)", "layout.addView(checkButton)"))
assert "ApprovedChannelUnavailable" in updater and "return@work" in updater
assert all(t in p for t in ("updateCheckInFlight", "ApprovedUpdatePolicy.shouldRecheck(lastUpdateCheck, now)", "promptedUpdateVersion"))
assert "c.useCaches = false" in updater and "RECHECK_INTERVAL_MS = 60000L" in policy
assert "validManifest(v, update.bytes, update.sha, update.name)" in updater
assert "ApprovedUpdatePolicy.averageBytesPerSecond(total, elapsed)" in updater and "TRANSFER_LIMIT_MS = 1800000L" in policy
assert "version > current" in policy and "6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477" in policy
guest = p.split("private val linuxGuestReviewSha =",1)[1].split("private val nativePrefixDataSha =",1)[0]
assert '435bbf3e05d5d7f48a38b0e7bfb084816d5679afbd67f718d7d039ce828792a9' in guest
assert '15353818L' in guest and 'PLAYFORGE_ANDROID_LINUX_GUEST_ARCHIVE_OK' in guest
assert 'candidateComponentHash(it, linuxGuestReviewBytes)' in guest
assert 'check(total <= linuxGuestReviewBytes)' in guest and 'verifyLinuxGuestReview(temp)' in guest
assert all(token not in guest for token in ("ProcessBuilder", "Runtime.getRuntime", "setExecutable(", "Os.chmod", "createSymbolicLink", "extractTo", "runWine11Diagnostic("))
assert 'PLAYFORGE_ANDROID_LINUX_GUEST_STAGE_OK' in guest
assert 'verifyLinuxGuestStage(tmp)' in guest and 'verifyLinuxGuestStage(dest)' in guest
assert 'check(!file.canExecute())' in guest and '67108864L' in guest
assert 'tmp.renameTo(dest)' in guest and 'verifyLinuxGuestReview(archive)' in guest
readiness_guest = p.split("private fun auditLinuxGuestReadiness(): String {",1)[1].split("private val nativePrefixDataSha",1)[0]
assert 'verifyLinuxGuestReview(archive)' in readiness_guest and 'verifyLinuxGuestStage(root)' in readiness_guest
assert '15731354L' in readiness_guest and 'HdrS' in readiness_guest and '0x236' in readiness_guest
assert 'Build.VERSION.SDK_INT >= 34' in readiness_guest
assert '67391712L' in readiness_guest and 'c1d3477fb5e095aba0c8717e9c16084a7867f534805ded4af4604323a9e1ac26' in readiness_guest
assert 'PLAYFORGE_ANDROID_LINUX_GUEST_INPUTS_OK' in readiness_guest and 'Boot authorization: NOT GRANTED' in readiness_guest
assert all(token not in readiness_guest for token in ("ProcessBuilder", "Runtime.getRuntime", "mkdir(", "outputStream(", "delete(", "setExecutable(", "Os.chmod"))
linux_disk = p.split("private fun testFixedLinuxDiskBoot(largeDisk: Boolean = false): String {",1)[1].split("// Fixed internal disk image",1)[0]
assert linux_disk.count('ProcessBuilder(') == 1 and 'auditLinuxGuestReadiness()' in linux_disk
assert 'libplayforge_qemu_fixed_sync.so' in linux_disk and '67450688L' in linux_disk
assert '1af28d8f9c3ab2916b9ddbab6a505cc3f600c6a02ab658ba13e3cd93627467f7' in linux_disk
assert linux_disk.index('candidateComponentHash(it, 67450688L)') < linux_disk.index('ProcessBuilder(')
assert 'env["PLAYFORGE_FIXED_SYNC_IO"] = "1"' in linux_disk and p.count('PLAYFORGE_FIXED_SYNC_IO"] = "1"') == 2
assert p.count('libplayforge_qemu_fixed_sync.so') == 5
assert 'PLAYFORGE_FIXED_SYNC_IO_ACTIVE' in linux_disk and 'PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED' in linux_disk
assert 'if (largeDisk) env["PLAYFORGE_LARGE_DISK_PATH"] = disk.absolutePath' in linux_disk and '8589934592L' in linux_disk and 'diskHash() == expectedPin' in linux_disk
assert 'PLAYFORGE_LARGE_BASE_SYNC_IO_ACTIVE' in linux_disk and p.count('libplayforge_qemu_large_sync.so') == 2
assert '5398e7246f7c5207e88b3c34f9135da3def8f8dda61dede8682af0814d419bb7' in linux_disk and linux_disk.index('candidateComponentHash(it, 67451840L)') < linux_disk.index('ProcessBuilder(')
assert 'PLAYFORGE_ANDROID_LARGE_RAW_DISK_OK' in linux_disk and 'diskResultVerified' in linux_disk and 'qemu-large-disk-after.sha256' in linux_disk
assert '"-m", "512"' in linux_disk and '180000L' in linux_disk
assert '"-nic", "none", "-no-reboot"' in linux_disk and 'format=raw,if=ide,snapshot=on' in linux_disk
assert '"-kernel", File(root, "guest/bzImage").absolutePath' in linux_disk and '"-initrd", ramdisk.absolutePath' in linux_disk
assert 'ramBytes in 1L..8388608L' in linux_disk and 'actual == expected' in linux_disk
assert 'PLAYFORGE_LINUX_DISK_WRITE_READBACK_OK' in linux_disk and 'verifyLinuxGuestStage(root)' in linux_disk
assert 'env.clear()' in linux_disk and 'THERMAL_STATUS_SEVERE' in linux_disk and 'linuxBootForeground && linuxBootProcess == null' in linux_disk
assert 'exit == 0' in linux_disk and 'unchanged' in linux_disk and '262144' in linux_disk
assert all(x not in linux_disk for x in ('setExecutable(', 'Os.chmod', '"-netdev"', '"-hda"', 'runWine11Diagnostic('))
linux_dispatch = handler.split('if (call.method == "testFixedLinuxDiskBoot")',1)[1].split('if (call.method == "testFixedQemuDiskSnapshot")',1)[0]
assert 'AlertDialog.Builder(this)' in linux_dispatch and linux_dispatch.index('setPositiveButton') < linux_dispatch.index('testFixedLinuxDiskBoot()')
assert linux_dispatch.index('setNeutralButton') < linux_dispatch.index('testFixedLinuxDiskBoot(true)')
assert "'testFixedLinuxDiskBoot'" in Path("lib/features/runtime/presentation/runtime_tools_screen.dart").read_text()
raw_import = p.split("private fun importWineRaw170(",1)[1].split("private fun testWineRaw170(",1)[0]
assert 'ProcessBuilder(' not in raw_import and 'raw170CompressedSha' in raw_import
raw_boot = p.split("private fun testWineRaw170(gui: Boolean = false, sequence: Boolean = false, live: Wine11Live180Session? = null, onFrame: (ByteArray) -> Unit = {}): String {",1)[1].split("override fun onActivityResult",1)[0]
assert raw_boot.count('ProcessBuilder(')==1 and 'verifyRaw170Source(source)' in raw_boot
assert 'tcg,thread=single' in raw_boot and 'else "pc,accel=tcg"' in raw_boot
assert all(t in raw_boot for t in ('8589934592L','raw170DiskSha','persisted.digest()','libplayforge_qemu_large_sync.so','PLAYFORGE_LARGE_DISK_PATH','"-nic", "none"','"-m", "3072"','5368709120L','STEP: host resource preflight','env.clear()','PLAYFORGE_ANDROID_WINE11_RAW_OK','PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED'))
assert 'snapshot=on' not in raw_boot and 'setExecutable(' not in raw_boot
raw_dispatch = handler.split('if (call.method == "testWineRaw170" || call.method == "testWineGui174" || call.method == "testWineGui178" || call.method == "testWineGui180Live" || call.method == "testWineGui181Live" || call.method == "testWineGui182Trace" || call.method == "testWineGui183IoTrace" || call.method == "testWineGui184Fragment" || call.method == "testWineGui185Input" || call.method == "testWineExternal187")',1)[1].split('if (call.method == "testFixedLinuxDiskBoot")',1)[0]
assert raw_dispatch.index('setPositiveButton') < raw_dispatch.index('testWineRaw170(gui, sequence, session)')
assert 'wineRaw170Request -> importWineRaw170(uri)' in p
assert all(t in raw_boot for t in ('1590264L','a0fead98adc18ac9535896f7fb244f6030b1567ddb326d1476bc1bb69c9b03a9','decodeGui174Frame','921615','65536','PLAYFORGE_ANDROID_WINE11_GUI_FRAME_OK','PLAYFORGE_ANDROID_WINE11_GUI_OK'))
assert 'guiSequencePng' in raw_dispatch and 'PLAYFORGE_ANDROID_WINE11_GUI_SEQUENCE_OK' in raw_boot and '1655369L' in raw_boot and '37bc7b8a90babc9b0aed2ad97f6074f5d67ed1407953817339ad47e66ffa8542' in raw_boot
assert 'PLAYFORGE_ANDROID_WINE11_LIVE_NATIVE_OK' in raw_boot and 'live?.accept(buf, n)' in raw_boot
assert 'live.matches(decoded)' in raw_boot and 'live?.cancelled != true' in raw_boot
assert all(t in raw_boot for t in ('1655384L','2fdeac362771a9b8b838dd020bfe74eb1a860bbee52bae67ec7c37332f9da2e4','wine11-181-gui-bootstrap.bin','pendingBytes + png.size <= 8 * 400000','frameCount == 8 || frameCount == 60','0 until frameCount','hashes.toSet().size == frameCount'))
live_poll=handler.split('if (call.method == "pollWineGui180Live")',1)[1].split('if (call.method == "cancelWineGui180Live")',1)[0]
assert 'linuxBootProcess?.isAlive == true' in live_poll and 'linuxBootForeground' in live_poll
live_ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart").read_text()
assert all(x in live_ui for x in ('testWineGui180Live','testWineGui181Live','testWineGui182Trace','testWineGui183IoTrace','testWineGui184Fragment','testWineGui185Input','pollWineGui180Live','cancelWineGui180Live','PLAYFORGE_ANDROID_WINE11_LIVE_OK','PLAYFORGE_ANDROID_WINE11_LIVE_NATIVE_OK'))
assert all(t in raw_boot for t in ('libplayforge_qemu_owner_trace.so','67454696L','f8b663e530ab42c9561cc73d7a82231cd522561c9555aab9ea9b530c7c03790e','live?.ownerTrace == true','PLAYFORGE_ANDROID_OWNER_TRACE_177_SELECTED','trace.take(if (ioTrace || fragment) 96 else 64)','candidateComponentHash(it, engineBytes)'))
assert p.count('libplayforge_qemu_owner_trace.so')==1 and 'val ownerTrace = call.method == "testWineGui182Trace"' in raw_dispatch
assert p.count('libplayforge_qemu_io_trace.so')==1 and 'val ioTrace = call.method == "testWineGui183IoTrace"' in raw_dispatch
assert all(t in raw_boot for t in ('67454320L','bb63a4b5d916b3be3b694b31ff5c2f8c494f7dd24c8bbdbeeacdf17ed79f0841','live?.ioTrace == true','PLAYFORGE_ANDROID_IO_TRACE_183_SELECTED','PLAYFORGE_183_RAW_REQUEST '))
assert p.count('libplayforge_qemu_fragment.so')==1 and 'val fragment = call.method == "testWineGui184Fragment"' in raw_dispatch
assert all(t in raw_boot for t in ('67455840L','4ef21e2d082df86e89b845e53a11104be0147d1130e13f07a2abf60a6aa2f3bb','live?.fragment == true','PLAYFORGE_ANDROID_FRAGMENT_184_SELECTED','PLAYFORGE_184_FIXED_MAX_TRANSFER bytes=1048576','(!fragment || fragmentVerified)','PLAYFORGE_ANDROID_FRAGMENT_184_LIMIT_OK'))
required_input_markers = ('1670468L','51091e19b9b3673dcf12875eff84984f9f29ae2f0db1db6d95f893b09e154dfb','wine11-185-input-bootstrap.bin','unix:input185.sock,server=on,wait=off','Namespace.FILESYSTEM','PF_CLICK_185','Input response pixel mismatch','PLAYFORGE_ANDROID_WINE11_INPUT_185_OK','inputVerified &&','FixedInputReadiness186.awaitArmed','PLAYFORGE_ANDROID_INPUT_186_POLL_OK','inputReadinessVerified')
assert all(t in raw_boot for t in required_input_markers), [t for t in required_input_markers if t not in raw_boot]
readiness186 = Path('android/app/src/main/kotlin/com/playforge/playforge/FixedInputReadiness186.kt').read_text()
assert readiness186 == "package com.playforge.playforge\n\ninternal object FixedInputReadiness186 {\n    fun awaitArmed(deadline: Long, now: () -> Long, running: () -> Boolean,\n                   readByte: (Int) -> Int?, idle: () -> Unit) {\n        val expected = \"PF_ARMED_185\\n\".toByteArray(Charsets.US_ASCII)\n        var pos = 0\n        while (pos < expected.size) {\n            check(running()) { \"Guest stopped or input cancelled\" }\n            val remaining = deadline - now()\n            check(remaining > 0) { \"Guest serial readiness deadline exceeded\" }\n            val value = readByte(minOf(250L, remaining).toInt())\n            check(running()) { \"Guest stopped or input cancelled\" }\n            check(now() <= deadline) { \"Guest serial readiness deadline exceeded\" }\n            if (value == null) {\n                idle()\n                continue\n            }\n            check(value != -1) { \"Guest serial EOF before readiness\" }\n            check(value == (expected[pos].toInt() and 255)) { \"Unexpected serial readiness at byte $pos\" }\n            pos++\n        }\n    }\n}\n", 'FixedInputReadiness186 source differs from reviewed exact implementation'
print('PLAYFORGE_186_READINESS_SECURITY_GATE_OK')
assert 'val external = call.method == "testWineExternal187"' in raw_dispatch
assert 'val pointer = call.method == "testWineGui185Input" || external' in raw_dispatch
assert 'call.arguments != null && external' in raw_dispatch
assert 'require(!external || pointer)' in raw_boot
assert all(t in raw_boot for t in ('3453469L','50e9c4b25e487a55ebafd463f7007500a8298279493448804d780f8ca9c42a87','wine11-187-external-bootstrap.bin','PF187_EXTERNAL_ARCHIVE_ROUNDTRIP_OK','PF187_EXTERNAL_WINDOW_CLOSED_OK','PF187_EXTERNAL_CAPTURE_OK','externalVerified && inputVerified','PLAYFORGE_ANDROID_EXTERNAL_187_OK'))
assert 'testWineExternal187' in live_ui
print('PLAYFORGE_187_EXTERNAL_SCOPE_GATE_OK')
assert 'sendWineGui185FixedClick' in handler and 'call.arguments == null' in handler and 'requestFixedClick()' in handler
assert 'sendWineGui185FixedClick' in live_ui and '_sendWine185Click' in live_ui
assert 'guiFramePng' in raw_dispatch and "'testWineGui174'" in Path("lib/features/runtime/presentation/runtime_tools_screen.dart").read_text()
assert 'Image.memory(guiFrame' in Path("lib/features/runtime/presentation/runtime_tools_screen.dart").read_text()
disk = p.split("private fun testFixedQemuDiskSnapshot(): String {",1)[1].split("private external fun nativeProbe()",1)[0]
assert disk.count('ProcessBuilder(') == 1 and 'auditLinuxGuestReadiness()' in disk
assert '1048576L' in disk and 'diagnostic/qemu-disk.raw' in disk
assert 'format=raw,if=ide,snapshot=on' in disk and 'Base disk unchanged:' in disk
assert '"-nic", "none", "-no-reboot"' in disk and '"-no-user-config"' in disk
assert 'exit == 85' in disk and 'waitFor(60, TimeUnit.SECONDS)' in disk
assert 'PLAYFORGE_TCI_DISK_SNAPSHOT_RW_OK' in disk and 'unchanged' in disk
assert 'listOf("CONTROL_NO_DISK", "RAW_READ_ONLY", "SNAPSHOT_PAUSED", "ROM_WITH_SNAPSHOT", "BIOS_RAW_READ", "BIOS_SNAPSHOT_READ", "SNAPSHOT_GUEST_RW")' in disk
assert 'diagnostic/qemu-disk-read.raw' in disk and 'diagnostic/qemu-arithmetic.rom' in disk
assert 'readDisk.inputStream().use { candidateComponentHash(it, 1048576L) } == readPin' in disk
assert 'rom.inputStream().use { candidateComponentHash(it, 65536L) } == romPin' in disk
assert 'actual == expected' in disk and 'PLAYFORGE_DISK_BOOT_ENTRY' in disk
assert 'PLAYFORGE_DISK_READ_ONLY_OK' in disk and 'PLAYFORGE_DISK_WRITE_OK' in disk
assert 'format=raw,if=ide' in disk
assert 'format=raw,if=none,id=pfdiag,readonly=on' in disk
assert 'listOf("-S", "-qmp", "stdio")' in disk and 'query-block' in disk and 'query-status' in disk
assert 'later stages not attempted' in disk and 'allOkay = false' in disk
assert 'messages.none { it.has("error") }' in disk and 'exit == 132' in disk
assert 'stream.write((commands.joinToString' in disk
assert disk.count('"execute":') == 4
assert 'env.clear()' in disk and 'linuxBootForeground && linuxBootProcess == null' in disk
assert 'candidateComponentHash(it, 1048576L)' in disk and 'candidateComponentHash(it, 1048576L, out)' in disk
assert all(token not in disk for token in ('setExecutable(', 'Os.chmod', '"-hda"', '"-netdev"', 'runWine11Diagnostic('))
assert 'if (call.method == "testFixedQemuDiskSnapshot")' in handler
assert "'testFixedQemuDiskSnapshot'" in Path("lib/features/runtime/presentation/runtime_tools_screen.dart").read_text()
boot = p.split("private fun testFixedLinuxGuestBoot(): String {",1)[1].split("private fun auditWineIntegration()",1)[0]
assert boot.count('ProcessBuilder(') == 1 and 'auditLinuxGuestReadiness()' in boot
assert boot.index('PLAYFORGE_ANDROID_LINUX_GUEST_RESOURCES_OK') < boot.index('builder.start()')
assert '"-nodefaults", "-display", "none", "-monitor", "none", "-serial", "stdio"' in boot
assert '"-nic", "none", "-no-reboot"' in boot and '"-no-user-config"' in boot
assert '"-kernel", File(root, "guest/bzImage").absolutePath' in boot
assert '"-initrd", File(root, "guest/initramfs.cpio.gz").absolutePath' in boot
assert '"-append", "console=ttyS0 rdinit=/init panic=1"' in boot
assert '"-m", "512"' in boot and 'waitFor(180, TimeUnit.SECONDS)' in boot and '262144' in boot
assert 'PLAYFORGE_TCI_LINUX_PID1_OK' in boot and 'exit == 0' in boot
assert 'verifyLinuxGuestStage(root)' in boot and 'env.clear()' in boot
assert all(token not in boot for token in ('"-drive"', '"-hda"', '"-netdev"', 'setExecutable(', 'Os.chmod', 'runWine11Diagnostic('))
assert 'linuxBootProcess?.destroyForcibly()' in p.split("override fun onStop()",1)[1].split("super.onStop()",1)[0]
dispatch = handler.split('if (call.method == "testFixedLinuxGuestBoot")',1)[1].split('if (call.method == "auditLinuxGuestReadiness")',1)[0]
assert 'AlertDialog.Builder(this)' in dispatch and dispatch.index('setPositiveButton') < dispatch.index('testFixedLinuxGuestBoot()')
vm_import = p.split("private val vmWineArchiveBytes =",1)[1].split("private fun testFixedVmWineBoot()",1)[0]
assert '340501814L' in vm_import and 'd37db9e7ea81adc229cb67544b05cc642dd0ca8140881281b5b80872954afcdd' in vm_import
assert 'entries.size == 6' in vm_import and 'pins.keys == vmWineMembers' in vm_import
assert 'candidateComponentHash(stream, vmWineArchiveBytes, out)' in vm_import and 'verifyVmWineStage(staged, pin)' in vm_import
assert 'ProcessBuilder(' not in vm_import and 'setExecutable(' not in vm_import
vm_boot = p.split("private fun testFixedVmWineBoot(): String {",1)[1].split("// Fixed, explicitly confirmed offline Linux boot.",1)[0]
assert vm_boot.count('ProcessBuilder(') == 1 and 'verifyVmWineArchive(archive)' in vm_boot and 'verifyVmWineStage(staged, pin)' in vm_boot
assert 'libplayforge_qemu_fixed_sync.so' in vm_boot and '67450688L' in vm_boot
assert '1af28d8f9c3ab2916b9ddbab6a505cc3f600c6a02ab658ba13e3cd93627467f7' in vm_boot
assert vm_boot.index('candidateComponentHash(it, 67450688L)') < vm_boot.index('ProcessBuilder(')
assert 'env.clear()' in vm_boot and 'env["PLAYFORGE_FIXED_SYNC_IO"]' not in vm_boot
assert 'PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED' in vm_boot and 'PLAYFORGE_FIXED_SYNC_IO_ACTIVE' in vm_boot
assert '"-m", "5120"' in vm_boot and '"-initrd", staged.absolutePath' in vm_boot
assert '"-nic", "none", "-no-reboot"' in vm_boot and '"-no-user-config"' in vm_boot
assert '"-nodefaults", "-display", "none", "-monitor", "none", "-serial", "stdio"' in vm_boot
assert '2700000L' in vm_boot and 'THERMAL_STATUS_SEVERE' in vm_boot and 'memoryOkay(536870912L)' in vm_boot
assert 'positions == positions.sorted()' in vm_boot and 'exit == 0' in vm_boot and 'PLAYFORGE_VM_PE64_ARITHMETIC_OK' in vm_boot
assert all(token not in vm_boot for token in ('"-drive"', '"-hda"', '"-netdev"', 'setExecutable(', 'Os.chmod', 'runWine11Diagnostic('))
vm_dispatch = handler.split('if (call.method == "testFixedVmWineBoot")',1)[1].split('if (call.method == "testFixedLinuxGuestBoot")',1)[0]
assert 'AlertDialog.Builder(this)' in vm_dispatch and vm_dispatch.index('setPositiveButton') < vm_dispatch.index('testFixedVmWineBoot()')
assert 'vmWineReviewRequest -> importVmWineReview(uri)' in p
gui_import = p.split("private val vmGuiArchiveBytes =",1)[1].split("private fun testFixedVmGuiBoot()",1)[0]
assert '434050422L' in gui_import and '3824e968dd5982d2e2a8c482cb154f97e375810c71aafd6748252289862ed8c9' in gui_import
assert 'entries.size == 9' in gui_import and 'pins.keys == vmGuiMembers' in gui_import and 'vm-wine-gui-baseline-8' in gui_import
assert 'ProcessBuilder(' not in gui_import and 'setExecutable(' not in gui_import
gui_boot = p.split("private fun testFixedVmGuiBoot(): String {",1)[1].split("private val vmWineArchiveBytes =",1)[0]
assert gui_boot.count('ProcessBuilder(') == 1 and 'verifyVmGuiArchive(archive)' in gui_boot and 'verifyVmGuiStage(staged, pin)' in gui_boot
assert 'libplayforge_qemu_fixed_sync.so' in gui_boot and '1af28d8f9c3ab2916b9ddbab6a505cc3f600c6a02ab658ba13e3cd93627467f7' in gui_boot
assert gui_boot.index('candidateComponentHash(it, 67450688L)') < gui_boot.index('ProcessBuilder(')
assert all(marker in gui_boot for marker in ('PLAYFORGE_VM_XVFB_OK','PLAYFORGE_VM_X11_PIXEL_READBACK_OK','PLAYFORGE_VM_WIN64_GUI_EXIT_OK','PLAYFORGE_VM_GUI_FIXED_TESTS_OK','PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED'))
assert 'positions == positions.sorted()' in gui_boot and 'exit == 0' in gui_boot and 'THERMAL_STATUS_SEVERE' in gui_boot
assert 'env.clear()' in gui_boot and '"-nic", "none"' in gui_boot
assert all(token not in gui_boot for token in ('"-drive"', '"-hda"', '"-netdev"', 'env["PLAYFORGE_FIXED_SYNC_IO"]', 'setExecutable(', 'Os.chmod'))
gui_dispatch = handler.split('if (call.method == "testFixedVmGuiBoot")',1)[1].split('if (call.method == "testFixedVmWineBoot")',1)[0]
assert 'AlertDialog.Builder(this)' in gui_dispatch and gui_dispatch.index('setPositiveButton') < gui_dispatch.index('testFixedVmGuiBoot()')
assert 'vmGuiReviewRequest -> importVmGuiReview(uri)' in p
frame_import = p.split("private val vmFrameArchiveBytes =",1)[1].split("private fun testFixedVmFrameBoot()",1)[0]
assert '434049573L' in frame_import and 'fe5972bee6bd315fd90f717027e937e0a257dd7bf380fd2e3fe349c43fb4797e' in frame_import
assert 'entries.size == 9' in frame_import and 'pins.keys == vmFrameMembers' in frame_import and 'vm-wine-frame-baseline-8' in frame_import
assert 'ProcessBuilder(' not in frame_import and 'setExecutable(' not in frame_import
frame_boot=p.split("private fun testFixedVmFrameBoot(): Pair<String, ByteArray?> {",1)[1].split("private val vmGuiArchiveBytes =",1)[0]
assert frame_boot.count('ProcessBuilder(')==1 and 'verifyVmFrameArchive(archive)' in frame_boot and 'verifyVmFrameStage(staged, pin)' in frame_boot
assert 'libplayforge_qemu_fixed_sync.so' in frame_boot and '1af28d8f9c3ab2916b9ddbab6a505cc3f600c6a02ab658ba13e3cd93627467f7' in frame_boot
assert frame_boot.index('candidateComponentHash(it, 67450688L)') < frame_boot.index('ProcessBuilder(')
assert 'PLAYFORGE_VM_FRAME_CAPTURE_OK' in frame_boot and 'if (ok) decodeFixedWineFrame(lines) else null' in frame_boot
assert 'positions == positions.sorted()' in frame_boot and 'exit == 0' in frame_boot and 'THERMAL_STATUS_SEVERE' in frame_boot
assert 'env.clear()' in frame_boot and '"-nic", "none"' in frame_boot and 'PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED' in frame_boot
assert all(token not in frame_boot for token in ('"-drive"', '"-hda"', '"-netdev"', 'env["PLAYFORGE_FIXED_SYNC_IO"]', 'setExecutable(', 'Os.chmod'))
decoder=p.split("private fun decodeFixedWineFrame(",1)[1].split("private val vmFrameArchiveBytes =",1)[0]
assert all(token in decoder for token in ('frames.size == 1','packed.size in 1..4096','ByteArray(230401)','inflater.remaining == 0','n == 230400','Frame SHA256 mismatch','Frame color readback mismatch','Bitmap.createBitmap','out.size() in 1..400000'))
frame_dispatch=handler.split('if (call.method == "testFixedVmFrameBoot")',1)[1].split('if (call.method == "testFixedVmGuiBoot")',1)[0]
assert 'AlertDialog.Builder(this)' in frame_dispatch and frame_dispatch.index('setPositiveButton') < frame_dispatch.index('testFixedVmFrameBoot()')
assert '"framePng" to report.second' in frame_dispatch and 'vmFrameReviewRequest -> importVmFrameReview(uri)' in p
assert 'if (call.method == "auditLinuxGuestReadiness")' in handler
assert 'if (call.method == "stageLinuxGuestReview")' in handler
assert 'if (call.method == "verifyLinuxGuestReview")' in handler
assert 'linuxGuestReviewRequest -> importLinuxGuestReview(uri)' in p
ui = Path("lib/features/runtime/presentation/runtime_tools_screen.dart").read_text()
assert "'importLinuxGuestReview'" in ui and "'verifyLinuxGuestReview'" in ui and "'stageLinuxGuestReview'" in ui and "'auditLinuxGuestReadiness'" in ui and "'testFixedLinuxGuestBoot'" in ui
assert "'importVmWineReview'" in ui and "'testFixedVmWineBoot'" in ui
assert "'importVmGuiReview'" in ui and "'testFixedVmGuiBoot'" in ui
assert "'importVmFrameReview'" in ui and "'testFixedVmFrameBoot'" in ui and 'Image.memory(frame' in ui
assert "'importVmSequenceReview'" in ui and "'testFixedVmSequenceBoot'" in ui and 'sequencePngs' in ui and 'Timer.periodic' in ui
seq_import=p.split("private val vmSequenceArchiveBytes =",1)[1].split("private fun testFixedVmSequenceBoot()",1)[0]
assert '434093798L' in seq_import and 'bb4f3d681e4208982b2a0bca255c03d916cefaf6e108658b88a692a28aad6e3e' in seq_import
assert 'entries.size == 9' in seq_import and 'pins.keys == vmSequenceMembers' in seq_import and 'vm-wine-sequence-baseline-8' in seq_import
assert 'ProcessBuilder(' not in seq_import and 'setExecutable(' not in seq_import
seq_boot=p.split("private fun testFixedVmSequenceBoot(): Pair<String, List<ByteArray>?> {",1)[1].split("// Fixed RGB24 protocol:",1)[0]
assert seq_boot.count('ProcessBuilder(')==1 and 'verifyVmSequenceArchive(archive)' in seq_boot and 'verifyVmSequenceStage(staged, pin)' in seq_boot
assert 'libplayforge_qemu_fixed_sync.so' in seq_boot and '1af28d8f9c3ab2916b9ddbab6a505cc3f600c6a02ab658ba13e3cd93627467f7' in seq_boot
assert seq_boot.index('candidateComponentHash(it, 67450688L)') < seq_boot.index('ProcessBuilder(')
assert all(t in seq_boot for t in ('PLAYFORGE_VM_FRAME_SEQUENCE_OK','if (ok) decodeFixedWineSequence(lines) else null','positions == positions.sorted()','exit == 0','THERMAL_STATUS_SEVERE','env.clear()','"-nic", "none"','PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED'))
assert all(t not in seq_boot for t in ('"-drive"','"-hda"','"-netdev"','env["PLAYFORGE_FIXED_SYNC_IO"]','setExecutable(','Os.chmod'))
seq_decoder=p.split("private fun decodeFixedWineSequence(",1)[1].split("private val vmSequenceArchiveBytes =",1)[0]
assert all(t in seq_decoder for t in ('records.size == 6','seen.add','mapIndexed','packed.size in 1..4096','ByteArray(230401)','inflater.remaining == 0','n == 230400','Frame SHA256 mismatch','Frame color readback mismatch','out.size() in 1..400000'))
seq_dispatch=handler.split('if (call.method == "testFixedVmSequenceBoot")',1)[1].split('if (call.method == "testFixedVmFrameBoot")',1)[0]
assert 'AlertDialog.Builder(this)' in seq_dispatch and seq_dispatch.index('setPositiveButton') < seq_dispatch.index('testFixedVmSequenceBoot()')
assert '"sequencePngs" to report.second' in seq_dispatch and 'vmSequenceReviewRequest -> importVmSequenceReview(uri)' in p
live=p.split("private inner class LiveFrameSession",1)[1].split("private fun decodeFixedWineSequence(",1)[0]
assert all(t in live for t in ('line.size() < 8192','seq in 0..3','decodeFixedSequenceFrame(seq, record, seen)','pending.size == seq','delivered >= pending.size','guestRunning','@Synchronized'))
assert 'live?.accept(buf, n)' in seq_boot and 'live?.cancelled != true' in seq_boot
pointer_import=p.split("private val vmPointerArchiveBytes =",1)[1].split("private fun verifyFixedPointerReport(",1)[0]
assert all(t in pointer_import for t in ('434131607L','6d0fcb1b9b3d99807bb33d9a0daabd04dbef79e23cc3846645d2a471e7ee2785','entries.size == 9','pins.keys == vmPointerMembers','vm-wine-pointer-baseline-8'))
assert 'ProcessBuilder(' not in pointer_import and 'setExecutable(' not in pointer_import
pointer_verify=p.split("private fun verifyFixedPointerReport(",1)[1].split("@Volatile private var liveFrameSession",1)[0]
assert all(t in pointer_verify for t in ('PLAYFORGE_VM_XTEST_OK','PLAYFORGE_VM_POINTER_CLICK_OK_','PLAYFORGE_VM_POINTER_REQUEST 1 60 60','PLAYFORGE_VM_POINTER_REQUEST 2 160 60','PLAYFORGE_VM_POINTER_REQUEST 3 60 100','PLAYFORGE_VM_POINTER_PIXEL_RESPONSE_OK','frames.size != 4','zipWithNext()'))
assert 'testFixedVmSequenceBoot(null, true)' in seq_boot and 'pointerVerified && live?.cancelled != true' in seq_boot
assert 'if (pointer) verifyVmPointerArchive(archive) else verifyVmSequenceArchive(archive)' in seq_boot
assert 'if (pointer) verifyVmPointerStage(staged, pin) else verifyVmSequenceStage(staged, pin)' in seq_boot
pointer_dispatch=handler.split('if (call.method == "testFixedVmPointerBoot")',1)[1].split('if (call.method == "pollFixedVmLiveFrame")',1)[0]
assert 'AlertDialog.Builder(this)' in pointer_dispatch and pointer_dispatch.index('setPositiveButton') < pointer_dispatch.index('testFixedVmPointerBoot()')
assert 'PLAYFORGE_ANDROID_VM_POINTER_INPUT_OK' in pointer_dispatch and 'vmPointerReviewRequest -> importVmPointerReview(uri)' in p
assert all(t in ui for t in ("'importVmPointerReview'","'testFixedVmPointerBoot'"))
touch_import=p.split("private val vmTouchArchiveBytes =",1)[1].split("private val vmPointerArchiveBytes =",1)[0]
assert all(t in touch_import for t in ('434120483L','2cb955aac23130a2d7842c956acb7681f6d3615ed26781b34ba12fd0197e9b3f','entries.size == 9','pins.keys == vmTouchMembers','vm-wine-touch-baseline-8'))
assert 'ProcessBuilder(' not in touch_import and 'setExecutable(' not in touch_import
assert all(t in live for t in ('seq !in 1..3','sent.size != seq-1','delivered < seq','PF_TAP_V1 $seq $x $y','child.outputStream.flush()','verifyTouch','PLAYFORGE_TOUCH_ACCEPTED_V1','zipWithNext()'))
assert 'if (live?.touch == true) live.bind(child) else child.outputStream.close()' in seq_boot
assert 'if (live?.touch == true) live.verifyTouch(lines)' in seq_boot
assert 'if (live?.touch == true) verifyVmTouchArchive(archive)' in seq_boot
assert 'vmTouchReviewRequest -> importVmTouchReview(uri)' in p
touch_dispatch=handler.split('if (call.method == "testFixedVmTouchBoot")',1)[1].split('if (call.method == "testFixedVmLiveBoot")',1)[0]
assert 'AlertDialog.Builder(this)' in touch_dispatch and touch_dispatch.index('setPositiveButton') < touch_dispatch.index('testFixedVmSequenceBoot(session)')
assert 'LiveFrameSession(touch = true)' in touch_dispatch and 'PLAYFORGE_ANDROID_VM_TOUCH_INPUT_OK' in touch_dispatch
assert all(t in ui for t in ("'importVmTouchReview'","'testFixedVmTouchBoot'","'sendFixedVmTouchTap'","GestureDetector","_touchReady > _touchSent"))
paced_import=p.split("private val vmPacedArchiveBytes =",1)[1].split("private val vmTouchArchiveBytes =",1)[0]
assert all(t in paced_import for t in ('434144502L','d6b05e210e8175884ec30920327f8d6cc3a1e573e243de0dc40cfcd80f3446d6','entries.size == 11','pins.keys == vmPacedMembers','pf-rgb.c','pf-rgb.so','vm-wine-xshm-libdeflate-baseline-8'))
assert 'ProcessBuilder(' not in paced_import and 'setExecutable(' not in paced_import
assert all(t in live for t in ('PF_FRAME_ACK_V3 $seq','seq != acked','delivered != seq+1','pending.size != seq+1','verifyPaced','acked == frameLimit','PLAYFORGE_FRAME_ACK_OK_V3','acked == seq'))
assert 'decodeFixedPacedFrame(seq, record, seen)' in live and 'Paced frame tick mismatch' in seq_decoder
assert all(t in live for t in ('PF_KEY_V3 SPACE','acked != 59','!keySent','PLAYFORGE_VM_KEY_SPACE_OK','ungatedFps','listOf(15,30,45,59)'))
assert 'records.size == 62' in seq_decoder and 'pixel(68,68)' in seq_decoder
assert all(t in seq_decoder for t in ('encodeFixedFastPng(raw)','Deflater.BEST_SPEED','actual.contentEquals(colors)','Fast PNG reference pixel mismatch','crc.update(bytes)','PNG exceeds fixed budget'))
assert "testFixedVmPacedBoot' ? 10 : 150" in ui or 'isPaced ? 10 : 150' in ui
assert 'sendFixedVmSpace' in handler and 'sendFixedVmSpace' in ui
assert all(t in live for t in ('verifyCaptureProfiles(lines,frames,acks)','profiles.size != 60','PLAYFORGE_VM_NATIVE_RGB_OK','PLAYFORGE_ANDROID_NATIVE_CAPTURE_PROFILE_OK','PLAYFORGE_VM_XSHM_READY','PLAYFORGE_VM_XSHM_REFERENCE_OK','PLAYFORGE_ANDROID_XSHM_REFERENCE_OK','PLAYFORGE_ANDROID_FAST_PNG_REFERENCE_OK','PLAYFORGE_VM_LIBDEFLATE_REFERENCE_OK','PLAYFORGE_ANDROID_LIBDEFLATE_REFERENCE_OK','timings.size != 55'))
assert 'session.captureProfileSummary()' in handler
assert 'if (live?.paced == true) verifyVmPacedArchive(archive)' in seq_boot and 'if (live?.paced == true) live.verifyPaced(lines)' in seq_boot
assert 'decodeFixedPacedSequence(lines)' in seq_boot and 'vmPacedReviewRequest -> importVmPacedReview(uri)' in p
paced_dispatch=handler.split('if (call.method == "testFixedVmPacedBoot")',1)[1].split('if (call.method == "testFixedVmTouchBoot")',1)[0]
assert 'AlertDialog.Builder(this)' in paced_dispatch and paced_dispatch.index('setPositiveButton') < paced_dispatch.index('testFixedVmSequenceBoot(session)')
assert 'LiveFrameSession(touch = true, paced = true)' in paced_dispatch and 'count == 60 && session.ackCount() == 60' in paced_dispatch
assert all(t in ui for t in ("'importVmPacedReview'","'testFixedVmPacedBoot'","'ackFixedVmPacedFrame'","isPaced ? 60 : 4"))
poll=handler.split('if (call.method == "pollFixedVmLiveFrame")',1)[1].split('if (call.method == "cancelFixedVmLiveBoot")',1)[0]
assert 'linuxBootProcess?.isAlive == true' in poll and 'linuxBootForeground' in poll and 'session.poll()' in poll
live_dispatch=handler.split('if (call.method == "testFixedVmLiveBoot")',1)[1].split('if (call.method == "testFixedVmSequenceBoot")',1)[0]
assert 'AlertDialog.Builder(this)' in live_dispatch and live_dispatch.index('setPositiveButton') < live_dispatch.index('testFixedVmSequenceBoot(session)')
assert 'report.second != null && count == 4 && !session.cancelled' in live_dispatch and 'liveFrameSession = null' in live_dispatch
assert all(t in ui for t in ("'testFixedVmLiveBoot'","'pollFixedVmLiveFrame'","'cancelFixedVmLiveBoot'","'guestRunning'","liveTimer?.cancel()","Frames accepted by Flutter"))
inventory = p.split("private fun auditWineIntegration(): Map<String, Any> {",1)[1].split("private fun auditRuntime()",1)[0]
assert 'PLAYFORGE_WINE_INTEGRATION_INVENTORY_OK' in inventory
assert all(t in inventory for t in ('Os.lstat', 'st.st_blocks', 'st.st_nlink', 'S_ISLNK', 'PLAYFORGE_STORAGE_INVENTORY_OK', 'PLAYFORGE_STORAGE_INVENTORY_PARTIAL'))
assert 'Storage usage (read only)' in Path("lib/features/runtime/presentation/runtime_tools_screen.dart").read_text()
assert 'file.canonicalPath == file.absolutePath' in inventory
assert 'PRESENT (unverified)' in inventory
assert all(token not in inventory for token in ("ProcessBuilder", "Runtime.getRuntime", "mkdir(", "mkdirs(", "delete(", "outputStream(", "setExecutable(", "Os.chmod", "runWine11Diagnostic(", "auditNativePrefixReadiness("))
assert 'if (call.method == "auditWineIntegration")' in handler
assert 'auditWineIntegration()' in handler
assert "'auditWineIntegration'" in Path("lib/features/runtime/presentation/runtime_tools_screen.dart").read_text()
probe = p.split("private fun box64VersionProbe(): String {", 1)[1].split("private val channelName", 1)[0]
assert 'ProcessBuilder(executable.absolutePath, "--version")' in probe
assert '4ee6cb1356c038002e79f13760243ec6ed9c8d223a7ee2d5a908c80de853a46c' in probe
assert "waitFor(3, TimeUnit.SECONDS)" in probe
assert 'if (call.method == "testPinnedBox64Version")' in handler
native = p.split("private fun nativeWineServerVersionProbe(): String {",1)[1].split("private fun box64VersionProbe()",1)[0]
assert 'if (call.method == "testNativeWineServerVersion")' in handler
loader = p.split("private fun nativeWineLoaderVersionProbe(): String {",1)[1].split("private fun nativeWineServerVersionProbe()",1)[0]
assert 'if (call.method == "testNativeWineLoaderVersion")' in handler
assert 'if (call.method == "verifyNativePrefixData")' in handler
assert 'nativePrefixDataRequest -> importNativePrefixData(uri)' in p
data = p.split("private val nativePrefixDataSha",1)[1].split("private fun wineCandidateDirectory()",1)[0]
assert '67ea92a3d56351bf72110adf8cd06033c012d6cd31ed534f58eba9cd80656e9d' in data
assert 'rows.size == 841 && bytes == 1052255674L && peCount == 754' in data
assert 'candidateComponentHash(it, pin.first) } == pin.second' in data
assert 'seen.size == 843' in data
assert 'verifyNativePrefixData(temp)' in data and 'temp.renameTo(dest)' in data
assert 'ProcessBuilder' not in data and 'setExecutable' not in data
assert 'getOutputStream' not in data and 'extract' not in data.replace("No files extracted", "")
assert 'PLAYFORGE_ANDROID_NATIVE_PREFIX_DATA_OK' in data
assert 'if (call.method == "stageNativePrefixData")' in handler
staging = p.split("private fun stageNativePrefixData(): String {",1)[1].split("private val nativePrefixDataSha",1)[0]
assert 'verifyNativePrefixData(archive)' in staging and 'NativePrefixStaging.stage(archive, dest, pins)' in staging
assert 'ProcessBuilder' not in staging
assert 'PLAYFORGE_ANDROID_NATIVE_PREFIX_STAGE_OK' in staging
assert 'if (call.method == "auditNativePrefixReadiness")' in handler
assert 'if (call.method == "testQemuTciVersion")' in handler
qemu = p.split("private fun qemuTciVersionProbe(): String {",1)[1].split("private fun qemuTciArithmeticProbe()",1)[0]
assert 'ProcessBuilder(executable.absolutePath, "--version")' in qemu
assert qemu.count('ProcessBuilder(') == 1 and 'env.clear()' in qemu and 'waitFor(3, TimeUnit.SECONDS)' in qemu
assert 'c1d3477fb5e095aba0c8717e9c16084a7867f534805ded4af4604323a9e1ac26' in qemu
assert '67391712L' in qemu and 'no guest boot' in qemu
assert 'setExecutable' not in qemu and 'Os.chmod' not in qemu
assert 'if (call.method == "testQemuTciArithmetic")' in handler
arithmetic = p.split("private fun qemuTciArithmeticProbe(): String {",1)[1].split("private fun qemuTciModesProbe()",1)[0]
assert arithmetic.count('ProcessBuilder(') == 1
assert '"-machine", "pc,accel=tcg"' in arithmetic
assert '"-nodefaults", "-display", "none", "-monitor", "none"' in arithmetic
assert '"-serial", "none", "-nic", "none", "-no-reboot"' in arithmetic
assert '"-global", "apic.vapic=off"' in arithmetic
assert '!report.contains("kvmvapic.bin", ignoreCase = true)' in arithmetic
assert '"-bios", rom.absolutePath, "-debugcon", "stdio"' in arithmetic
assert 'waitFor(20, TimeUnit.SECONDS)' in arithmetic and 'child.exitValue() == 85' in arithmetic
assert 'PLAYFORGE_TCI_X86_ARITHMETIC_OK' in arithmetic
assert 'candidateComponentHash(it, 65536L) == pin' in arithmetic or 'candidateComponentHash(it, 65536L) } == pin' in arithmetic
assert 'env.clear()' in arithmetic and 'setExecutable' not in arithmetic and 'Os.chmod' not in arithmetic
assert '"-drive"' not in arithmetic and '"-hda"' not in arithmetic and '"-netdev"' not in arithmetic
assert 'if (call.method == "testQemuTciModes")' in handler
modes = p.split("private fun qemuTciModesProbe(): String {",1)[1].split("private fun nativeWineLoaderVersionProbe()",1)[0]
assert modes.count('ProcessBuilder(') == 1
assert '"-machine", "pc,accel=tcg", "-cpu", "qemu64"' in modes
assert '"-nodefaults", "-display", "none", "-monitor", "none"' in modes
assert '"-serial", "none", "-nic", "none", "-no-reboot"' in modes
assert '"-global", "apic.vapic=off"' in modes
assert '!report.contains("kvmvapic.bin", ignoreCase = true)' in modes
assert '"-bios", rom.absolutePath, "-debugcon", "stdio"' in modes
assert 'waitFor(20, TimeUnit.SECONDS)' in modes and 'child.exitValue() == 85' in modes
assert 'listOf("PLAYFORGE_TCI_REAL16_OK", "PLAYFORGE_TCI_PROTECTED32_OK", "PLAYFORGE_TCI_LONG64_OK", "PLAYFORGE_TCI_MEMORY_ALIAS_OK", "PLAYFORGE_TCI_PAGE_COPY_OK", "PLAYFORGE_TCI_FUNCTION_CALL_OK", "PLAYFORGE_TCI_STAGE_HANDOFF_OK", "PLAYFORGE_TCI_IMAGE_HEADER_OK", "PLAYFORGE_TCI_ELF64_LOAD_OK", "PLAYFORGE_TCI_PE64_LOAD_OK", "PLAYFORGE_TCI_PE64_RELOC_OK", "PLAYFORGE_TCI_PE64_IAT_OK", "PLAYFORGE_TCI_PE64_EXPORT_OK", "PLAYFORGE_TCI_PE64_DLLMAIN_OK", "PLAYFORGE_TCI_PE64_TLS_OK", "PLAYFORGE_TCI_EXCEPTION_OK", "PLAYFORGE_TCI_PE64_MODULES_OK")' in modes
assert 'candidateComponentHash(it, 65536L) } == pin' in modes
assert 'env.clear()' in modes and 'setExecutable' not in modes and 'Os.chmod' not in modes
assert '"-drive"' not in modes and '"-hda"' not in modes and '"-netdev"' not in modes
readiness = p.split("private fun auditNativePrefixReadiness(): String {",1)[1].split("private fun qemuTciVersionProbe()",1)[0]
assert 'NativePrefixStaging.verify' in readiness and 'verifyNativePrefixData(archive)' in readiness
assert 'ProcessBuilder(executable.absolutePath)' in readiness
assert 'env.clear()' in readiness and 'waitFor(5, TimeUnit.SECONDS)' in readiness
assert 'PLAYFORGE_NATIVE_PREFIX_BLOCKED_MEMORY' in readiness
assert 'PLAYFORGE_NATIVE_MPROTECT_BOTH_PERMITTED' in readiness
assert 'setExecutable' not in readiness and 'Os.chmod' not in readiness
assert 'WineBoot not started' in readiness
probe = Path("android/app/src/main/cpp/native_memory_probe.c").read_text()
assert 'O_RDONLY | O_NOFOLLOW | O_CLOEXEC' in probe
assert 'MAP_PRIVATE' in probe and 'mprotect(p, size, PROT_READ | PROT_EXEC)' in probe
assert 'PLAYFORGE_NATIVE_MEMORY_AUDIT_COMPLETE' in probe
helper = Path("android/app/src/main/java/com/playforge/playforge/NativePrefixStaging.java").read_text()
assert 'verify(tmp,pins)' in helper and 'tmp.renameTo(dest)' in helper
assert 'ProcessBuilder' not in helper and 'createSymbolicLink' not in helper and 'setExecutable' not in helper
assert 'ProcessBuilder(executable.absolutePath, "--version")' in loader
assert '960a3f05495200e41ccf8945604ede697761c8a9221838e8f3370e21f331dd42' in loader
assert '3c9c535127ca2369503a9ca2e0142afd6c3461d652d70e5de87c77b9fff8cd56' in loader
assert 'env.clear()' in loader and 'waitFor(3, TimeUnit.SECONDS)' in loader
assert 'version.equals("wine-11.0", ignoreCase = true)' in loader
assert 'ProcessBuilder(executable.absolutePath, "--version")' in native
assert 'dc0c55d60f867edd24766cf5c4c7b7f368a61118a356875d05ce9532e23e02d7' in native
assert 'env.clear()' in native and 'waitFor(3, TimeUnit.SECONDS)' in native
assert 'version.equals("Wine 11.0", ignoreCase = true)' in native
proot = p.split("private fun prootVersionProbe(): String {", 1)[1].split("private fun box64VersionProbe", 1)[0]
assert 'ProcessBuilder(executable.absolutePath, "--version")' in proot
assert '297abc237247682a84a3fd4283b28f69506502b4b852faf71fd726fb5d955d60' in proot
assert 'de0ace1adc76ab0555b3dbbfbff0e78c1ac14017b255262707867aea70c49437' in proot
assert 'env.remove("PROOT_NO_SECCOMP")' in proot
assert 'if (call.method == "testPinnedPRootVersion")' in handler
debian = p.split("private fun testDebianProbe(): String {", 1)[1].split("private fun testProotExecution()", 1)[0]
assert 'if (call.method == "testPinnedDebianProbe")' in handler
assert 'runFixed(listOf("/usr/bin/uname", "-m"))' in debian
assert 'runFixed(listOf("/usr/bin/cat", "/etc/debian_version"))' in debian
assert 'env.remove("PROOT_NO_SECCOMP")' in debian
assert '"/bin/sh"' not in debian and '"-b"' not in debian
assert 'reference/linux-host.jsonl' in debian
x86 = p.split("private fun testPinnedX86Guest(): String {", 1)[1].split("private fun testX86Guest()", 1)[0]
assert 'if (call.method == "testPinnedX86Guest")' in handler
assert 'ProcessBuilder(box.absolutePath, guest.absolutePath)' in x86
assert 'diagnostic/x86-probe.elf' in x86 and 'diagnostic/x86-probe.sha256' in x86
assert 'exit == 42' in x86 and 'PLAYFORGE_X86_64_ARITHMETIC_OK' in x86
assert 'waitFor(10, TimeUnit.SECONDS)' in x86
bridge = p.split("private fun testWine11VersionBridge(): String {",1)[1].split("private fun testWineVersionProbe()",1)[0]
assert 'if (call.method == "testWine11VersionBridge")' in handler
assert 'WineVersionWorkspace.prepare' in bridge
assert 'listOf("/probe/dynamic.elf"), 42' in bridge
assert 'listOf("/wine-wow64/bin/wine", "--version"), 0' in bridge
assert 'listOf("/wine-wow64/bin/wineserver", "--version"), 0' in bridge
assert 'env.remove("PROOT_NO_SECCOMP")' in bridge
assert 'env["LD_LIBRARY_PATH"] = "/lib/aarch64-linux-gnu:/usr/lib/aarch64-linux-gnu"' in bridge
assert 'linkErrors == 0' in bridge
assert 'PLAYFORGE_X86_PTHREAD_LZMA_OK' in bridge
workspace = Path("android/app/src/main/java/com/playforge/playforge/WineVersionWorkspace.java").read_text()
assert 'new int[]{183,62}' in workspace
assert '"libpthread.so.0","liblzma.so.5"' in workspace
assert '"-b"' not in bridge and '"/bin/sh"' not in bridge
assert 'if (call.method == "testWine11HeadlessPrefix")' in handler
assert 'runWine11PrefixWithMemoryGate()' in handler
preflight = p.split("private fun runWine11PrefixWithMemoryGate(): String {",1)[1].split("private fun runWine11Diagnostic(",1)[0]
assert 'runWine11Diagnostic(false, true)' in preflight
assert 'markers.contains("PLAYFORGE_GUEST_MPROTECT_BOTH_PERMITTED")' in preflight
assert '!markers.contains("PLAYFORGE_GUEST_MPROTECT_REFUSED_OR_FAILED")' in preflight
assert 'markers.contains("PLAYFORGE_WINE11_GUEST_MEMORY_AUDIT_COMPLETE")' in preflight
assert preflight.index('if (!allowed) return') < preflight.index('return runWine11Diagnostic(true)')
assert 'PLAYFORGE_WINE11_PREFIX_BLOCKED_MEMORY' in preflight
assert 'listOf("/wine-wow64/bin/wine", "wineboot.exe", "--init"), 0, 180' in bridge
assert 'listOf("/wine-wow64/bin/wine", "cmd.exe", "/c", "echo PLAYFORGE_WINDOWS_CMD_OK"), 0, 60' in bridge
assert 'listOf("/wine-wow64/bin/wineserver", "-k")' in bridge
assert 'file.canonicalPath == file.absolutePath' in bridge
assert 'PLAYFORGE_WINE11_PREFIX_OK' in bridge
assert 'PLAYFORGE_WINE11_WINDOWS_PROBE_OK' in bridge
assert 'virtualErrors == 0' in bridge
assert 'if (call.method == "auditWine11GuestMemory")' in handler
assert 'runWine11Diagnostic(false, true)' in handler
assert 'listOf("/probe/dynamic.elf", "--memory-audit", "/probe/memory-data.bin")' in bridge
assert 'PLAYFORGE_GUEST_MEMORY_AUDIT_COMPLETE' in bridge
assert 'Memory audit only; no Wine or mapped-byte execution' in bridge
memory = p.split("private fun auditWine11PrefixMemory(): String {",1)[1].split("private fun testWine11VersionBridge()",1)[0]
assert 'if (call.method == "auditWine11PrefixMemory")' in handler
assert 'ST_NOEXEC' in memory and '_SC_PAGESIZE' in memory
assert 'Os.mmap' in memory and 'Os.munmap' in memory
assert 'PROT_WRITE' not in memory and 'ProcessBuilder' not in memory
assert 'O_NOFOLLOW' in memory and 'Os.lstat' in memory
assert 'DLL reference mismatch' in memory
assert 'Os.chmod' not in memory and 'setExecutable' not in memory
assert 'w.stageWineTree()' in workspace and 'copyVerified(from,safe(root,path.substring(1)),ref.sha,ref.size,false)' in workspace
for key in ("nativeProbe", "processProbe", "box64VersionProbe", "prootVersionProbe"):
    assert f'"{key}" to "SECURITY_REVIEW: not executed"' in handler
assert p.count('remove("PROOT_NO_SECCOMP")') == 8
assert 'put("PROOT_NO_SECCOMP", "1")' not in p
assert '["PROOT_NO_SECCOMP"] = "1"' not in p
print("PRoot default policy and security hold verified")
PY
