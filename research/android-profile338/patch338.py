"""Narrow, reproducible 335 -> 338 library profile delta. Legacy diagnostics remain pinned."""
import hashlib, json, re, sys
from pathlib import Path
prior,evidence=map(Path,sys.argv[1:3])
verify="--verify" in sys.argv[3:]
base=Path("android/app/src/main")
kotlin=base/"kotlin/com/playforge/playforge"
test=Path("android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt")
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
sha=lambda b:hashlib.sha256(b).hexdigest()
raw_sha="c61c431ac58d4a821e16e5a50e148a1c3c814fad501ddf24ebe5b19bfa6e7e64"
gz_sha="c5e08f22b496dc99a0f1f978726eb4f4f4450763cc15609ae123b0b0978ca310"
m=json.loads((evidence/"pf337a-manifest.json").read_text())
assert m["raw_bytes"]==8589934592 and m["raw_sha256"]==raw_sha
entry=m["entries"]["wine-root.ext4.gz"]
assert entry["sha256"]==gz_sha
size=entry["bytes"]
assert type(size) is int and 1000000000<size<2000000000
prefix=(base/"assets/diagnostic/wine11-170-bootstrap.bin").read_bytes()
assert sha(prefix)=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
suffix=(evidence/"trusted.cpio.gz").read_bytes()
assert sha(suffix)=="e293209bff00bb9a70c410f68e967e3521a4a91b1e9415859d70d5c4691c20e5"
payload=prefix+suffix
asset=base/"assets/library338/trusted.bin"
def edit(s,old,new):
    assert s.count(old)==1, old
    return s.replace(old,new)
def fixed(s):
    s=edit(s,"private val worker4: Boolean = false\n)", "private val worker4: Boolean = false,\n    private val newRoot338: Boolean = false\n)")
    s=edit(s,"private val renderThreads = LibraryRender334.threads(imported != null, worker4)",
      """private val renderThreads = LibraryRender334.threads(imported != null, worker4)
    private val useNewRoot338 = LibraryRoot338.requireProfile(imported != null, worker4, newRoot338)
    private val activeSourcePin = if (useNewRoot338) FixedProfile309.Pin(LibraryRoot338.compressedBytes, LibraryRoot338.compressedSha) else sourcePin
    private val activeRootPin = if (useNewRoot338) FixedProfile309.Pin(8589934592L, LibraryRoot338.rawSha) else rootPin""")
    s=edit(s,"private val trustedPin = if (imported == null) session.trusted else if (renderThreads == 4)",
        f'private val trustedPin = if (imported == null) session.trusted else if (useNewRoot338) FixedProfile309.Pin({len(payload)}L, "{sha(payload)}") else if (renderThreads == 4)')
    s=edit(s,'else if (renderThreads == 4) "library334/trusted.bin" else "library330/trusted.bin"',
        'else if (useNewRoot338) "library338/trusted.bin" else if (renderThreads == 4) "library334/trusted.bin" else "library330/trusted.bin"')
    for old,new in (("verifyFile(source, sourcePin, deadline)","verifyFile(source, activeSourcePin, deadline)"),
                    ("verifyFile(source, sourcePin, finalDeadline)","verifyFile(source, activeSourcePin, finalDeadline)"),
                    ("verify(input, rootPin, deadline, out)","verify(input, activeRootPin, deadline, out)"),
                    ("verifyFile(disk, rootPin, deadline)","verifyFile(disk, activeRootPin, deadline)"),
                    ('Triple("root", disk, rootPin.bytes)','Triple("root", disk, activeRootPin.bytes)')):
        s=edit(s,old,new)
    s=edit(s,'phases.add("PF334_ANDROID_LIBRARY_RENDER_WORKERS_REQUESTED=" + renderThreads)',
        'phases.add("PF334_ANDROID_LIBRARY_RENDER_WORKERS_REQUESTED=" + renderThreads)\n                if (useNewRoot338) phases.add("PF338_ANDROID_RECONSTRUCTED_SERIALIZED_ROOT_PROFILE")')
    return s+f'''
// New root is separately pinned, never accepted by the fixed PF170 diagnostics.
internal object LibraryRoot338 {{
    const val compressedBytes = {size}L
    const val compressedSha = "{gz_sha}"
    const val rawSha = "{raw_sha}"
    fun identity(bytes: Long, sha: String): String? = when {{
        bytes == 1453540373L && sha == "2e080b53d4af88a96215221e9a987735730ae9dbc558cb6df6432252bc36fa85" -> "legacy"
        bytes == compressedBytes && sha == compressedSha -> "reconstructed"
        else -> null
    }}
    fun requireProfile(imported: Boolean, worker4: Boolean, newRoot: Boolean): Boolean {{
        require(!newRoot || (imported && worker4))
        return newRoot
    }}
}}
'''
def activity(s):
    # Preserve all pre-existing top-level private declaration names, including the
    # numerous historical external-game imports placed between the raw importer
    # and testWineRaw170 by earlier integrations.
    declarations = lambda text: re.findall(r"^    private (?:fun|val|var) ([A-Za-z_]\w*)", text, re.M)
    before = declarations(s)
    start=s.index("    private fun runPreparedGame317(")
    end=s.index("    private fun raw170Source()",start)
    part=s[start:end]
    part=edit(part,"val source = raw170Source()", """val useNewRoot338 = worker4 && raw338Source().exists()
            val source = if (useNewRoot338) raw338Source() else raw170Source()""")
    part=edit(part,"verifyRaw170Source(source)", "if (useNewRoot338) verifyRaw338Source(source) else verifyRaw170Source(source)")
    part=edit(part,"verify, foreground, start, release, prepared, worker4).run()", "verify, foreground, start, release, prepared, worker4, useNewRoot338).run()")
    s=s[:start]+part+s[end:]
    start=s.index("    private fun importWineRaw170(")
    # Only the importer's own class-indented closing brace may terminate
    # this replacement. Never use another method name as an end boundary.
    end=s.index("\n    }\n",start)+len("\n    }\n")
    old=s[start:end]
    assert "verifyRaw170Source(target)" in old and "ATOMIC_MOVE" in old
    assert old.count("    private fun ")==1 and "return mapOf(" in old
    result=s[:start]+r'''    private fun raw338Source(): File {
        val root = filesDir.canonicalFile
        val dir = File(root, "wine11-raw-338")
        check(dir.canonicalPath == dir.absolutePath)
        val source = File(dir, "wine-root.ext4.gz")
        check(source.canonicalPath == source.absolutePath)
        return source
    }

    private fun verifyRaw338Source(source: File) {
        check(source.isFile && source.canonicalPath == source.absolutePath &&
            !source.canExecute() && source.length() == LibraryRoot338.compressedBytes) {
            "Import the reviewed PF337A wine-root.ext4.gz first"
        }
        check(source.inputStream().use { candidateComponentHash(it, LibraryRoot338.compressedBytes) }
            == LibraryRoot338.compressedSha) { "PF338 compressed SHA256 mismatch" }
    }

    private fun importWineRaw170(uri: android.net.Uri): Map<String, Any> {
        val dir = checkNotNull(raw338Source().parentFile)
        check(dir.isDirectory || dir.mkdir()) { "Cannot create private Wine import directory" }
        val maximum = maxOf(raw170CompressedBytes, LibraryRoot338.compressedBytes)
        check(dir.canonicalPath == dir.absolutePath && dir.usableSpace >= maximum + 536870912L)
        val tmp = File.createTempFile("wine338-", ".partial", dir)
        try {
            check(tmp.canonicalPath == tmp.absolutePath && !tmp.canExecute())
            val hash = java.security.MessageDigest.getInstance("SHA-256")
            var total = 0L
            checkNotNull(contentResolver.openInputStream(uri)).use { input ->
                tmp.outputStream().use { out ->
                    val buffer = ByteArray(1048576)
                    while (true) {
                        val count = input.read(buffer)
                        if (count < 0) break
                        if (count == 0) continue
                        total += count
                        check(total <= maximum) { "Select the approved wine-root.ext4.gz, not the outer ZIP" }
                        hash.update(buffer, 0, count)
                        out.write(buffer, 0, count)
                    }
                    out.fd.sync()
                }
            }
            val digest = hash.digest().joinToString("") { "%02x".format(it.toInt() and 255) }
            val identity = checkNotNull(LibraryRoot338.identity(total, digest)) {
                "Select the exact original or PF337A wine-root.ext4.gz; size or SHA256 mismatch"
            }
            val target = if (identity == "reconstructed") raw338Source() else raw170Source()
            val targetDir = checkNotNull(target.parentFile)
            check(targetDir.isDirectory || targetDir.mkdir())
            check(targetDir.canonicalPath == targetDir.absolutePath)
            if (!target.exists()) {
                java.nio.file.Files.move(tmp.toPath(), target.toPath(), java.nio.file.StandardCopyOption.ATOMIC_MOVE)
            }
            if (identity == "reconstructed") verifyRaw338Source(target) else verifyRaw170Source(target)
            val status = if (identity == "reconstructed") "PF338_ANDROID_NEW_ROOT_IMPORT_OK" else "PLAYFORGE_ANDROID_WINE11_RAW_IMPORT_OK"
            val note = if (identity == "reconstructed") "Use 4 workers (auto root) for this root. " else ""
            return mapOf("status" to "wine_raw_imported", "message" to
                "$status\nCompressed bytes: $total\nSHA256: $digest\n${note}Verified data only. No execution.")
        } finally { tmp.delete() }
    }

'''+s[end:]
    added = {"raw338Source", "verifyRaw338Source"}
    assert not added.intersection(before)
    after = declarations(result)
    assert [name for name in after if name not in added] == before, "Historical private declarations changed"
    assert all(after.count(name)==1 for name in added)
    return result
def activity_boundary_test():
    old = '''class Fixture {
    private fun runPreparedGame317() {
        val source = raw170Source()
        verifyRaw170Source(source)
        FixedSession315(verify, foreground, start, release, prepared, worker4).run()
    }
    private fun raw170Source(): File = File("old")
    private fun importWineRaw170(uri: Uri): Map<String, Any> {
        if (true) {
            verifyRaw170Source(target)
            Files.move(tmp, target, ATOMIC_MOVE)
        }
        return mapOf("status" to "old")
    }
    private val game189Pin = "legacy"
    private fun importGame189(uri: Uri) {
        verifyGame189Source(uri)
    }
    private fun encodeGame189Png() = "unchanged"
    private fun testWineRaw170() = "legacy test"
}
'''
    transformed = activity(old)
    tail = old[old.index("    private val game189Pin"):]
    assert transformed.endswith(tail)
    assert transformed.count("private fun importGame189(")==1
    assert transformed.count("private fun encodeGame189Png(")==1
    assert transformed.count("private fun importWineRaw170(")==1
    print("PF338_IMPORT_BOUNDARY_LEGACY_METHOD_REGRESSION_OK")
activity_boundary_test()

def library(s):
    s=edit(s,'.setNeutralButton("4 workers (test)")','.setNeutralButton("4 workers (auto root)")')
    start=s.index('.setTitle("Experimental offline Wine session")')
    end=s.index('.setNegativeButton("Cancel", null)',start)
    part=s[start:end]
    part,n=re.subn(r'(\.setMessage\("[^"\n]*)("\))',r'\1 Four workers selects the reconstructed root when imported; otherwise it uses the original. Two workers requires the original.\2',part)
    assert n==1,part
    return s[:start]+part+s[end:]
def tests(s):
    i=s.rfind("}")
    assert i>=0
    return s[:i]+'''
    @Test fun pf338ExactRootIdentityAndProfile() {
        val n = LibraryRoot338
        org.junit.Assert.assertEquals("reconstructed", n.identity(n.compressedBytes, n.compressedSha))
        org.junit.Assert.assertEquals("legacy", n.identity(1453540373L, "2e080b53d4af88a96215221e9a987735730ae9dbc558cb6df6432252bc36fa85"))
        org.junit.Assert.assertNull(n.identity(n.compressedBytes + 1L, n.compressedSha))
        org.junit.Assert.assertNull(n.identity(n.compressedBytes, n.rawSha))
        org.junit.Assert.assertTrue(n.requireProfile(true,true,true))
        org.junit.Assert.assertFalse(n.requireProfile(true,false,false))
        org.junit.Assert.assertTrue(runCatching { n.requireProfile(true,false,true) }.isFailure)
        org.junit.Assert.assertTrue(runCatching { n.requireProfile(false,true,true) }.isFailure)
        org.junit.Assert.assertFalse(n.requireProfile(false,false,false))
    }
'''+s[i:]
def dart(s):
    s=edit(s,"اختر wine-root.ext4.gz الأصلي فقط. تحقق دون تشغيل.", "اختر wine-root.ext4.gz الأصلي أو المعاد تأهيله. تحقق دون تشغيل.")
    return edit(s,"Select original wine-root.ext4.gz only. Verify without running.", "Select the original or reviewed PF337A wine-root.ext4.gz. Verify without running.")
changes=((kotlin/"FixedSession315.kt",fixed),(kotlin/"MainActivity.kt",activity),(kotlin/"GameLibrary301.kt",library),(test,tests),(ui,dart))
for path,transform in changes:
    original=(prior/path.name).read_text()
    expected=transform(original)
    if verify:
        # PF340 deliberately adds a separable Flutter-only diagnostics surface.
        # Verify the complete deterministic transformation, never skip this file.
        if path == ui:
            import os, runpy
            overlay = os.environ.get("PF340_OVERLAY_DIR")
            if overlay:
                source = Path(overlay).resolve()
                transform = runpy.run_path(str(source/"integrate.py"))["transform_ui"]
                expected = transform(expected, source)
                assert (ui.parent/"unified_diagnostics_340.dart").read_bytes() == (source/"unified_diagnostics_340.dart").read_bytes()
                assert Path("test/unified_diagnostics_340_test.dart").read_bytes() == (source/"unified_diagnostics_340_test.dart").read_bytes()
        assert path.read_text()==expected,path
    else:
        assert path.read_text()==original,path
        path.write_text(expected)
if verify:
    assert asset.read_bytes()==payload
else:
    asset.parent.mkdir()
    asset.write_bytes(payload)
print("PF338_EXACT_SIGNED_335_SOURCE_DELTA_AND_NEW_ROOT_PINS_OK",size,gz_sha,len(payload),sha(payload))
