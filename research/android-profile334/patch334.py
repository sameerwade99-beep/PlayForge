"""Apply and re-check the narrow optional worker4 profile on generated 331 sources."""
from pathlib import Path
import hashlib, sys
prior, evidence = map(Path, sys.argv[1:3])
verify = len(sys.argv)==4 and sys.argv[3]=="--verify"
base=Path("android/app/src/main")
kotlin=base/"kotlin/com/playforge/playforge"
test=Path("android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt")
sha=lambda b: hashlib.sha256(b).hexdigest()
prefix=(base/"assets/diagnostic/wine11-170-bootstrap.bin").read_bytes()
assert sha(prefix)=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
old=(base/"assets/library330/trusted.bin").read_bytes()
assert old.startswith(prefix) and sha(old[len(prefix):])=="beea7b8a661e2ffc9d17ec06202a7a9b0aa814104f91d94e3504fe0640d1b860"
archive=(evidence/"trusted.cpio.gz").read_bytes()
assert sha(archive)=="5238111f54ca5afb3d15c34dec3809fd9404e70d6f90a180ca268ca6e89c8e36"
payload=prefix+archive
asset=base/"assets/library334/trusted.bin"
if verify:
    assert asset.read_bytes()==payload
else:
    asset.parent.mkdir()
    asset.write_bytes(payload)
def edit(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def fixed(s):
    s=edit(s,"private val imported: Pair<File, PreparedSession316.Meta>? = null\n)", "private val imported: Pair<File, PreparedSession316.Meta>? = null,\n    private val worker4: Boolean = false\n)")
    s=edit(s,'private val trustedPin = if (imported == null) session.trusted else FixedProfile309.Pin('+str(len(old))+'L, "'+sha(old)+'")',
           'private val renderThreads = LibraryRender334.threads(imported != null, worker4)\n    private val trustedPin = if (imported == null) session.trusted else if (renderThreads == 4) FixedProfile309.Pin('+str(len(payload))+'L, "'+sha(payload)+'") else FixedProfile309.Pin('+str(len(old))+'L, "'+sha(old)+'")')
    s=edit(s,'else "library330/trusted.bin"','else if (renderThreads == 4) "library334/trusted.bin" else "library330/trusted.bin"')
    s=edit(s,'if (imported != null) phases.add("PF331_ANDROID_LIBRARY_TCG_REQUESTED=" + guestAccelMode)',
           'if (imported != null) {\n                phases.add("PF331_ANDROID_LIBRARY_TCG_REQUESTED=" + guestAccelMode)\n                phases.add("PF334_ANDROID_LIBRARY_RENDER_WORKERS_REQUESTED=" + renderThreads)\n            }')
    for name in ("LibraryObservation323","LibraryX11324"):
        s=edit(s,name+".report(rawLog)",name+".report(rawLog, renderThreads)")
        start=s.index("internal object "+name+" {")
        end=s.index("\n}",start)+2
        body=s[start:end]
        body=edit(body,'    private const val POLICY = "PF323_GUEST_GODOT_CLIENT_POLICY=llvmpipe,threads=2,resolution=640x360,audio=Dummy"\n',"")
        body=edit(body,'    fun report(raw: String): String {','    fun report(raw: String, renderThreads: Int = 2): String {\n        require(renderThreads == 2 || renderThreads == 4)\n        val POLICY = "PF323_GUEST_GODOT_CLIENT_POLICY=llvmpipe,threads=$renderThreads,resolution=640x360,audio=Dummy"')
        if name=="LibraryObservation323":
            body=edit(body,'PF323_ANDROID_GODOT_CLIENT_POLICY_REPORTED=llvmpipe,threads=2,resolution=640x360,audio=Dummy','PF323_ANDROID_GODOT_CLIENT_POLICY_REPORTED=llvmpipe,threads=$renderThreads,resolution=640x360,audio=Dummy')
        else:
            body=edit(body,'lines.count { it == POLICY } != 1','lines.filter { it.startsWith("PF323_GUEST_GODOT_CLIENT_POLICY=") } != listOf(POLICY)')
        s=s[:start]+body+s[end:]
    return s+'''
// A per-launch choice only; fixed diagnostics and ordinary library launch remain unchanged.
internal object LibraryRender334 {
    fun threads(imported: Boolean, worker4: Boolean): Int {
        require(imported || !worker4)
        return if (worker4) 4 else 2
    }
}
'''
def activity(s):
    s=edit(s,'private fun runPreparedGame317(prepared: Pair<File, PreparedSession316.Meta>): Map<String, Any>',
           'private fun runPreparedGame317(prepared: Pair<File, PreparedSession316.Meta>, worker4: Boolean): Map<String, Any>')
    return edit(s,'verify, foreground, start, release, prepared).run()','verify, foreground, start, release, prepared, worker4).run()')
def library(s):
    s=edit(s,'private val runPreparedGame317: (Pair<File, PreparedSession316.Meta>) -> Map<String, Any>',
           'private val runPreparedGame317: (Pair<File, PreparedSession316.Meta>, Boolean) -> Map<String, Any>')
    return edit(s,'''                            .setPositiveButton("Run") { _, _ ->
                                accepted = true
                                work(result) { runPreparedGame317(preparedSelection317(row)) }
                            }''','''                            .setNeutralButton("4 workers (test)") { _, _ ->
                                accepted = true
                                work(result) { runPreparedGame317(preparedSelection317(row), true) }
                            }
                            .setPositiveButton("Run (2 workers)") { _, _ ->
                                accepted = true
                                work(result) { runPreparedGame317(preparedSelection317(row), false) }
                            }''')
def tests(s):
    s=edit(s,'val report = LibraryObservation323.report(raw)','''val report = LibraryObservation323.report(raw)
        val worker4 = raw.replace("threads=2", "threads=4")
        org.junit.Assert.assertTrue(LibraryObservation323.report(worker4, 4).contains("PF323_ANDROID_GODOT_CLIENT_POLICY_REPORTED=llvmpipe,threads=4"))
        org.junit.Assert.assertTrue(LibraryObservation323.report(worker4).contains("PF323_ANDROID_OBSERVATION_UNVERIFIED"))
        org.junit.Assert.assertTrue(LibraryObservation323.report(raw, 4).contains("PF323_ANDROID_OBSERVATION_UNVERIFIED"))''')
    s=edit(s,'val report=LibraryX11324.report(raw)','''val report=LibraryX11324.report(raw)
        val worker4 = raw.replace("threads=2", "threads=4")
        org.junit.Assert.assertTrue(LibraryX11324.report(worker4, 4).contains("PF324_ANDROID_X11_VALID_ROOT_SAMPLES=2"))
        org.junit.Assert.assertTrue(LibraryX11324.report(worker4).contains("PF324_ANDROID_X11_OBSERVATION_UNVERIFIED"))
        org.junit.Assert.assertTrue(LibraryX11324.report(raw, 4).contains("PF324_ANDROID_X11_OBSERVATION_UNVERIFIED"))''')
    i=s.rfind("}")
    assert i>=0
    return s[:i]+'''
    @Test fun worker334IsExplicitAndLibraryOnly() {
        org.junit.Assert.assertEquals(2, LibraryRender334.threads(false,false))
        org.junit.Assert.assertEquals(2, LibraryRender334.threads(true,false))
        org.junit.Assert.assertEquals(4, LibraryRender334.threads(true,true))
        org.junit.Assert.assertTrue(runCatching { LibraryRender334.threads(false,true) }.isFailure)
    }
'''+s[i:]
for file,transform in ((kotlin/"FixedSession315.kt",fixed),(kotlin/"MainActivity.kt",activity),(kotlin/"GameLibrary301.kt",library),(test,tests)):
    before=(prior/file.name).read_text()
    expected=transform(before)
    if verify:
        assert file.read_text()==expected,file
    else:
        assert file.read_text()==before,file
        file.write_text(expected)
print("PF334_ONLY_OPTIONAL_WORKER_PROFILE_SOURCE_DELTA_OK",len(payload),sha(payload))
