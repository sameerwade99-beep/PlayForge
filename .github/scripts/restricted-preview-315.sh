set -euo pipefail
python3 - <<'PY'
from pathlib import Path
p = Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
text = p.read_text()
a = text.index("private fun testFixedLinuxDiskBoot(): String {")
b = text.index("// Fixed internal disk image", a)
body = text[a:b]
def edit(old, new):
    global body
    assert body.count(old) == 1, old
    body = body.replace(old, new)
edit('val engine = File(applicationInfo.nativeLibraryDir, "libplayforge_qemu_tci.so")',
     '''val engine = File(applicationInfo.nativeLibraryDir, "libplayforge_qemu_fixed_sync.so")
            check(engine.isFile && engine.canonicalPath == engine.absolutePath && engine.length() == 67450688L) { "Fixed sync diagnostic engine absent or invalid" }
            check(engine.inputStream().use { candidateComponentHash(it, 67450688L) } == "1af28d8f9c3ab2916b9ddbab6a505cc3f600c6a02ab658ba13e3cd93627467f7") { "Fixed sync diagnostic engine SHA256 mismatch" }''')
edit('env["TMPDIR"] = dir.absolutePath', 'env["TMPDIR"] = dir.absolutePath\n            env["PLAYFORGE_FIXED_SYNC_IO"] = "1"')
edit('report.contains("reboot: Power down")', 'report.lines().contains("PLAYFORGE_FIXED_SYNC_IO_ACTIVE") &&\n                !report.contains("PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED") &&\n                report.contains("reboot: Power down")')
edit('FIXED LINUX DISK — offline diagnostic', 'FIXED LINUX DISK — bounded synchronous IO diagnostic')
text = text[:a] + body + text[b:]
a = text.index("private fun testFixedVmWineBoot(): String {")
b = text.index("// Fixed, explicitly confirmed offline Linux boot.", a)
vm = text[a:b]
old = 'val executable = File(applicationInfo.nativeLibraryDir, "libplayforge_qemu_tci.so")'
new = '''val executable = File(applicationInfo.nativeLibraryDir, "libplayforge_qemu_fixed_sync.so")
            check(executable.isFile && executable.canonicalPath == executable.absolutePath && executable.length() == 67450688L) { "Native TCG diagnostic engine absent or invalid" }
            check(executable.inputStream().use { candidateComponentHash(it, 67450688L) } == "1af28d8f9c3ab2916b9ddbab6a505cc3f600c6a02ab658ba13e3cd93627467f7") { "Native TCG diagnostic engine SHA256 mismatch" }'''
assert vm.count(old) == 1
vm = vm.replace(old, new)
old = 'verified && !fatal && report.contains("reboot: Power down")'
assert vm.count(old) == 1
vm = vm.replace(old, 'verified && !fatal && !report.contains("PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED") && !report.contains("PLAYFORGE_FIXED_SYNC_IO_ACTIVE") && report.contains("reboot: Power down")')
vm = vm.replace("WINE VM BOOT — fixed offline diagnostic", "WINE VM BOOT — native TCG fixed offline diagnostic")
assert '"-drive"' not in vm and '"-nic", "none"' in vm
assert 'env.clear()' in vm and 'env["PLAYFORGE_FIXED_SYNC_IO"]' not in vm
text = text[:a] + vm + text[b:]
assert text.count('libplayforge_qemu_fixed_sync.so') == 2
assert text.count('env["PLAYFORGE_FIXED_SYNC_IO"] = "1"') == 1
p.write_text(text)
PY
python3 - <<'PY'
from pathlib import Path
p = Path("android/app/build.gradle.kts")
s = p.read_text()
old = 'keepDebugSymbols.add("**/libplayforge_qemu_tci.so")'
new = old + '\n            keepDebugSymbols.add("**/libplayforge_qemu_fixed_sync.so")'
assert s.count(old) == 1
assert 'keepDebugSymbols.add("**/libplayforge_qemu_fixed_sync.so")' not in s
p.write_text(s.replace(old, new))
PY
python3 - <<'PY'
from pathlib import Path
p = Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s = p.read_text()
def edit(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)
def gui(t):
    return t.replace("vmWine", "vmGui").replace("VmWine", "VmGui").replace("VM_WINE_BOOT", "VM_GUI_BOOT").replace("VM_WINE_STAGE", "VM_GUI_STAGE").replace("vm_wine_boot", "vm_gui_boot").replace("vm_wine_staged", "vm_gui_staged")
a=s.index("    private val vmWineArchiveBytes =")
b=s.index("    // Fixed, explicitly confirmed offline Linux boot.",a)
section=gui(s[a:b])
section=section.replace("340501814L","434050422L").replace("d37db9e7ea81adc229cb67544b05cc642dd0ca8140881281b5b80872954afcdd","3824e968dd5982d2e2a8c482cb154f97e375810c71aafd6748252289862ed8c9")
section=section.replace('"poweroff.c")','"poweroff.c", "pf-gui.c", "pf-pixel.py", "pf-gui-suite")')
section=section.replace("entries.size == 6","entries.size == 9").replace("400000000L","550000000L").replace("1073741824L","2147483648L").replace("At least 1 GiB","At least 2 GiB")
section=section.replace("vm-wine-baseline-8","vm-wine-gui-baseline-8").replace("fixed-wine-baseline.zip","fixed-wine-win64-gui-research.zip").replace("Verified members: 5","Verified members: 8")
section=section.replace("WINE VM RESEARCH","WINE GUI VM RESEARCH").replace("WINE VM BOOT — native TCG fixed offline diagnostic","WINE GUI VM BOOT — native TCG Xvfb offline diagnostic").replace("qemu-wine-fixed-","qemu-gui-fixed-")
section=section.replace('"PLAYFORGE_VM_WINE_VERSION_OK", "PLAYFORGE_VM_WINE_PREFIX_OK"','"PLAYFORGE_VM_XVFB_OK", "PLAYFORGE_VM_WINE_VERSION_OK", "PLAYFORGE_VM_WINE_PREFIX_OK"')
section=section.replace('"PLAYFORGE_VM_PE64_ARITHMETIC_OK", "PLAYFORGE_VM_WINE_FIXED_TESTS_OK"','"PLAYFORGE_VM_PE64_ARITHMETIC_OK", "PLAYFORGE_VM_X11_PIXEL_READBACK_OK", "PLAYFORGE_VM_WIN64_GUI_EXIT_OK", "PLAYFORGE_VM_GUI_FIXED_TESTS_OK", "PLAYFORGE_VM_WINE_FIXED_TESTS_OK"')
section=section.replace("Wine 8.0 fixed console diagnostic only. No external EXE, disk, network, graphics or Android policy changes.","Wine 8.0 guest-local Xvfb and fixed GDI pixel diagnostic only. No external EXE, disk, network, Android display transport, GPU acceleration or policy changes.")
assert 'entries.size == 9' in section and 'PLAYFORGE_VM_X11_PIXEL_READBACK_OK' in section and 'PLAYFORGE_VM_XVFB_OK' in section
assert '"-drive"' not in section and 'env["PLAYFORGE_FIXED_SYNC_IO"]' not in section
s=s[:a]+section+s[a:]
edit("    private val vmWineReviewRequest = 7215","    private val vmWineReviewRequest = 7215\n    private val vmGuiReviewRequest = 7216")
assert s.count("= 7216")==1
edit("&& requestCode != vmWineReviewRequest) return","&& requestCode != vmWineReviewRequest && requestCode != vmGuiReviewRequest) return")
edit("                    vmWineReviewRequest -> importVmWineReview(uri)","                    vmWineReviewRequest -> importVmWineReview(uri)\n                    vmGuiReviewRequest -> importVmGuiReview(uri)")
edit('"importVmWineReview", "testFixedVmWineBoot",','"importVmWineReview", "testFixedVmWineBoot", "importVmGuiReview", "testFixedVmGuiBoot",')
edit('|| call.method == "importVmWineReview") {','|| call.method == "importVmWineReview" || call.method == "importVmGuiReview") {')
edit('                            "importVmWineReview" -> vmWineReviewRequest','                            "importVmWineReview" -> vmWineReviewRequest\n                            "importVmGuiReview" -> vmGuiReviewRequest')
a=s.index('                if (call.method == "testFixedVmWineBoot") {')
b=s.index('                if (call.method == "testFixedLinuxGuestBoot")',a)
dispatch=s[a:b]
assert dispatch.count('return@setMethodCallHandler')==2
dispatch=gui(dispatch).replace("Wine VM / اختبار Wine","Wine GUI VM / اختبار الرسوميات").replace("Fixed Wine 8.0 console test","Fixed Wine 8.0 Xvfb pixel readback test")
s=s[:a]+dispatch+s[a:]
assert s.count('libplayforge_qemu_fixed_sync.so')==3
assert s.count('env["PLAYFORGE_FIXED_SYNC_IO"] = "1"')==1
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
text=ui.read_text()
anchor="          const SizedBox(height: 12),\n          Card(child: ExpansionTile(\n            leading: const Icon(Icons.build),"
assert text.count(anchor)==1
cards='''          Card(child: ListTile(
            leading: const Icon(Icons.folder_open),
            title: Text(t('استيراد حزمة Wine GUI', 'Import Wine GUI archive')),
            subtitle: Text(t('اختر fixed-wine-win64-gui-research.zip دون فك الضغط.', 'Select the original GUI ZIP without unpacking.')),
            trailing: _x11Operation == 'importVmGuiReview' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
            onTap: _busy ? null : () => _x11('importVmGuiReview'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.desktop_windows),
            title: Text(t('اختبار واجهة Windows الرسومية', 'Test Windows GUI pixel readback')),
            subtitle: Text(t('اختبار Xvfb داخل الضيف فقط، دون عرض نافذة على Android أو شبكة.', 'Guest-local Xvfb only; no Android window display or network.')),
            trailing: _x11Operation == 'testFixedVmGuiBoot' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testFixedVmGuiBoot'),
          )),
'''
ui.write_text(text.replace(anchor,cards.rstrip()+"\n"+anchor))
PY
python3 - <<'PY'
from pathlib import Path
p = Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
def edit(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
def frame(t):
    return t.replace("vmGui","vmFrame").replace("VmGui","VmFrame").replace("VM_GUI_BOOT","VM_FRAME_BOOT").replace("VM_GUI_STAGE","VM_FRAME_STAGE").replace("vm_gui_boot","vm_frame_boot").replace("vm_gui_staged","vm_frame_staged")
a=s.index("    private val vmGuiArchiveBytes =")
b=s.index("    private val vmWineArchiveBytes =",a)
section=frame(s[a:b])
section=section.replace("434050422L","434049573L").replace("3824e968dd5982d2e2a8c482cb154f97e375810c71aafd6748252289862ed8c9","fe5972bee6bd315fd90f717027e937e0a257dd7bf380fd2e3fe349c43fb4797e")
section=section.replace("vm-wine-gui-baseline-8","vm-wine-frame-baseline-8").replace("fixed-wine-win64-gui-research.zip","fixed-wine-win64-frame-research.zip").replace("qemu-gui-fixed-","qemu-frame-fixed-")
section=section.replace("WINE GUI VM","WINE FRAME VM").replace("native TCG Xvfb offline diagnostic","native TCG offline frame diagnostic")
def sub(old,new):
    global section
    assert section.count(old)==1,old
    section=section.replace(old,new)
sub("private fun testFixedVmFrameBoot(): String {","private fun testFixedVmFrameBoot(): Pair<String, ByteArray?> {")
sub('"PLAYFORGE_VM_X11_PIXEL_READBACK_OK", "PLAYFORGE_VM_WIN64_GUI_EXIT_OK"','"PLAYFORGE_VM_X11_PIXEL_READBACK_OK", "PLAYFORGE_VM_FRAME_CAPTURE_OK", "PLAYFORGE_VM_WIN64_GUI_EXIT_OK"')
sub('            return "WINE FRAME VM BOOT — native TCG offline frame diagnostic\\n" +\n                (if (ok)', '            val png = if (ok) decodeFixedWineFrame(lines) else null\n            val safeReport = lines.filterNot { it.startsWith("PLAYFORGE_FRAME_V1") }.joinToString("\\n")\n            return Pair("WINE FRAME VM BOOT — native TCG offline frame diagnostic\\n" +\n                (if (ok)')
sub('report.takeLast(20000)', 'safeReport.takeLast(20000)')
sub('Wine 8.0 guest-local Xvfb and fixed GDI pixel diagnostic only. No external EXE, disk, network, Android display transport, GPU acceleration or policy changes."','Wine 8.0 fixed static frame only. No external EXE, disk, network, live input, GPU acceleration or policy changes." +\n                "\\nPLAYFORGE_ANDROID_FRAME_DECODE_OK: " + (png != null), png)')
sub('return "WINE FRAME VM BOOT — native TCG offline frame diagnostic\\nPLAYFORGE_ANDROID_VM_FRAME_BOOT_FAILED: " +\n                (error.message ?: error.javaClass.simpleName)','return Pair("WINE FRAME VM BOOT — native TCG offline frame diagnostic\\nPLAYFORGE_ANDROID_VM_FRAME_BOOT_FAILED: " +\n                (error.message ?: error.javaClass.simpleName), null)')
helper=r'''    // Fixed RGB24 protocol: validate a single bounded frame before constructing a bitmap.
    private fun decodeFixedWineFrame(lines: List<String>): ByteArray {
        val frames = lines.filter { it.startsWith("PLAYFORGE_FRAME_V1") }
        check(frames.size == 1 && frames[0].length <= 5600) { "Invalid frame count or length" }
        val line = frames[0]
        check(lines.indexOf("PLAYFORGE_VM_X11_PIXEL_READBACK_OK") < lines.indexOf(line) &&
            lines.indexOf(line) < lines.indexOf("PLAYFORGE_VM_FRAME_CAPTURE_OK")) { "Invalid frame ordering" }
        val m = Regex("""PLAYFORGE_FRAME_V1 320 240 RGB24 ([a-f0-9]{64}) ([1-9][0-9]{0,3}) ([A-Za-z0-9+/]+={0,2})""").matchEntire(line)
            ?: error("Invalid frame header")
        val packed = java.util.Base64.getDecoder().decode(m.groupValues[3])
        check(packed.size in 1..4096 && packed.size == m.groupValues[2].toInt() &&
            java.util.Base64.getEncoder().encodeToString(packed) == m.groupValues[3]) { "Invalid compressed frame" }
        // One extra byte makes overlong expansion a hard failure, not a truncation.
        val rgb = ByteArray(230401)
        val inflater = java.util.zip.Inflater()
        var n = 0
        try {
            inflater.setInput(packed)
            while (!inflater.finished() && n < rgb.size) {
                val count = inflater.inflate(rgb, n, rgb.size - n)
                n += count
                if (count == 0 && !inflater.finished()) error("Incomplete frame stream")
            }
            check(inflater.finished() && inflater.remaining == 0 && n == 230400) { "Invalid expanded frame size or trailing data" }
        } finally { inflater.end() }
        val raw = rgb.copyOf(230400)
        check(candidateComponentHash(java.io.ByteArrayInputStream(raw), 230400L) == m.groupValues[1]) { "Frame SHA256 mismatch" }
        val colors = IntArray(320 * 240) { i ->
            val j = i * 3
            (0xff shl 24) or ((raw[j].toInt() and 255) shl 16) or
                ((raw[j + 1].toInt() and 255) shl 8) or (raw[j + 2].toInt() and 255)
        }
        fun pixel(x: Int, y: Int): Int = colors[y * 320 + x] and 0xffffff
        check(pixel(30,30) == 0xff0000 && pixel(55,50) == 0xff0000 &&
            pixel(80,30) == 0x00ff00 && pixel(105,50) == 0x00ff00 &&
            pixel(150,150) == 0) { "Frame color readback mismatch" }
        val bitmap = android.graphics.Bitmap.createBitmap(colors, 320, 240, android.graphics.Bitmap.Config.ARGB_8888)
        try {
            val out = java.io.ByteArrayOutputStream()
            check(bitmap.compress(android.graphics.Bitmap.CompressFormat.PNG, 100, out))
            check(out.size() in 1..400000) { "PNG exceeds fixed budget" }
            return out.toByteArray()
        } finally { bitmap.recycle() }
    }

'''
helper=helper.replace("\n    ","\n")
s=s[:a]+helper+section+s[a:]
edit("    private val vmGuiReviewRequest = 7216","    private val vmGuiReviewRequest = 7216\n    private val vmFrameReviewRequest = 7217")
assert s.count("= 7217")==1
edit("&& requestCode != vmGuiReviewRequest) return","&& requestCode != vmGuiReviewRequest && requestCode != vmFrameReviewRequest) return")
edit("                    vmGuiReviewRequest -> importVmGuiReview(uri)","                    vmGuiReviewRequest -> importVmGuiReview(uri)\n                    vmFrameReviewRequest -> importVmFrameReview(uri)")
edit('"importVmGuiReview", "testFixedVmGuiBoot",','"importVmGuiReview", "testFixedVmGuiBoot", "importVmFrameReview", "testFixedVmFrameBoot",')
edit('|| call.method == "importVmGuiReview") {','|| call.method == "importVmGuiReview" || call.method == "importVmFrameReview") {')
edit('                            "importVmGuiReview" -> vmGuiReviewRequest','                            "importVmGuiReview" -> vmGuiReviewRequest\n                            "importVmFrameReview" -> vmFrameReviewRequest')
a=s.index('                if (call.method == "testFixedVmGuiBoot") {')
b=s.index('                if (call.method == "testFixedVmWineBoot")',a)
dispatch=frame(s[a:b]).replace("Wine GUI VM / اختبار الرسوميات","Wine Frame VM / اختبار عرض الصورة").replace("Fixed Wine 8.0 Xvfb pixel readback test","Fixed Wine 8.0 captured frame test")
old='result.success(mapOf("status" to "vm_frame_boot", "message" to report))'
assert dispatch.count(old)==1
dispatch=dispatch.replace(old,'result.success(mapOf("status" to "vm_frame_boot", "message" to report.first, "framePng" to report.second))')
s=s[:a]+dispatch+s[a:]
assert s.count('libplayforge_qemu_fixed_sync.so')==4
assert s.count('env["PLAYFORGE_FIXED_SYNC_IO"] = "1"')==1
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
text=ui.read_text()
text="import 'dart:typed_data';\n"+text
anchor="          const SizedBox(height: 12),\n          Card(child: ExpansionTile(\n            leading: const Icon(Icons.build),"
assert text.count(anchor)==1
cards='''          Card(child: ListTile(
            leading: const Icon(Icons.folder_open),
            title: Text(t('استيراد حزمة عرض الصورة', 'Import Wine frame archive')),
            subtitle: Text(t('اختر fixed-wine-win64-frame-research.zip دون فك الضغط.', 'Select the original frame ZIP without unpacking.')),
            trailing: _x11Operation == 'importVmFrameReview' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
            onTap: _busy ? null : () => _x11('importVmFrameReview'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.desktop_windows),
            title: Text(t('عرض صورة Windows التجريبية', 'Display captured Windows frame')),
            subtitle: Text(t('صورة حقيقية ثابتة من الضيف، دون بث أو تحكم باللمس.', 'Actual static guest frame; no streaming or touch input.')),
            trailing: _x11Operation == 'testFixedVmFrameBoot' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testFixedVmFrameBoot'),
          )),
'''
text=text.replace(anchor,cards.rstrip()+"\n"+anchor)
old="    final elapsed = _lastDiagnosticDuration;\n    return Card(child: Padding("
assert text.count(old)==1
text=text.replace(old,"    final elapsed = _lastDiagnosticDuration;\n    final frame = _x11Result!['framePng'];\n    return Card(child: Padding(")
old="          if (elapsed != null)\n            Text("
assert text.count(old)==1
text=text.replace(old,'''          if (frame is Uint8List && frame.isNotEmpty && frame.length <= 400000) ...[
            Text(t('الصورة الملتقطة من Windows — 320 × 240', 'Captured Windows frame — 320 × 240')),
            const SizedBox(height: 8),
            Center(child: SizedBox(width: 480, child: Image.memory(frame, fit: BoxFit.contain, filterQuality: FilterQuality.none))),
            const SizedBox(height: 8),
          ],
          if (elapsed != null)
            Text(''')
ui.write_text(text)
PY
python3 - <<'PY'
from pathlib import Path
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
def edit(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
def sequence(t):
    return t.replace("vmFrame","vmSequence").replace("VmFrame","VmSequence").replace("VM_FRAME_BOOT","VM_SEQUENCE_BOOT").replace("VM_FRAME_STAGE","VM_SEQUENCE_STAGE").replace("vm_frame_boot","vm_sequence_boot").replace("vm_frame_staged","vm_sequence_staged")
a=s.index("    private val vmFrameArchiveBytes =")
b=s.index("    private val vmGuiArchiveBytes =",a)
section=sequence(s[a:b])
section=section.replace("434049573L","434093798L").replace("fe5972bee6bd315fd90f717027e937e0a257dd7bf380fd2e3fe349c43fb4797e","bb4f3d681e4208982b2a0bca255c03d916cefaf6e108658b88a692a28aad6e3e")
section=section.replace("vm-wine-frame-baseline-8","vm-wine-sequence-baseline-8").replace("fixed-wine-win64-frame-research.zip","fixed-wine-win64-sequence-research.zip").replace("qemu-frame-fixed-","qemu-sequence-fixed-")
section=section.replace("WINE FRAME VM","WINE SEQUENCE VM").replace("native TCG offline frame diagnostic","native TCG offline sequence diagnostic")
def sub(old,new):
    global section
    assert section.count(old)==1,old
    section=section.replace(old,new)
sub("Pair<String, ByteArray?>","Pair<String, List<ByteArray>?>")
sub("PLAYFORGE_VM_FRAME_CAPTURE_OK","PLAYFORGE_VM_FRAME_SEQUENCE_OK")
sub("decodeFixedWineFrame(lines)","decodeFixedWineSequence(lines)")
sub('it.startsWith("PLAYFORGE_FRAME_V1")','it.startsWith("PLAYFORGE_SEQUENCE_")')
sub("PLAYFORGE_ANDROID_FRAME_DECODE_OK: ","PLAYFORGE_ANDROID_SEQUENCE_DECODE_OK: ")
sub("Wine 8.0 fixed static frame only.","Wine 8.0 fixed four-frame replay only.")
helper=r'''    private fun decodeFixedWineSequence(lines: List<String>): List<ByteArray> {
        val records = lines.filter { it.startsWith("PLAYFORGE_SEQUENCE_") }
        check(records.size == 6 && records.first() == "PLAYFORGE_SEQUENCE_BEGIN_V1 4" &&
            records.last() == "PLAYFORGE_SEQUENCE_END_V1 4") { "Invalid sequence envelope" }
        check(lines.indexOf("PLAYFORGE_VM_X11_PIXEL_READBACK_OK") < lines.indexOf(records.first()) &&
            lines.indexOf(records.last()) < lines.indexOf("PLAYFORGE_VM_FRAME_SEQUENCE_OK")) { "Invalid sequence ordering" }
        val seen = mutableSetOf<String>()
        val palette = listOf(0xff0000 to 0x00ff00, 0x0000ff to 0xffff00,
            0xffff00 to 0xff00ff, 0x00ffff to 0xffffff)
        return records.subList(1,5).mapIndexed { seq, line ->
            check(line.length <= 5600) { "Frame record too long" }
            val m = Regex("""PLAYFORGE_SEQUENCE_FRAME_V1 ([0-3]) 320 240 RGB24 ([a-f0-9]{64}) ([1-9][0-9]{0,3}) ([A-Za-z0-9+/]+={0,2})""").matchEntire(line)
                ?: error("Invalid sequence frame")
            check(m.groupValues[1].toInt() == seq && seen.add(m.groupValues[2])) { "Duplicate or out-of-order frame" }
            val packed = java.util.Base64.getDecoder().decode(m.groupValues[4])
            check(packed.size in 1..4096 && packed.size == m.groupValues[3].toInt() &&
                java.util.Base64.getEncoder().encodeToString(packed) == m.groupValues[4]) { "Invalid compressed frame" }
            val rgb = ByteArray(230401)
            val inflater = java.util.zip.Inflater()
            var n = 0
            try {
                inflater.setInput(packed)
                while (!inflater.finished() && n < rgb.size) {
                    val count = inflater.inflate(rgb, n, rgb.size - n)
                    n += count
                    if (count == 0 && !inflater.finished()) error("Incomplete frame stream")
                }
                check(inflater.finished() && inflater.remaining == 0 && n == 230400) { "Invalid expanded frame size" }
            } finally { inflater.end() }
            val raw = rgb.copyOf(230400)
            check(candidateComponentHash(java.io.ByteArrayInputStream(raw), 230400L) == m.groupValues[2]) { "Frame SHA256 mismatch" }
            val colors = IntArray(320 * 240) { i ->
                val j = i * 3
                (0xff shl 24) or ((raw[j].toInt() and 255) shl 16) or
                    ((raw[j + 1].toInt() and 255) shl 8) or (raw[j + 2].toInt() and 255)
            }
            fun pixel(x: Int, y: Int): Int = colors[y * 320 + x] and 0xffffff
            val (left,right) = palette[seq]
            check(pixel(30,30) == left && pixel(55,50) == left &&
                pixel(80,30) == right && pixel(105,50) == right &&
                pixel(150,150) == 0) { "Frame color readback mismatch" }
            val bitmap = android.graphics.Bitmap.createBitmap(colors, 320, 240, android.graphics.Bitmap.Config.ARGB_8888)
            try {
                val out = java.io.ByteArrayOutputStream()
                check(bitmap.compress(android.graphics.Bitmap.CompressFormat.PNG, 100, out))
                check(out.size() in 1..400000) { "PNG exceeds fixed budget" }
                out.toByteArray()
            } finally { bitmap.recycle() }
        }
    }

'''
helper=helper.replace("\n    ","\n")
insert=s.index("    // Fixed RGB24 protocol: validate a single bounded frame")
s=s[:insert]+helper+section+s[insert:]
edit("    private val vmFrameReviewRequest = 7217","    private val vmFrameReviewRequest = 7217\n    private val vmSequenceReviewRequest = 7218")
assert s.count("= 7218")==1
edit("&& requestCode != vmFrameReviewRequest) return","&& requestCode != vmFrameReviewRequest && requestCode != vmSequenceReviewRequest) return")
edit("                    vmFrameReviewRequest -> importVmFrameReview(uri)","                    vmFrameReviewRequest -> importVmFrameReview(uri)\n                    vmSequenceReviewRequest -> importVmSequenceReview(uri)")
edit('"importVmFrameReview", "testFixedVmFrameBoot",','"importVmFrameReview", "testFixedVmFrameBoot", "importVmSequenceReview", "testFixedVmSequenceBoot",')
edit('|| call.method == "importVmFrameReview") {','|| call.method == "importVmFrameReview" || call.method == "importVmSequenceReview") {')
edit('                            "importVmFrameReview" -> vmFrameReviewRequest','                            "importVmFrameReview" -> vmFrameReviewRequest\n                            "importVmSequenceReview" -> vmSequenceReviewRequest')
a=s.index('                if (call.method == "testFixedVmFrameBoot") {')
b=s.index('                if (call.method == "testFixedVmGuiBoot")',a)
dispatch=sequence(s[a:b]).replace("Wine Frame VM / اختبار عرض الصورة","Wine Sequence VM / اختبار الإطارات").replace("Fixed Wine 8.0 captured frame test","Fixed Wine 8.0 four-frame replay test").replace('"framePng" to report.second','"sequencePngs" to report.second')
s=s[:a]+dispatch+s[a:]
assert s.count('libplayforge_qemu_fixed_sync.so')==5
assert s.count('env["PLAYFORGE_FIXED_SYNC_IO"] = "1"')==1
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
text=ui.read_text()
text="import 'dart:async';\n"+text
anchor="          const SizedBox(height: 12),\n          Card(child: ExpansionTile(\n            leading: const Icon(Icons.build),"
assert text.count(anchor)==1
cards='''          Card(child: ListTile(
            leading: const Icon(Icons.folder_open),
            title: Text(t('استيراد حزمة الإطارات المتتابعة', 'Import Wine sequence archive')),
            subtitle: Text(t('اختر fixed-wine-win64-sequence-research.zip دون فك الضغط.', 'Select the original sequence ZIP without unpacking.')),
            trailing: _x11Operation == 'importVmSequenceReview' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
            onTap: _busy ? null : () => _x11('importVmSequenceReview'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.desktop_windows),
            title: Text(t('اختبار عرض إطارات Windows المتتابعة', 'Test Windows frame sequence')),
            subtitle: Text(t('أربعة إطارات حقيقية مع إعادة عرض بعد اكتمال الاختبار، وليس بثا حيا.', 'Four actual guest frames with replay after validation; not live streaming.')),
            trailing: _x11Operation == 'testFixedVmSequenceBoot' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testFixedVmSequenceBoot'),
          )),
'''
text=text.replace(anchor,cards.rstrip()+"\n"+anchor)
old="    final frame = _x11Result!['framePng'];"
assert text.count(old)==1
text=text.replace(old,old+"\n    final sequence = _x11Result!['sequencePngs'];")
old="          if (frame is Uint8List && frame.isNotEmpty && frame.length <= 400000) ...["
assert text.count(old)==1
text=text.replace(old,'''          if (sequence is List && sequence.length == 4 &&
              sequence.every((f) => f is Uint8List && f.isNotEmpty && f.length <= 400000))
            _VerifiedFrameReplay(frames: sequence.cast<Uint8List>(),
                label: t('إعادة عرض الإطارات', 'Replay frames')),
'''+old)
text+=r'''
class _VerifiedFrameReplay extends StatefulWidget {
  const _VerifiedFrameReplay({required this.frames, required this.label});
  final List<Uint8List> frames;
  final String label;
  @override
  State<_VerifiedFrameReplay> createState() => _VerifiedFrameReplayState();
}

class _VerifiedFrameReplayState extends State<_VerifiedFrameReplay> {
  int _index = 0;
  Timer? _timer;
  void _replay() {
    _timer?.cancel();
    setState(() => _index = 0);
    _timer = Timer.periodic(const Duration(milliseconds: 700), (timer) {
      if (!mounted || _index >= 3) {
        timer.cancel();
        return;
      }
      setState(() => _index++);
      if (_index == 3) timer.cancel();
    });
  }
  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }
  @override
  Widget build(BuildContext context) => Column(children: [
    Center(child: SizedBox(width: 480, child: Image.memory(
      widget.frames[_index], fit: BoxFit.contain, filterQuality: FilterQuality.none,
      gaplessPlayback: true))),
    Text('${_index + 1} / 4'),
    TextButton(onPressed: _replay, child: Text(widget.label)),
  ]);
}
'''
ui.write_text(text)
PY
python3 - <<'PY'
from pathlib import Path
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
def edit(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
a=s.index("    private fun decodeFixedWineSequence(")
b=s.index("    private val vmSequenceArchiveBytes =",a)
dec=s[a:b]
start=dec.index("return records.subList(1,5).mapIndexed { seq, line ->")
tail=dec[start:]
body_start=tail.index("\n")
body_end=tail.rfind("} finally { bitmap.recycle() }")+len("} finally { bitmap.recycle() }")
assert body_end>body_start and tail[body_end:].split()==["}","}"]
body=tail[body_start:body_end]
assert body.count("try {\n")>=2
marker="val bitmap = android.graphics.Bitmap.createBitmap"
k=body.index(marker)
body=body[:k]+body[k:].replace("try {","return try {",1)
pal_start=dec.index("val palette = listOf(")
pal=dec[pal_start:start].strip()
prefix=dec[:pal_start]
newdec=prefix+"return records.subList(1,5).mapIndexed { seq, line -> decodeFixedSequenceFrame(seq, line, seen) }\n    }\n\n    private fun decodeFixedSequenceFrame(seq: Int, line: String, seen: MutableSet<String>): ByteArray {\n        "+pal+body+"\n    }\n\n"
s=s[:a]+newdec+s[b:]
helper=r'''    @Volatile private var liveFrameSession: LiveFrameSession? = null

    private inner class LiveFrameSession {
        @Volatile var cancelled = false
        private val pending = mutableListOf<ByteArray>()
        private var delivered = 0
        private val seen = mutableSetOf<String>()
        private val line = java.io.ByteArrayOutputStream()
        private var pixelReady = false
        private var begun = false
        private var ended = false

        // Reader thread owns protocol state; polling only consumes the bounded PNG queue.
        fun accept(buf: ByteArray, count: Int) {
            for (i in 0 until count) {
                val value = buf[i].toInt() and 255
                if (value == 10) {
                    val record = line.toString("UTF-8").replace(Regex("\u001b\\[[0-?]*[ -/]*[@-~]"), "").replace("\r", "")
                    line.reset()
                    when {
                        record == "PLAYFORGE_VM_X11_PIXEL_READBACK_OK" -> {
                            check(!pixelReady)
                            pixelReady = true
                        }
                        record == "PLAYFORGE_SEQUENCE_BEGIN_V1 4" -> {
                            check(pixelReady && !begun && !ended)
                            begun = true
                        }
                        record.startsWith("PLAYFORGE_SEQUENCE_FRAME_V1") -> {
                            check(begun && !ended && !cancelled)
                            val seq = synchronized(this) { pending.size }
                            check(seq in 0..3)
                            val png = decodeFixedSequenceFrame(seq, record, seen)
                            synchronized(this) {
                                check(pending.size == seq && !cancelled)
                                pending.add(png)
                            }
                        }
                        record == "PLAYFORGE_SEQUENCE_END_V1 4" -> {
                            check(begun && !ended && synchronized(this) { pending.size == 4 })
                            ended = true
                        }
                        record.startsWith("PLAYFORGE_SEQUENCE_") -> error("Invalid live sequence record")
                    }
                } else {
                    check(line.size() < 8192) { "Live record exceeds byte budget" }
                    line.write(value)
                }
            }
        }

        @Synchronized fun poll(): Map<String, Any> {
            if (cancelled || delivered >= pending.size) return mapOf("status" to "waiting")
            val index = delivered++
            return mapOf("status" to "frame", "index" to index, "framePng" to pending[index], "guestRunning" to true)
        }

        @Synchronized fun deliveredCount(): Int = delivered
    }

'''
helper=helper.replace("\n    ","\n")
pos=s.index("    private fun decodeFixedWineSequence(")
s=s[:pos]+helper+s[pos:]
edit("    private fun testFixedVmSequenceBoot(): Pair<String, List<ByteArray>?> {",
     "    private fun testFixedVmSequenceBoot(): Pair<String, List<ByteArray>?> {\n        return testFixedVmSequenceBoot(null)\n    }\n\n    private fun testFixedVmSequenceBoot(live: LiveFrameSession?): Pair<String, List<ByteArray>?> {")
a=s.index("    private fun testFixedVmSequenceBoot(live:")
b=s.index("    // Fixed RGB24 protocol:",a)
boot=s[a:b]
def sub(old,new):
    global boot
    assert boot.count(old)==1,old
    boot=boot.replace(old,new)
sub('check(linuxBootForeground && linuxBootProcess == null) { "App not in foreground" }',
    'check(linuxBootForeground && linuxBootProcess == null && live?.cancelled != true) { "App not in foreground or live test cancelled" }')
sub("output.write(buf, 0, n)","output.write(buf, 0, n)\n                            live?.accept(buf, n)")
sub("} catch (_: Exception) { readFailed.set(true) }","} catch (_: Exception) { readFailed.set(true); if (live != null) child.destroyForcibly() }")
sub('if (!temperatureOkay()) { stopped = "thermal limit"; break }','if (live?.cancelled == true) { stopped = "live test cancelled"; break }\n                if (!temperatureOkay()) { stopped = "thermal limit"; break }')
sub("val ok = finished && exit == 0","val ok = live?.cancelled != true && finished && exit == 0")
s=s[:a]+boot+s[b:]
edit("    override fun onStop() {\n        synchronized(linuxBootLock) {","    override fun onStop() {\n        liveFrameSession?.cancelled = true\n        synchronized(linuxBootLock) {")
edit('"importVmSequenceReview", "testFixedVmSequenceBoot",','"importVmSequenceReview", "testFixedVmSequenceBoot", "testFixedVmLiveBoot", "pollFixedVmLiveFrame", "cancelFixedVmLiveBoot",')
a=s.index('                if (call.method == "testFixedVmSequenceBoot") {')
b=s.index('                if (call.method == "testFixedVmFrameBoot")',a)
dispatch=s[a:b]
live=dispatch.replace('"testFixedVmSequenceBoot"','"testFixedVmLiveBoot"').replace("Wine Sequence VM / اختبار الإطارات","Wine Live VM / اختبار العرض المباشر").replace("Fixed Wine 8.0 four-frame replay test","Fixed Wine 8.0 bounded live frame test")
assert live.count("val report = try { testFixedVmSequenceBoot() }")==1
live=live.replace("                                Thread {\n                                    val report = try { testFixedVmSequenceBoot() }",'''                                val session = LiveFrameSession()
                                liveFrameSession = session
                                Thread {
                                    val report = try { testFixedVmSequenceBoot(session) }''')
live=live.replace('finally { wineCandidateBusy.set(false) }', 'catch (error: Exception) { Pair("Live diagnostic failed: " + (error.message ?: error.javaClass.simpleName), null) }')
old='result.success(mapOf("status" to "vm_sequence_boot", "message" to report.first, "sequencePngs" to report.second))'
assert live.count(old)==1
live=live.replace(old,'''val count = session.deliveredCount()
                                        val ok = report.second != null && count == 4 && !session.cancelled
                                        liveFrameSession = null
                                        wineCandidateBusy.set(false)
                                        result.success(mapOf("status" to "vm_live_boot",
                                            "message" to report.first + "\\nPLAYFORGE_ANDROID_VM_LIVE_DELIVERY_OK: " + ok +
                                                "\\nFrames delivered while QEMU running: " + count + "/4",
                                            "sequencePngs" to report.second))''')
methods=r'''                if (call.method == "pollFixedVmLiveFrame") {
                    val session = liveFrameSession
                    val response = synchronized(linuxBootLock) {
                        if (session != null && linuxBootForeground && linuxBootProcess?.isAlive == true)
                            session.poll()
                        else mapOf("status" to "waiting")
                    }
                    result.success(response)
                    return@setMethodCallHandler
                }
                if (call.method == "cancelFixedVmLiveBoot") {
                    val session = liveFrameSession
                    if (session != null) {
                        session.cancelled = true
                        synchronized(linuxBootLock) { linuxBootProcess?.destroyForcibly() }
                    }
                    result.success(mapOf("status" to "cancelled"))
                    return@setMethodCallHandler
                }
'''
s=s[:a]+methods+live+s[a:]
assert s.count('libplayforge_qemu_fixed_sync.so')==5
assert s.count('env["PLAYFORGE_FIXED_SYNC_IO"] = "1"')==1
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
text=ui.read_text()
def ue(old,new):
    global text
    assert text.count(old)==1,old
    text=text.replace(old,new)
ue("  String? _x11Operation;","  String? _x11Operation;\n  Uint8List? _liveFrame;\n  int _liveFrameIndex = -1;")
ue("    final stopwatch = Stopwatch()..start();","    final stopwatch = Stopwatch()..start();\n    final isLive = operation == 'testFixedVmLiveBoot';\n    Timer? liveTimer;\n    bool liveActive = true;\n    bool polling = false;")
ue("      _x11Operation = operation;","      _x11Operation = operation;\n      _liveFrame = null;\n      _liveFrameIndex = -1;")
ue("      final result = await RuntimeBridge.x11(operation);",'''      if (isLive) {
        liveTimer = Timer.periodic(Duration(milliseconds: operation == 'testFixedVmPacedBoot' ? 10 : 150), (timer) async {
          if (!mounted || !liveActive) { timer.cancel(); return; }
          if (polling) return;
          polling = true;
          try {
            final packet = await RuntimeBridge.x11('pollFixedVmLiveFrame');
            final frame = packet['framePng'];
            final index = packet['index'];
            if (mounted && liveActive && packet['guestRunning'] == true &&
                index is int && index == _liveFrameIndex + 1 && index < 4 &&
                frame is Uint8List && frame.isNotEmpty && frame.length <= 400000) {
              setState(() { _liveFrame = frame; _liveFrameIndex = index; });
            }
          } catch (_) {
            // Final native report is authoritative; polling errors cannot create a success marker.
          } finally { polling = false; }
        });
      }
      final result = await RuntimeBridge.x11(operation);''')
ue("      if (mounted) {\n        stopwatch.stop();","      liveActive = false;\n      liveTimer?.cancel();\n      if (mounted) {\n        stopwatch.stop();")
ue("          if (_x11Result != null) _diagnosticReport(),",'''          if (_x11Operation == 'testFixedVmLiveBoot') Card(child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(children: [
              Text(t('عرض الإطارات أثناء تشغيل النظام الضيف', 'Frames while guest is running')),
              if (_liveFrame != null) ...[
                Center(child: SizedBox(width: 480, child: Image.memory(
                  _liveFrame!, fit: BoxFit.contain, filterQuality: FilterQuality.none,
                  gaplessPlayback: true))),
                Text('FRAME ${_liveFrameIndex + 1} / 4'),
              ] else Text(t('بانتظار أول إطار', 'Waiting for first frame')),
              TextButton(onPressed: () async {
                try { await RuntimeBridge.x11('cancelFixedVmLiveBoot'); }
                catch (error) { if (mounted) setState(() => _error = error.toString()); }
              }, child: Text(t('إيقاف الاختبار', 'Stop test'))),
            ]),
          )),
          if (_x11Result != null) _diagnosticReport(),''')
anchor="          const SizedBox(height: 12),\n          Card(child: ExpansionTile(\n            leading: const Icon(Icons.build),"
assert text.count(anchor)==1
card='''          Card(child: ListTile(
            leading: const Icon(Icons.play_arrow),
            title: Text(t('اختبار عرض Windows المباشر', 'Test live Windows frames')),
            subtitle: Text(t('يستخدم حزمة الإطارات السابقة؛ أربعة إطارات فقط أثناء التشغيل.', 'Uses existing sequence archive; four bounded frames during execution.')),
            trailing: _x11Operation == 'testFixedVmLiveBoot' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testFixedVmLiveBoot'),
          )),
'''
text=text.replace(anchor,card.rstrip()+"\n"+anchor)
ue("      if (mounted) {\n        setState(() => _x11Result = result);\n      }","      if (mounted) {\n        if (isLive) {\n          liveActive = false;\n          final prior = result['message']?.toString() ?? '';\n          result['message'] = '$prior\\nFrames accepted by Flutter: ${_liveFrameIndex + 1}/4';\n        }\n        setState(() => _x11Result = result);\n      }")
ui.write_text(text)
PY
python3 - <<'PY'
from pathlib import Path
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
def edit(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
def pointer(t):
    return t.replace("vmSequence","vmPointer").replace("VmSequence","VmPointer").replace("VM_SEQUENCE_STAGE","VM_POINTER_STAGE").replace("vm_sequence_staged","vm_pointer_staged").replace("vm_sequence_boot","vm_pointer_boot")
a=s.index("    private val vmSequenceArchiveBytes =")
b=s.index("    private fun testFixedVmSequenceBoot()",a)
section=pointer(s[a:b])
section=section.replace("434093798L","434131607L").replace("bb4f3d681e4208982b2a0bca255c03d916cefaf6e108658b88a692a28aad6e3e","6d0fcb1b9b3d99807bb33d9a0daabd04dbef79e23cc3846645d2a471e7ee2785")
section=section.replace("vm-wine-sequence-baseline-8","vm-wine-pointer-baseline-8").replace("fixed-wine-win64-sequence-research.zip","fixed-wine-win64-pointer-research.zip").replace("WINE SEQUENCE VM","WINE POINTER VM")
assert "434131607L" in section and 'entries.size == 9' in section and 'pins.keys == vmPointerMembers' in section
helper=r'''    private fun verifyFixedPointerReport(lines: List<String>): Boolean {
        val clicks = (1..3).map { "PLAYFORGE_VM_POINTER_CLICK_OK_" + it }
        val requests = listOf("PLAYFORGE_VM_POINTER_REQUEST 1 60 60",
            "PLAYFORGE_VM_POINTER_REQUEST 2 160 60", "PLAYFORGE_VM_POINTER_REQUEST 3 60 100")
        if (lines.filter { it.startsWith("PLAYFORGE_VM_POINTER_CLICK_OK") } != clicks ||
            lines.filter { it.startsWith("PLAYFORGE_VM_POINTER_REQUEST") } != requests) return false
        val frames = lines.filter { it.startsWith("PLAYFORGE_SEQUENCE_FRAME_V1 ") }
        if (frames.size != 4) return false
        val markers = listOf("PLAYFORGE_VM_PE64_ARITHMETIC_OK","PLAYFORGE_VM_XTEST_OK",
            "PLAYFORGE_VM_X11_PIXEL_READBACK_OK","PLAYFORGE_SEQUENCE_BEGIN_V1 4",
            frames[0], requests[0], clicks[0], frames[1], requests[1], clicks[1],
            frames[2], requests[2], clicks[2], frames[3], "PLAYFORGE_SEQUENCE_END_V1 4",
            "PLAYFORGE_VM_FRAME_SEQUENCE_OK","PLAYFORGE_VM_POINTER_PIXEL_RESPONSE_OK",
            "PLAYFORGE_VM_WIN64_GUI_EXIT_OK")
        return markers.all { m -> lines.count { it == m } == 1 } &&
            markers.map { lines.indexOf(it) }.zipWithNext().all { (left,right) -> left < right }
    }

'''
helper=helper.replace("\n    ","\n")
pos=s.index("    @Volatile private var liveFrameSession:")
s=s[:pos]+section+helper+s[pos:]
edit("    private fun testFixedVmSequenceBoot(live: LiveFrameSession?): Pair<String, List<ByteArray>?> {",
     "    private fun testFixedVmPointerBoot(): Pair<String, List<ByteArray>?> = testFixedVmSequenceBoot(null, true)\n\n    private fun testFixedVmSequenceBoot(live: LiveFrameSession?, pointer: Boolean = false): Pair<String, List<ByteArray>?> {")
a=s.index("    private fun testFixedVmSequenceBoot(live:")
b=s.index("    // Fixed RGB24 protocol:",a)
boot=s[a:b]
def sub(old,new):
    global boot
    assert boot.count(old)==1,old
    boot=boot.replace(old,new)
sub("val dir = vmSequenceDir(false)","val dir = if (pointer) vmPointerDir(false) else vmSequenceDir(false)")
sub('val archive = File(dir, "fixed-wine-win64-sequence-research.zip")','val archive = File(dir, if (pointer) "fixed-wine-win64-pointer-research.zip" else "fixed-wine-win64-sequence-research.zip")')
sub("val pin = verifyVmSequenceArchive(archive)","val pin = if (pointer) verifyVmPointerArchive(archive) else verifyVmSequenceArchive(archive)")
assert boot.count("verifyVmSequenceStage(staged, pin)")==2
boot=boot.replace("verifyVmSequenceStage(staged, pin)","if (pointer) verifyVmPointerStage(staged, pin) else verifyVmSequenceStage(staged, pin)")
sub("            verifyVmSequenceArchive(archive)","            if (pointer) verifyVmPointerArchive(archive) else verifyVmSequenceArchive(archive)")
sub("val ok = live?.cancelled != true && finished && exit == 0","val pointerVerified = !pointer || verifyFixedPointerReport(lines)\n            val ok = pointerVerified && live?.cancelled != true && finished && exit == 0")
s=s[:a]+boot+s[b:]
edit("    private val vmSequenceReviewRequest = 7218","    private val vmSequenceReviewRequest = 7218\n    private val vmPointerReviewRequest = 7219")
assert s.count("= 7219")==1
edit("&& requestCode != vmSequenceReviewRequest) return","&& requestCode != vmSequenceReviewRequest && requestCode != vmPointerReviewRequest) return")
edit("                    vmSequenceReviewRequest -> importVmSequenceReview(uri)","                    vmSequenceReviewRequest -> importVmSequenceReview(uri)\n                    vmPointerReviewRequest -> importVmPointerReview(uri)")
edit('"importVmSequenceReview", "testFixedVmSequenceBoot",','"importVmSequenceReview", "testFixedVmSequenceBoot", "importVmPointerReview", "testFixedVmPointerBoot",')
edit('|| call.method == "importVmSequenceReview") {','|| call.method == "importVmSequenceReview" || call.method == "importVmPointerReview") {')
edit('                            "importVmSequenceReview" -> vmSequenceReviewRequest','                            "importVmSequenceReview" -> vmSequenceReviewRequest\n                            "importVmPointerReview" -> vmPointerReviewRequest')
a=s.index('                if (call.method == "testFixedVmSequenceBoot") {')
b=s.index('                if (call.method == "testFixedVmFrameBoot")',a)
dispatch=pointer(s[a:b]).replace("Wine Sequence VM / اختبار الإطارات","Wine Pointer VM / اختبار الفأرة").replace("Fixed Wine 8.0 four-frame replay test","Fixed Wine 8.0 three automated XTest clicks and pixel response")
old='result.success(mapOf("status" to "vm_pointer_boot", "message" to report.first, "sequencePngs" to report.second))'
assert dispatch.count(old)==1
dispatch=dispatch.replace(old,r'''result.success(mapOf("status" to "vm_pointer_boot", "message" to
                                    report.first.replace("WINE SEQUENCE VM BOOT", "WINE POINTER VM BOOT")
                                        .replace("PLAYFORGE_ANDROID_VM_SEQUENCE_BOOT", "PLAYFORGE_ANDROID_VM_POINTER_BOOT") +
                                        "\nPLAYFORGE_ANDROID_VM_POINTER_INPUT_OK: " + (report.second != null) +
                                        "\nVerified automated guest clicks: " + (if (report.second != null) "3/3" else "not verified") +
                                        "\nNo Android touch input was sent.",
                                    "sequencePngs" to report.second))''')
pos=s.index('                if (call.method == "pollFixedVmLiveFrame") {')
s=s[:pos]+dispatch+s[pos:]
assert s.count('libplayforge_qemu_fixed_sync.so')==5
assert s.count('env["PLAYFORGE_FIXED_SYNC_IO"] = "1"')==1
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
text=ui.read_text()
anchor="          const SizedBox(height: 12),\n          Card(child: ExpansionTile(\n            leading: const Icon(Icons.build),"
assert text.count(anchor)==1
cards='''          Card(child: ListTile(
            leading: const Icon(Icons.folder_open),
            title: Text(t('استيراد حزمة اختبار الفأرة', 'Import pointer test archive')),
            subtitle: Text(t('اختر fixed-wine-win64-pointer-research.zip دون فك الضغط.', 'Select the original pointer ZIP without unpacking.')),
            trailing: _x11Operation == 'importVmPointerReview' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
            onTap: _busy ? null : () => _x11('importVmPointerReview'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.mouse),
            title: Text(t('اختبار استجابة Windows للفأرة', 'Test Windows pointer response')),
            subtitle: Text(t('ثلاث نقرات آلية داخل الضيف، مع فحص الإطارات؛ ليس تحكم اللمس بعد.', 'Three automated guest clicks with verified frames; no touch input yet.')),
            trailing: _x11Operation == 'testFixedVmPointerBoot' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testFixedVmPointerBoot'),
          )),
'''
ui.write_text(text.replace(anchor,cards.rstrip()+"\n"+anchor))
PY
python3 - <<'PY'
from pathlib import Path
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
def edit(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
a=s.index("    private val vmPointerArchiveBytes =")
b=s.index("    private fun verifyFixedPointerReport(",a)
section=s[a:b].replace("vmPointer","vmTouch").replace("VmPointer","VmTouch").replace("VM_POINTER_STAGE","VM_TOUCH_STAGE").replace("vm_pointer_staged","vm_touch_staged")
section=section.replace("434131607L","434120483L").replace("6d0fcb1b9b3d99807bb33d9a0daabd04dbef79e23cc3846645d2a471e7ee2785","2cb955aac23130a2d7842c956acb7681f6d3615ed26781b34ba12fd0197e9b3f").replace("vm-wine-pointer-baseline-8","vm-wine-touch-baseline-8").replace("fixed-wine-win64-pointer-research.zip","fixed-wine-win64-touch-research.zip").replace("WINE POINTER VM","WINE TOUCH VM")
assert "434120483L" in section and "pins.keys == vmTouchMembers" in section
s=s[:a]+section+s[a:]
edit("private inner class LiveFrameSession {","private inner class LiveFrameSession(val touch: Boolean = false) {")
edit("    private var ended = false",r'''    private var ended = false
        private var ready = 0
        private val sent = mutableListOf<String>()
        private var tapChild: Process? = null

        @Synchronized fun bind(child: Process) { check(touch && tapChild == null); tapChild = child }

        @Synchronized fun sendTap(seq: Int, x: Int, y: Int): Boolean {
            val child = tapChild ?: return false
            if (!touch || cancelled || !child.isAlive || seq !in 1..3 ||
                ready != seq || sent.size != seq-1 || delivered < seq || pending.size != seq) return false
            val inside = when (seq) {
                1 -> x in 50..129 && y in 50..84
                2 -> x in 150..229 && y in 50..129
                3 -> x in 50..129 && y in 95..129
                else -> false
            }
            if (!inside) return false
            // Exactly three short records maximum, no arbitrary input or shell.
            val record = "PF_TAP_V1 $seq $x $y\n"
            return try {
                child.outputStream.write(record.toByteArray(Charsets.US_ASCII))
                child.outputStream.flush()
                sent.add("$seq $x $y")
                ready = 0
                true
            } catch (_: Exception) {
                cancelled = true
                child.destroyForcibly()
                false
            }
        }

        @Synchronized fun verifyTouch(lines: List<String>): Boolean {
            if (!touch || cancelled || sent.size != 3 || pending.size != 4 || !ended) return false
            val frames = lines.filter { it.startsWith("PLAYFORGE_SEQUENCE_FRAME_V1 ") }
            if (frames.size != 4) return false
            val readies = (1..3).map { "PLAYFORGE_TOUCH_READY_V1 $it" }
            val accepted = sent.map { "PLAYFORGE_TOUCH_ACCEPTED_V1 $it" }
            val requests = sent.map { "PLAYFORGE_VM_POINTER_REQUEST $it" }
            val clicks = (1..3).map { "PLAYFORGE_VM_POINTER_CLICK_OK_$it" }
            if (lines.filter { it.startsWith("PLAYFORGE_TOUCH_READY_V1") } != readies ||
                lines.filter { it.startsWith("PLAYFORGE_TOUCH_ACCEPTED_V1") } != accepted ||
                lines.filter { it.startsWith("PLAYFORGE_VM_POINTER_REQUEST") } != requests ||
                lines.filter { it.startsWith("PLAYFORGE_VM_POINTER_CLICK_OK") } != clicks) return false
            val markers = mutableListOf("PLAYFORGE_VM_PE64_ARITHMETIC_OK","PLAYFORGE_VM_XTEST_OK",
                "PLAYFORGE_VM_X11_PIXEL_READBACK_OK","PLAYFORGE_SEQUENCE_BEGIN_V1 4",frames[0])
            for (i in 0..2) markers.addAll(listOf(readies[i],accepted[i],requests[i],clicks[i],frames[i+1]))
            markers.addAll(listOf("PLAYFORGE_SEQUENCE_END_V1 4","PLAYFORGE_VM_FRAME_SEQUENCE_OK",
                "PLAYFORGE_VM_POINTER_PIXEL_RESPONSE_OK","PLAYFORGE_VM_WIN64_GUI_EXIT_OK"))
            return markers.all { m -> lines.count { it == m } == 1 } &&
                markers.map { lines.indexOf(it) }.zipWithNext().all { (l,r) -> l < r }
        }'''.replace("\n    ","\n"))
edit('                    record == "PLAYFORGE_SEQUENCE_END_V1 4" -> {',r'''                    touch && record.startsWith("PLAYFORGE_TOUCH_READY_V1") -> {
                            synchronized(this) {
                                val seq = sent.size + 1
                                check(begun && !ended && ready == 0 && seq in 1..3 && pending.size == seq &&
                                    record == "PLAYFORGE_TOUCH_READY_V1 $seq")
                                ready = seq
                            }
                        }
                        record == "PLAYFORGE_SEQUENCE_END_V1 4" -> {'''.replace("\n    ","\n"))
edit('        if (cancelled || delivered >= pending.size) return mapOf("status" to "waiting")\n        val index = delivered++\n        return mapOf("status" to "frame", "index" to index, "framePng" to pending[index], "guestRunning" to true)',r'''        if (cancelled || delivered >= pending.size) return mapOf("status" to "waiting", "touchReady" to (if (cancelled) 0 else ready))
            val index = delivered++
            return mapOf("status" to "frame", "index" to index, "framePng" to pending[index], "guestRunning" to true, "touchReady" to ready)'''.replace("\n    ","\n"))
a=s.index("    private fun testFixedVmSequenceBoot(live:")
b=s.index("    // Fixed RGB24 protocol:",a)
boot=s[a:b]
def sub(old,new):
    global boot
    assert boot.count(old)==1,old
    boot=boot.replace(old,new)
sub("val dir = if (pointer) vmPointerDir(false) else vmSequenceDir(false)","val dir = if (live?.touch == true) vmTouchDir(false) else if (pointer) vmPointerDir(false) else vmSequenceDir(false)")
sub('if (pointer) "fixed-wine-win64-pointer-research.zip" else "fixed-wine-win64-sequence-research.zip"','if (live?.touch == true) "fixed-wine-win64-touch-research.zip" else if (pointer) "fixed-wine-win64-pointer-research.zip" else "fixed-wine-win64-sequence-research.zip"')
assert boot.count("if (pointer) verifyVmPointerArchive(archive) else verifyVmSequenceArchive(archive)")==2
boot=boot.replace("if (pointer) verifyVmPointerArchive(archive) else verifyVmSequenceArchive(archive)","if (live?.touch == true) verifyVmTouchArchive(archive) else if (pointer) verifyVmPointerArchive(archive) else verifyVmSequenceArchive(archive)")
assert boot.count("if (pointer) verifyVmPointerStage(staged, pin) else verifyVmSequenceStage(staged, pin)")==2
boot=boot.replace("if (pointer) verifyVmPointerStage(staged, pin) else verifyVmSequenceStage(staged, pin)","if (live?.touch == true) verifyVmTouchStage(staged, pin) else if (pointer) verifyVmPointerStage(staged, pin) else verifyVmSequenceStage(staged, pin)")
sub("child.outputStream.close()","if (live?.touch == true) live.bind(child) else child.outputStream.close()")
sub("val pointerVerified = !pointer || verifyFixedPointerReport(lines)","val pointerVerified = if (live?.touch == true) live.verifyTouch(lines) else !pointer || verifyFixedPointerReport(lines)")
s=s[:a]+boot+s[b:]
edit("    private val vmPointerReviewRequest = 7219","    private val vmPointerReviewRequest = 7219\n    private val vmTouchReviewRequest = 7220")
edit("&& requestCode != vmPointerReviewRequest) return","&& requestCode != vmPointerReviewRequest && requestCode != vmTouchReviewRequest) return")
edit("                    vmPointerReviewRequest -> importVmPointerReview(uri)","                    vmPointerReviewRequest -> importVmPointerReview(uri)\n                    vmTouchReviewRequest -> importVmTouchReview(uri)")
edit('"importVmPointerReview", "testFixedVmPointerBoot",','"importVmPointerReview", "testFixedVmPointerBoot", "importVmTouchReview", "testFixedVmTouchBoot", "sendFixedVmTouchTap",')
edit('|| call.method == "importVmPointerReview") {','|| call.method == "importVmPointerReview" || call.method == "importVmTouchReview") {')
edit('                            "importVmPointerReview" -> vmPointerReviewRequest','                            "importVmPointerReview" -> vmPointerReviewRequest\n                            "importVmTouchReview" -> vmTouchReviewRequest')
a=s.index('                if (call.method == "testFixedVmLiveBoot") {')
b=s.index('                if (call.method == "testFixedVmSequenceBoot")',a)
dispatch=s[a:b].replace('"testFixedVmLiveBoot"','"testFixedVmTouchBoot"').replace("Wine Live VM / اختبار العرض المباشر","Wine Touch VM / اختبار اللمس").replace("Fixed Wine 8.0 bounded live frame test","Fixed Wine 8.0 three manual taps; tap the requested region within 30 seconds").replace("LiveFrameSession()","LiveFrameSession(touch = true)").replace("count == 4","count >= 3").replace('"vm_live_boot"','"vm_touch_boot"').replace("PLAYFORGE_ANDROID_VM_LIVE_DELIVERY_OK","PLAYFORGE_ANDROID_VM_TOUCH_INPUT_OK").replace("Frames delivered while QEMU running: ","Verified frames delivered while QEMU running: ")
assert "testFixedVmSequenceBoot(session)" in dispatch and "touch = true" in dispatch
methods=r'''                if (call.method == "sendFixedVmTouchTap") {
                    val seq = call.argument<Int>("seq")
                    val x = call.argument<Int>("x")
                    val y = call.argument<Int>("y")
                    val session = liveFrameSession
                    val ok = if (seq != null && x != null && y != null && session != null) {
                        synchronized(linuxBootLock) {
                            linuxBootForeground && linuxBootProcess?.isAlive == true && session.sendTap(seq,x,y)
                        }
                    } else false
                    result.success(mapOf("status" to (if (ok) "sent" else "rejected")))
                    return@setMethodCallHandler
                }
'''
s=s[:a]+methods+dispatch+s[a:]
p.write_text(s)
bridge=Path("lib/core/runtime/runtime_bridge.dart")
t=bridge.read_text()
old="static Future<Map<String, dynamic>> x11(String operation) async {\n    final result = await _channel.invokeMapMethod<String, dynamic>(operation);"
assert t.count(old)==1
bridge.write_text(t.replace(old,"static Future<Map<String, dynamic>> x11(String operation, [Map<String, dynamic>? args]) async {\n    final result = await _channel.invokeMapMethod<String, dynamic>(operation, args);"))
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
text=ui.read_text()
def ue(old,new):
    global text
    assert text.count(old)==1,old
    text=text.replace(old,new)
ue("  int _liveFrameIndex = -1;","  int _liveFrameIndex = -1;\n  int _touchReady = 0;\n  int _touchSent = 0;\n  bool _sendingTouch = false;")
ue("final isLive = operation == 'testFixedVmLiveBoot';","final isLive = operation == 'testFixedVmLiveBoot' || operation == 'testFixedVmTouchBoot';")
ue("      _liveFrameIndex = -1;","      _liveFrameIndex = -1;\n      _touchReady = 0;\n      _touchSent = 0;\n      _sendingTouch = false;")
ue("final index = packet['index'];","final index = packet['index'];\n                      final ready = packet['touchReady'];\n                      if (mounted && liveActive && operation == 'testFixedVmTouchBoot' && ready is int && ready >= 0 && ready <= 3) {\n                        setState(() => _touchReady = ready > _touchSent ? ready : 0);\n                      }")
ue("          if (_x11Operation == 'testFixedVmLiveBoot') Card", "          if (_x11Operation == 'testFixedVmLiveBoot' || _x11Operation == 'testFixedVmTouchBoot') Card")
old="""Center(child: SizedBox(width: 480, child: Image.memory(
                  _liveFrame!, fit: BoxFit.contain, filterQuality: FilterQuality.none,
                  gaplessPlayback: true))),"""
new="""Center(child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 480),
                  child: AspectRatio(aspectRatio: 4 / 3,
                    child: LayoutBuilder(builder: (context, bounds) => GestureDetector(
                      behavior: HitTestBehavior.opaque,
                      onTapUp: _x11Operation == 'testFixedVmTouchBoot' &&
                          _touchReady == _liveFrameIndex + 1 && _touchReady > _touchSent &&
                          !_sendingTouch ? (details) => _sendTouch(
                            (details.localPosition.dx * 640 / bounds.maxWidth).floor(),
                            (details.localPosition.dy * 480 / bounds.maxHeight).floor()) : null,
                      child: Image.memory(_liveFrame!, fit: BoxFit.fill,
                          filterQuality: FilterQuality.none, gaplessPlayback: true),
                    )),
                  ),
                )),
                if (_x11Operation == 'testFixedVmTouchBoot')
                  Text(_touchReady == 1 ? t('المس الجزء العلوي من المربع الأيسر', 'Tap upper part of left rectangle') :
                      _touchReady == 2 ? t('المس وسط المربع الأيمن', 'Tap center of right rectangle') :
                      _touchReady == 3 ? t('المس الجزء السفلي من المربع الأيسر', 'Tap lower part of left rectangle') :
                      t('بانتظار الإطار التالي', 'Waiting for next frame')),"""
ue(old,new)
anchor="  Future<void> _testTools() async {"
ue(anchor,r'''  Future<void> _sendTouch(int x, int y) async {
        final seq = _touchReady;
        if (_sendingTouch || seq < 1 || seq > 3 || seq <= _touchSent ||
            _x11Operation != 'testFixedVmTouchBoot') {
          return;
        }
        setState(() => _sendingTouch = true);
        try {
          final packet = await RuntimeBridge.x11('sendFixedVmTouchTap',
              {'seq': seq, 'x': x, 'y': y});
          if (mounted && _x11Operation == 'testFixedVmTouchBoot' && packet['status'] == 'sent') {
            setState(() {
              _touchSent = seq;
              if (_touchReady == seq) _touchReady = 0;
            });
          }
        } catch (error) {
          if (mounted) setState(() => _error = error.toString());
        } finally {
          if (mounted) setState(() => _sendingTouch = false);
        }
      }

'''.replace("\n    ","\n")+anchor)
anchor="          const SizedBox(height: 12),\n          Card(child: ExpansionTile(\n            leading: const Icon(Icons.build),"
assert text.count(anchor)==1
cards='''          Card(child: ListTile(
            leading: const Icon(Icons.folder_open),
            title: Text(t('استيراد حزمة اختبار اللمس', 'Import touch test archive')),
            subtitle: Text(t('اختر fixed-wine-win64-touch-research.zip دون فك الضغط.', 'Select the original touch ZIP without unpacking.')),
            trailing: _x11Operation == 'importVmTouchReview' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
            onTap: _busy ? null : () => _x11('importVmTouchReview'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.touch_app),
            title: Text(t('اختبار التحكم بلمس Windows', 'Test Windows touch input')),
            subtitle: Text(t('المس المواضع المطلوبة ثلاث مرات خلال 30 ثانية لكل نقرة.', 'Tap the requested regions three times, within 30 seconds per tap.')),
            trailing: _x11Operation == 'testFixedVmTouchBoot' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testFixedVmTouchBoot'),
          )),
'''
ui.write_text(text.replace(anchor,cards.rstrip()+"\n"+anchor))
PY
python3 - <<'PY'
from pathlib import Path
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
def edit(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
a=s.index("    private val vmTouchArchiveBytes =")
b=s.index("    private val vmPointerArchiveBytes =",a)
section=s[a:b].replace("vmTouch","vmPaced").replace("VmTouch","VmPaced").replace("VM_TOUCH_STAGE","VM_PACED_STAGE").replace("vm_touch_staged","vm_xshm_libdeflate_staged")
section=section.replace("434120483L","434144502L").replace("2cb955aac23130a2d7842c956acb7681f6d3615ed26781b34ba12fd0197e9b3f","d6b05e210e8175884ec30920327f8d6cc3a1e573e243de0dc40cfcd80f3446d6").replace("vm-wine-touch-baseline-8","vm-wine-xshm-libdeflate-baseline-8").replace("fixed-wine-win64-touch-research.zip","fixed-wine-win64-xshm-libdeflate-research.zip").replace("WINE TOUCH VM","WINE PACED VM")
section=section.replace('"pf-gui-suite")','"pf-gui-suite", "pf-rgb.c", "pf-rgb.so")').replace("entries.size == 9","entries.size == 11").replace("Verified members: 8","Verified members: 10")
assert "434144502L" in section and "pins.keys == vmPacedMembers" in section and "entries.size == 11" in section and '"pf-rgb.so")' in section
s=s[:a]+section+s[a:]
a=s.index("    private fun decodeFixedWineSequence(")
b=s.index("    private val vmSequenceArchiveBytes =",a)
dec=s[a:b].replace("decodeFixedWineSequence","decodeFixedPacedSequence").replace("decodeFixedSequenceFrame","decodeFixedPacedFrame").replace("records.size == 6","records.size == 62").replace("PLAYFORGE_SEQUENCE_BEGIN_V1 4","PLAYFORGE_SEQUENCE_BEGIN_V3 60").replace("PLAYFORGE_SEQUENCE_END_V1 4","PLAYFORGE_SEQUENCE_END_V3 60").replace("records.subList(1,5)","records.subList(1,61)").replace("PLAYFORGE_SEQUENCE_FRAME_V1 ([0-3])","PLAYFORGE_SEQUENCE_FRAME_V3 ([0-9]|[1-5][0-9])").replace("palette[seq]","palette[seq / 15]")
assert dec.count('val bitmap = android.graphics.Bitmap.createBitmap')==1
assert dec.count("pixel(30,30)")==1
dec=dec.replace("pixel(30,30)","pixel(68,68)")
dec=dec.replace("val bitmap = android.graphics.Bitmap.createBitmap",'''for (i in 0..14) {
            check(pixel(23+9*(i%5),23+9*(i/5)) == (if (i == seq % 15) 0 else left)) { "Paced frame tick mismatch" }
        }
        val bitmap = android.graphics.Bitmap.createBitmap''')
start=dec.index("val bitmap = android.graphics.Bitmap.createBitmap")
end=dec.index("} finally { bitmap.recycle() }",start)+len("} finally { bitmap.recycle() }")
assert dec.count("val bitmap = android.graphics.Bitmap.createBitmap")==1
dec=dec[:start]+'''val png = encodeFixedFastPng(raw)
        if (seq == 0) {
            val decoded = android.graphics.BitmapFactory.decodeByteArray(png, 0, png.size)
                ?: error("Fast PNG reference decode failed")
            try {
                check(decoded.width == 320 && decoded.height == 240)
                val actual = IntArray(320 * 240)
                decoded.getPixels(actual, 0, 320, 0, 0, 320, 240)
                check(actual.contentEquals(colors)) { "Fast PNG reference pixel mismatch" }
            } finally { decoded.recycle() }
        }
        return png'''+dec[end:]
dec += '''
    private fun encodeFixedFastPng(raw: ByteArray): ByteArray {
        check(raw.size == 230400)
        val out = java.io.ByteArrayOutputStream()
        val data = java.io.DataOutputStream(out)
        data.write(byteArrayOf(-119,80,78,71,13,10,26,10))
        fun chunk(name: String, bytes: ByteArray) {
            val type = name.toByteArray(Charsets.US_ASCII)
            check(type.size == 4 && bytes.size <= 399900)
            val crc = java.util.zip.CRC32()
            crc.update(type)
            crc.update(bytes)
            data.writeInt(bytes.size)
            data.write(type)
            data.write(bytes)
            data.writeInt(crc.value.toInt())
        }
        val header = java.io.ByteArrayOutputStream()
        java.io.DataOutputStream(header).apply {
            writeInt(320)
            writeInt(240)
            writeByte(8)
            writeByte(2)
            writeByte(0)
            writeByte(0)
            writeByte(0)
        }
        chunk("IHDR", header.toByteArray())
        val scan = ByteArray(240 * 961)
        for (y in 0 until 240) {
            System.arraycopy(raw, y * 960, scan, y * 961 + 1, 960)
        }
        val compressed = java.io.ByteArrayOutputStream()
        val deflater = java.util.zip.Deflater(java.util.zip.Deflater.BEST_SPEED)
        try {
            java.util.zip.DeflaterOutputStream(compressed, deflater).use { it.write(scan) }
        } finally { deflater.end() }
        chunk("IDAT", compressed.toByteArray())
        chunk("IEND", ByteArray(0))
        data.flush()
        check(out.size() in 1..400000) { "PNG exceeds fixed budget" }
        return out.toByteArray()
    }

'''
assert "Paced frame tick mismatch" in dec and "records.size == 62" in dec
s=s[:b]+dec+s[b:]
edit("private inner class LiveFrameSession(val touch: Boolean = false) {","private inner class LiveFrameSession(val touch: Boolean = false, val paced: Boolean = false) {")
edit("private var tapChild: Process? = null",r'''private var tapChild: Process? = null
    private var acked = 0
    private val frameLimit = if (paced) 60 else 4
    private val version = if (paced) 3 else 1
    private var firstAckMs = 0L
    private var lastAckMs = 0L
    private val ackNanos = mutableListOf<Long>()
    private var profileSummary = ""
    @Synchronized fun captureProfileSummary(): String = profileSummary
    private fun verifyCaptureProfiles(lines: List<String>, frames: List<String>, acks: List<String>): Boolean {
        val shared = "PLAYFORGE_VM_XSHM_READY"
        val reference = "PLAYFORGE_VM_XSHM_REFERENCE_OK"
        if (lines.count { it == shared } != 1 || lines.count { it == reference } != 1 ||
            lines.indexOf(shared) >= lines.indexOf(reference) || lines.indexOf(reference) >= lines.indexOf(frames[0])) return false
        val compressor = "PLAYFORGE_VM_LIBDEFLATE_REFERENCE_OK"
        if (lines.count { it == compressor } != 1 || lines.indexOf(compressor) <= lines.indexOf(reference) || lines.indexOf(compressor) >= lines.indexOf(frames[0])) return false
        val native = "PLAYFORGE_VM_NATIVE_RGB_OK"
        if (lines.count { it == native } != 1 || lines.indexOf(native) >= lines.indexOf(frames[0])) return false
        val profiles = lines.filter { it.startsWith("PLAYFORGE_FRAME_PROFILE_V1") }
        if (profiles.size != 60) return false
        val timings = mutableListOf<List<Long>>()
        var fast = 0
        for ((seq, record) in profiles.withIndex()) {
            val fields = record.split(' ')
            if (fields.size != 9 || fields[0] != "PLAYFORGE_FRAME_PROFILE_V1" ||
                fields[1] != seq.toString() || fields.drop(2).any { it.length !in 1..15 || it.any { c -> c !in '0'..'9' } }) return false
            val values = fields.drop(2).map { it.toLongOrNull() ?: return false }
            val (attempts, capture, convert, pack, ack) = values
            val level = values[5]
            val size = values[6]
            if (attempts !in 1L..400L || convert !in 1L..capture || pack <= 0 || ack <= 0 ||
                level != 1L || size !in 1L..4096L ||
                frames[seq].split(' ').getOrNull(6)?.toLongOrNull() != size) return false
            val next = if (seq == 59) "PLAYFORGE_SEQUENCE_END_V3 60" else frames[seq+1]
            if (lines.indexOf(acks[seq]) >= lines.indexOf(record) ||
                lines.indexOf(record) >= lines.indexOf(next)) return false
            if (level == 1L) fast++
            if (seq !in listOf(0,15,30,45,59)) timings.add(listOf(capture,convert,pack,ack))
        }
        if (timings.size != 55) return false
        fun medianMs(col: Int): Double = timings.map { it[col] }.sorted()[27]/1e6
        profileSummary = "\nPLAYFORGE_ANDROID_XSHM_REFERENCE_OK: true" +
            "\nPLAYFORGE_ANDROID_LIBDEFLATE_REFERENCE_OK: true" +
            "\nPLAYFORGE_ANDROID_FAST_PNG_REFERENCE_OK: true" +
            "\nPLAYFORGE_ANDROID_NATIVE_CAPTURE_PROFILE_OK: true" +
            "\nGuest median capture ms: " + medianMs(0) +
            "\nGuest median convert ms: " + medianMs(1) +
            "\nGuest median pack ms: " + medianMs(2) +
            "\nGuest median ACK ms: " + medianMs(3) +
            "\nFast compression frames: " + fast + "/60"
        return true
    }
    private var keyReady = false
    private var keySent = false
    @Synchronized fun sendSpace(): Boolean {
        val child = tapChild ?: return false
        if (!paced || cancelled || !child.isAlive || !keyReady || keySent ||
            acked != 59 || delivered != 59 || pending.size != 59 || sent.size != 3) return false
        return try {
            child.outputStream.write("PF_KEY_V3 SPACE\n".toByteArray(Charsets.US_ASCII))
            child.outputStream.flush()
            keySent = true
            keyReady = false
            true
        } catch (_: Exception) {
            cancelled = true
            child.destroyForcibly()
            false
        }
    }
    @Synchronized fun ungatedFps(): Double {
        if (ackNanos.size != 60) return 0.0
        val intervals = (1..59).filter { it !in listOf(15,30,45,59) }
            .map { ackNanos[it]-ackNanos[it-1] }
        val total = intervals.sum()
        return if (total > 0L) intervals.size * 1e9 / total else 0.0
    }

    @Synchronized fun ackFrame(seq: Int): Boolean {
        val child = tapChild ?: return false
        if (!paced || cancelled || !child.isAlive || seq !in 0..59 ||
            seq != acked || delivered != seq+1 || pending.size != seq+1) return false
        return try {
            val record = "PF_FRAME_ACK_V3 $seq\n"
            child.outputStream.write(record.toByteArray(Charsets.US_ASCII))
            child.outputStream.flush()
            val now = android.os.SystemClock.elapsedRealtime()
            if (seq == 0) firstAckMs = now
            lastAckMs = now
            ackNanos.add(android.os.SystemClock.elapsedRealtimeNanos())
            acked++
            true
        } catch (_: Exception) {
            cancelled = true
            child.destroyForcibly()
            false
        }
    }
    @Synchronized fun ackCount(): Int = acked
    @Synchronized fun liveWindowMs(): Long = if (acked == 60) lastAckMs-firstAckMs else -1

    @Synchronized fun verifyPaced(lines: List<String>): Boolean {
        if (!paced || cancelled || sent.size != 3 || pending.size != 60 || acked != 60 || !keySent || !ended) return false
        val frames = lines.filter { it.startsWith("PLAYFORGE_SEQUENCE_FRAME_V3 ") }
        val acks = (0..59).map { "PLAYFORGE_FRAME_ACK_OK_V3 $it" }
        val readies = (1..3).map { "PLAYFORGE_TOUCH_READY_V1 $it" }
        val accepted = sent.map { "PLAYFORGE_TOUCH_ACCEPTED_V1 $it" }
        val requests = sent.map { "PLAYFORGE_VM_POINTER_REQUEST $it" }
        val clicks = (1..3).map { "PLAYFORGE_VM_POINTER_CLICK_OK_$it" }
        if (frames.size != 60 || lines.filter { it.startsWith("PLAYFORGE_FRAME_ACK_OK_V3") } != acks ||
            lines.filter { it.startsWith("PLAYFORGE_TOUCH_READY_V1") } != readies ||
            lines.filter { it.startsWith("PLAYFORGE_TOUCH_ACCEPTED_V1") } != accepted ||
            lines.filter { it.startsWith("PLAYFORGE_VM_POINTER_REQUEST") } != requests ||
            lines.filter { it.startsWith("PLAYFORGE_VM_POINTER_CLICK_OK") } != clicks) return false
        val markers = mutableListOf("PLAYFORGE_VM_PE64_ARITHMETIC_OK","PLAYFORGE_VM_XTEST_OK",
            "PLAYFORGE_VM_X11_PIXEL_READBACK_OK","PLAYFORGE_SEQUENCE_BEGIN_V3 60")
        for (i in 0..59) {
            if (i > 0 && i % 15 == 0) {
                val t = i/15-1
                markers.addAll(listOf(readies[t],accepted[t],requests[t],clicks[t]))
            }
            if (i == 59) markers.addAll(listOf("PLAYFORGE_KEY_READY_V3 SPACE", "PLAYFORGE_KEY_ACCEPTED_V3 SPACE", "PLAYFORGE_VM_KEY_SPACE_OK"))
            markers.addAll(listOf(frames[i],acks[i]))
        }
        markers.addAll(listOf("PLAYFORGE_SEQUENCE_END_V3 60","PLAYFORGE_VM_FRAME_SEQUENCE_OK",
            "PLAYFORGE_VM_POINTER_PIXEL_RESPONSE_OK","PLAYFORGE_VM_WIN64_GUI_EXIT_OK"))
        return verifyCaptureProfiles(lines,frames,acks) && markers.all { m -> lines.count { it == m } == 1 } &&
            markers.map { lines.indexOf(it) }.zipWithNext().all { (l,r) -> l < r }
    }''')
edit("ready != seq || sent.size != seq-1 || delivered < seq || pending.size != seq) return false",
     "ready != seq || sent.size != seq-1 || delivered < seq || pending.size != (if (paced) seq*15 else seq) || (paced && acked != seq*15)) return false")
a=s.index("private inner class LiveFrameSession")
b=s.index("    private fun decodeFixedWineSequence(",a)
live=s[a:b]
def sub(old,new):
    global live
    assert live.count(old)==1,old
    live=live.replace(old,new)
sub('record == "PLAYFORGE_SEQUENCE_BEGIN_V1 4"','record == "PLAYFORGE_SEQUENCE_BEGIN_V${version} $frameLimit"')
sub('record.startsWith("PLAYFORGE_SEQUENCE_FRAME_V1")','record.startsWith("PLAYFORGE_SEQUENCE_FRAME_V${version} ")')
sub("check(seq in 0..3)","check(if (paced) seq in 0..59 else seq in 0..3)")
sub("val png = decodeFixedSequenceFrame(seq, record, seen)","val png = if (paced) decodeFixedPacedFrame(seq, record, seen) else decodeFixedSequenceFrame(seq, record, seen)")
sub("ready == 0 && seq in 1..3 && pending.size == seq &&","ready == 0 && seq in 1..3 && pending.size == (if (paced) seq*15 else seq) && (!paced || acked == seq*15) &&")
sub('record == "PLAYFORGE_SEQUENCE_END_V1 4"','record == "PLAYFORGE_SEQUENCE_END_V${version} $frameLimit"')
sub("pending.size == 4 })","pending.size == frameLimit && (!paced || acked == frameLimit) })")
sub("check(pending.size == seq && !cancelled)","check(pending.size == seq && !cancelled && (!paced || acked == seq))")
sub('touch && record.startsWith("PLAYFORGE_TOUCH_READY_V1") -> {',r'''paced && record == "PLAYFORGE_KEY_READY_V3 SPACE" -> {
                            synchronized(this) {
                                check(begun && !ended && !keyReady && !keySent && acked == 59 && pending.size == 59 && sent.size == 3)
                                keyReady = true
                            }
                        }
                        touch && record.startsWith("PLAYFORGE_TOUCH_READY_V1") -> {''')
assert live.count('"touchReady" to')==2
live=live.replace('"touchReady" to','"keyReady" to (paced && !cancelled && keyReady && !keySent), "touchReady" to')
s=s[:a]+live+s[b:]
a=s.index("    private fun testFixedVmSequenceBoot(live:")
b=s.index("    // Fixed RGB24 protocol:",a)
boot=s[a:b]
for old,new in [
    ("if (live?.touch == true) vmTouchDir(false)","if (live?.paced == true) vmPacedDir(false) else if (live?.touch == true) vmTouchDir(false)"),
    ('if (live?.touch == true) "fixed-wine-win64-touch-research.zip"','if (live?.paced == true) "fixed-wine-win64-xshm-libdeflate-research.zip" else if (live?.touch == true) "fixed-wine-win64-touch-research.zip"'),
    ("if (live?.touch == true) verifyVmTouchArchive(archive)","if (live?.paced == true) verifyVmPacedArchive(archive) else if (live?.touch == true) verifyVmTouchArchive(archive)"),
    ("if (live?.touch == true) verifyVmTouchStage(staged, pin)","if (live?.paced == true) verifyVmPacedStage(staged, pin) else if (live?.touch == true) verifyVmTouchStage(staged, pin)"),
    ("if (live?.touch == true) live.verifyTouch(lines)","if (live?.paced == true) live.verifyPaced(lines) else if (live?.touch == true) live.verifyTouch(lines)"),
    ("if (ok) decodeFixedWineSequence(lines) else null","if (ok && live?.paced == true) decodeFixedPacedSequence(lines) else if (ok) decodeFixedWineSequence(lines) else null")]:
    assert boot.count(old)==(2 if "verifyVmTouch" in old else 1),old
    boot=boot.replace(old,new)
old_note='"\\nWine 8.0 fixed four-frame replay only. No external EXE, disk, network, live input, GPU acceleration or policy changes."'
boot=boot.replace(old_note,'(if (live?.paced == true) "\\nWine 8.0 fixed 60-frame live test, three taps and Space only. No external EXE, disk, network or GPU acceleration." else '+old_note+')')
s=s[:a]+boot+s[b:]
edit("    private val vmTouchReviewRequest = 7220","    private val vmTouchReviewRequest = 7220\n    private val vmPacedReviewRequest = 7221")
assert s.count("= 7221")==1
edit("&& requestCode != vmTouchReviewRequest) return","&& requestCode != vmTouchReviewRequest && requestCode != vmPacedReviewRequest) return")
edit("                    vmTouchReviewRequest -> importVmTouchReview(uri)","                    vmTouchReviewRequest -> importVmTouchReview(uri)\n                    vmPacedReviewRequest -> importVmPacedReview(uri)")
edit('"importVmTouchReview", "testFixedVmTouchBoot", "sendFixedVmTouchTap",','"importVmTouchReview", "testFixedVmTouchBoot", "sendFixedVmTouchTap", "importVmPacedReview", "testFixedVmPacedBoot", "ackFixedVmPacedFrame", "sendFixedVmSpace",')
edit('|| call.method == "importVmTouchReview") {','|| call.method == "importVmTouchReview" || call.method == "importVmPacedReview") {')
edit('                            "importVmTouchReview" -> vmTouchReviewRequest','                            "importVmTouchReview" -> vmTouchReviewRequest\n                            "importVmPacedReview" -> vmPacedReviewRequest')
a=s.index('if (call.method == "testFixedVmTouchBoot") {')
b=s.index('if (call.method == "testFixedVmLiveBoot") {',a)
dispatch=s[a:b]
dispatch=dispatch.replace('"testFixedVmTouchBoot"','"testFixedVmPacedBoot"').replace("Wine Touch VM / اختبار اللمس","Wine Paced VM / اختبار 60 إطارا").replace("Fixed Wine 8.0 three manual taps; tap the requested region within 30 seconds","Fixed Wine 8.0 60 acknowledged frames, three taps and one Space key; 30 seconds per input").replace("LiveFrameSession(touch = true)","LiveFrameSession(touch = true, paced = true)").replace("count >= 3","count == 60 && session.ackCount() == 60").replace('"vm_touch_boot"','"vm_paced_boot"').replace("PLAYFORGE_ANDROID_VM_TOUCH_INPUT_OK","PLAYFORGE_ANDROID_VM_PACED_FRAMES_OK").replace(' + count + "/4",',' + count + "/60" + "\\nFrames acknowledged by Flutter: " + session.ackCount() + "/60" + "\\nLive ACK window ms: " + session.liveWindowMs() + "\\nUngated transport FPS: " + session.ungatedFps() + session.captureProfileSummary(),')
assert "session.ackCount() == 60" in dispatch and "Live ACK window ms" in dispatch
methods=r'''if (call.method == "sendFixedVmSpace") {
                val session = liveFrameSession
                val ok = session != null && synchronized(linuxBootLock) {
                    linuxBootForeground && linuxBootProcess?.isAlive == true && session.sendSpace()
                }
                result.success(mapOf("status" to (if (ok) "sent" else "rejected")))
                return@setMethodCallHandler
            }
            if (call.method == "ackFixedVmPacedFrame") {
                val seq = call.argument<Int>("seq")
                val session = liveFrameSession
                val ok = if (seq != null && session != null) {
                    synchronized(linuxBootLock) {
                        linuxBootForeground && linuxBootProcess?.isAlive == true && session.ackFrame(seq)
                    }
                } else false
                result.success(mapOf("status" to (if (ok) "acked" else "rejected")))
                return@setMethodCallHandler
            }
            '''
s=s[:a]+methods+dispatch+s[a:]
p.write_text(s)
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
text=ui.read_text()
def ue(old,new):
    global text
    assert text.count(old)==1,old
    text=text.replace(old,new)
ue("  bool _sendingTouch = false;","  bool _sendingTouch = false;\n  bool _spaceReady = false;\n  bool _spaceSent = false;\n  bool _sendingSpace = false;")
ue("      _sendingTouch = false;","      _sendingTouch = false;\n      _spaceReady = false;\n      _spaceSent = false;\n      _sendingSpace = false;")
ue("final isLive = operation == 'testFixedVmLiveBoot' || operation == 'testFixedVmTouchBoot';","final isPaced = operation == 'testFixedVmPacedBoot';\n    final isLive = operation == 'testFixedVmLiveBoot' || operation == 'testFixedVmTouchBoot' || isPaced;")
ue("operation == 'testFixedVmTouchBoot' && ready is int","(operation == 'testFixedVmTouchBoot' || isPaced) && ready is int")
ue("final ready = packet[\'touchReady\'];","final ready = packet[\'touchReady\'];\n                      if (mounted && liveActive && isPaced) {\n                        setState(() => _spaceReady = packet[\'keyReady\'] == true && !_spaceSent);\n                      }")
ue("index < 4 &&","index < (isPaced ? 60 : 4) &&")
ue("setState(() { _liveFrame = frame; _liveFrameIndex = index; });",r'''setState(() { _liveFrame = frame; _liveFrameIndex = index; });
            if (isPaced) {
              final ack = await RuntimeBridge.x11('ackFixedVmPacedFrame', {'seq': index});
              if (ack['status'] != 'acked') {
                await RuntimeBridge.x11('cancelFixedVmLiveBoot');
              }
            }''')
ue("Frames accepted by Flutter: ${_liveFrameIndex + 1}/4","Frames accepted by Flutter: ${_liveFrameIndex + 1}/${isPaced ? 60 : 4}")
ue("if (_x11Operation == 'testFixedVmLiveBoot' || _x11Operation == 'testFixedVmTouchBoot') Card","if (_x11Operation == 'testFixedVmLiveBoot' || _x11Operation == 'testFixedVmTouchBoot' || _x11Operation == 'testFixedVmPacedBoot') Card")
ue("onTapUp: _x11Operation == 'testFixedVmTouchBoot' &&","onTapUp: (_x11Operation == 'testFixedVmTouchBoot' || _x11Operation == 'testFixedVmPacedBoot') &&")
ue("_touchReady == _liveFrameIndex + 1","(_x11Operation == 'testFixedVmPacedBoot' ? _touchReady * 15 : _touchReady) == _liveFrameIndex + 1")
ue("if (_x11Operation == 'testFixedVmTouchBoot')\n","if (_x11Operation == 'testFixedVmTouchBoot' || _x11Operation == 'testFixedVmPacedBoot')\n")
ue("Text('FRAME ${_liveFrameIndex + 1} / 4')","Text('FRAME ${_liveFrameIndex + 1} / ${_x11Operation == \"testFixedVmPacedBoot\" ? 60 : 4}')")
ue("_x11Operation != 'testFixedVmTouchBoot') {","(_x11Operation != 'testFixedVmTouchBoot' && _x11Operation != 'testFixedVmPacedBoot')) {")
ue("_x11Operation == 'testFixedVmTouchBoot' && packet['status'] == 'sent'","(_x11Operation == 'testFixedVmTouchBoot' || _x11Operation == 'testFixedVmPacedBoot') && packet['status'] == 'sent'")
ue("  Future<void> _sendTouch(int x, int y) async {",r'''  Future<void> _sendSpace() async {
        if (!_spaceReady || _spaceSent || _sendingSpace ||
            _x11Operation != 'testFixedVmPacedBoot' || _liveFrameIndex != 58) {
          return;
        }
        setState(() => _sendingSpace = true);
        try {
          final result = await RuntimeBridge.x11('sendFixedVmSpace');
          if (mounted && _x11Operation == 'testFixedVmPacedBoot' && result['status'] == 'sent') {
            setState(() { _spaceReady = false; _spaceSent = true; });
          }
        } catch (error) {
          if (mounted) setState(() => _error = error.toString());
        } finally {
          if (mounted) setState(() => _sendingSpace = false);
        }
      }

'''.replace("\n    ","\n")+"  Future<void> _sendTouch(int x, int y) async {")
ue("Text('FRAME ${_liveFrameIndex + 1} / ${_x11Operation == \"testFixedVmPacedBoot\" ? 60 : 4}'),",r'''Text('FRAME ${_liveFrameIndex + 1} / ${_x11Operation == "testFixedVmPacedBoot" ? 60 : 4}'),
              if (_x11Operation == 'testFixedVmPacedBoot' && _spaceReady && !_spaceSent)
                TextButton(onPressed: _sendingSpace ? null : _sendSpace,
                  child: Text(t('اضغط Space لإكمال الاختبار', 'Press Space to finish the test'))),''')
ue("sequence.length == 4 &&","(sequence.length == 4 || sequence.length == 60) &&")
ue("_index >= 3","_index >= widget.frames.length - 1")
ue("_index == 3","_index == widget.frames.length - 1")
ue("Text('${_index + 1} / 4')","Text('${_index + 1} / ${widget.frames.length}')")
ue("_VerifiedFrameReplay(frames: sequence.cast<Uint8List>(),","_VerifiedFrameReplay(key: ObjectKey(sequence), frames: sequence.cast<Uint8List>(),")
ue("const _VerifiedFrameReplay({required this.frames, required this.label});","const _VerifiedFrameReplay({super.key, required this.frames, required this.label});")
anchor="          const SizedBox(height: 12),\n          Card(child: ExpansionTile(\n            leading: const Icon(Icons.build),"
assert text.count(anchor)==1
cards='''          Card(child: ListTile(
            leading: const Icon(Icons.folder_open),
            title: Text(t('استيراد حزمة MIT-SHM libdeflate لالتقاط 60 إطارا', 'Import MIT-SHM libdeflate 60-frame archive')),
            subtitle: Text(t('اختر fixed-wine-win64-xshm-libdeflate-research.zip دون فك الضغط.', 'Select the original paced ZIP without unpacking.')),
            trailing: _x11Operation == 'importVmPacedReview' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
            onTap: _busy ? null : () => _x11('importVmPacedReview'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.movie),
            title: Text(t('اختبار MIT-SHM libdeflate وقياس أداء 60 إطارا', 'Test MIT-SHM libdeflate 60 live frames with touch and Space')),
            subtitle: Text(t('تأكيد استلام كل إطار وثلاث نقرات ومفتاح Space؛ ليس بث ألعاب مستمرا.', 'Per-frame acknowledgement, three taps and one Space key; not general game streaming.')),
            trailing: _x11Operation == 'testFixedVmPacedBoot' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testFixedVmPacedBoot'),
          )),
'''
ui.write_text(text.replace(anchor,cards.rstrip()+"\n"+anchor))
PY
python3 - <<'PY'
from pathlib import Path
p=Path("test/runtime_tools_screen_test.dart")
t=p.read_text()
old="""    await tester.scrollUntilVisible(advanced, 250, scrollable: mainScroll);
    await tester.tap(advanced);
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(find.text('Test pinned Box64 version'), 200, scrollable: mainScroll);
    expect(find.text('Test pinned Box64 version'), findsOneWidget);""".replace("\n          ","\n")
new="""    for (final label in ['Import MIT-SHM libdeflate 60-frame archive', 'Test MIT-SHM libdeflate 60 live frames with touch and Space']) {
      final target = find.text(label);
      await tester.scrollUntilVisible(target.hitTestable(), 150, scrollable: mainScroll);
      await tester.pumpAndSettle();
      expect(target.hitTestable(), findsOneWidget);
    }
    await tester.scrollUntilVisible(advanced.hitTestable(), 150, scrollable: mainScroll);
    await tester.pumpAndSettle();
    expect(advanced.hitTestable(), findsOneWidget);
    await tester.tap(advanced.hitTestable());
    await tester.pumpAndSettle();
    final box64 = find.text('Test pinned Box64 version');
    await tester.scrollUntilVisible(box64.hitTestable(), 150, scrollable: mainScroll);
    await tester.pumpAndSettle();
    expect(box64.hitTestable(), findsOneWidget);""".replace("\n          ","\n")
assert t.count(old)==1, "Unexpected widget-test baseline"
p.write_text(t.replace(old,new))
PY
git diff --check
git diff -- android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt android/app/build.gradle.kts lib/features/runtime/presentation/runtime_tools_screen.dart lib/core/runtime/runtime_bridge.dart test/runtime_tools_screen_test.dart > "$RUNNER_TEMP/preview-189-integration.patch"
test -s "$RUNNER_TEMP/preview-189-integration.patch"
