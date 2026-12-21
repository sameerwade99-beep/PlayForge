from pathlib import Path
import sys
base = Path("android/app/src/main/kotlin/com/playforge/playforge")
test = Path("android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt")
prior = Path(sys.argv[1])
def replace_once(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)
def expected_source(s):
    assert 'else "library330/trusted.bin"' in s
    assert 'LibraryCpu321.model(imported != null)' in s
    s = replace_once(s, '            val builder = ProcessBuilder(engine.absolutePath,', '''            val guestAccelMode = LibraryAccel331.mode(imported != null)
            if (imported != null) phases.add("PF331_ANDROID_LIBRARY_TCG_REQUESTED=" + guestAccelMode)
            val builder = ProcessBuilder(engine.absolutePath,''')
    s = replace_once(s, '"-accel", "tcg,thread=single", "-cpu", guestCpuModel', '"-accel", guestAccelMode, "-cpu", guestCpuModel')
    return s + '''
// Selected launch request; real Android performance must be measured separately.
internal object LibraryAccel331 {
    fun mode(imported: Boolean): String = if (imported) "tcg,thread=multi" else "tcg,thread=single"
}
'''
def expected_test(s):
    i = s.rfind('}')
    assert i >= 0 and 'LibraryAccel331' not in s
    return s[:i] + '''
    @Test fun library331UsesMultiOnlyForImportedSessions() {
        org.junit.Assert.assertEquals("tcg,thread=multi", LibraryAccel331.mode(true))
        org.junit.Assert.assertEquals("tcg,thread=single", LibraryAccel331.mode(false))
    }
''' + s[i:]
for file, transform in ((base/"FixedSession315.kt", expected_source), (test, expected_test)):
    old = (prior/file.name).read_text()
    expected = transform(old)
    if len(sys.argv) == 3 and sys.argv[2] == "--verify":
        assert file.read_text() == expected, file
    else:
        assert file.read_text() == old, file
        file.write_text(expected)
print("PF331_LIBRARY_MTTCG_ONLY_SOURCE_DELTA_OK")
