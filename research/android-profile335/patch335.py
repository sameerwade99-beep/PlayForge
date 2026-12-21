#!/usr/bin/env python3
"""PF335: non-evictable private active library workspace, pinned disk path identity.
No changes to the QEMU binary, Bionic ownership guard, guest payloads or worker options.
"""
from pathlib import Path
import sys
prior=Path(sys.argv[1])
verify="--verify" in sys.argv
base=Path("android/app/src/main/kotlin/com/playforge/playforge")
tests=Path("android/app/src/test/java/com/playforge/playforge")
def edit(s,a,b):
    assert s.count(a)==1, a
    return s.replace(a,b)
def session(s):
    s=edit(s,'import android.os.SystemClock','import android.os.SystemClock\nimport android.system.Os\nimport android.system.OsConstants')
    s=edit(s,'        var workspace: File? = null','        var workspace: File? = null\n        var guard335: LibraryDiskGuard335? = null\n        var nextIdentityCheck335 = 0L')
    s=edit(s,'check(activity.cacheDir.usableSpace >=','''val storage335 = LibraryDiskIdentity335.storageRoot(imported != null, activity.cacheDir, activity.noBackupFilesDir).canonicalFile
            check(storage335.isDirectory) { "Private session storage unavailable" }
            check(storage335.usableSpace >=''')
    s=edit(s,'val dir = java.nio.file.Files.createTempDirectory(activity.cacheDir.canonicalFile.toPath(), "pf309-fixed-").toFile()','''val dir = java.nio.file.Files.createTempDirectory(storage335.toPath(),
                if (imported == null) "pf309-fixed-" else "pf335-active-").toFile()
            if (imported != null) {
                check(dir.parentFile == storage335 && dir.canonicalFile == dir.absoluteFile)
                phases.add("PF335_ANDROID_PRIVATE_WORKSPACE_OK")
            }''')
    s=edit(s,'            val process = start(builder)','''            if (imported != null) {
                guard335 = LibraryDiskGuard335(listOf(
                    Triple("root", disk, rootPin.bytes),
                    Triple("data", data, dataPin.bytes),
                    Triple("scratch", scratch, scratchPin.bytes)))
                guard335.verify()
                phases.add("PF335_ANDROID_DISK_IDENTITIES_PINNED=3")
            }
            val process = start(builder)''')
    s=edit(s,'                checkDeadline(bootDeadline)','''                checkDeadline(bootDeadline)
                if (guard335 != null && SystemClock.elapsedRealtime() >= nextIdentityCheck335) {
                    guard335.verify()
                    nextIdentityCheck335 = SystemClock.elapsedRealtime() + 1000L
                }''')
    s=edit(s,'            check(process.exitValue() == 0) { "QEMU exit: ${process.exitValue()}" }','''            check(process.exitValue() == 0) { "QEMU exit: ${process.exitValue()}" }
            guard335?.let {
                it.verify()
                phases.add("PF335_ANDROID_ACTIVE_DISK_IDENTITY_OK")
            }''')
    s=edit(s,'            reason = e.message ?: e.javaClass.simpleName','''            reason = e.message ?: e.javaClass.simpleName
            guard335?.let {
                val status335 = if (runCatching { it.verify() }.isSuccess) "stable" else "changed_or_missing"
                phases.add("PF335_ANDROID_DISK_PATHS_AT_FAILURE=" + status335)
            }''')
    s=edit(s,'            if (child?.isAlive != true) workspace?.deleteRecursively()','''            if (child?.isAlive != true) workspace?.let {
                val removed = runCatching { it.deleteRecursively() }.getOrDefault(false)
                if (imported != null && !removed && it.exists())
                    phases.add("PF335_ANDROID_PRIVATE_WORKSPACE_CLEANUP_INCOMPLETE")
            }''')
    return s+'''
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
'''
def test(s):
    i=s.rfind("}")
    assert i>=0
    return s[:i]+'''
    @Test fun pf335LibraryStorageIsNotCache() {
        val cache = java.io.File("/cache")
        val privateRoot = java.io.File("/no_backup")
        org.junit.Assert.assertEquals(privateRoot, LibraryDiskIdentity335.storageRoot(true, cache, privateRoot))
        org.junit.Assert.assertEquals(cache, LibraryDiskIdentity335.storageRoot(false, cache, privateRoot))
    }
    @Test fun pf335DiskIdentityRejectsReplacementAndMissing() {
        val uid = 1000
        val root = LibraryDiskIdentity335.Identity(1L, 2L, 8589934592L, true, 1L, uid)
        val unchanged = { actual: LibraryDiskIdentity335.Identity? ->
            LibraryDiskIdentity335.unchanged(root, actual, uid)
        }
        org.junit.Assert.assertTrue(unchanged(root))
        for (bad in listOf(null, root.copy(inode=3L), root.copy(device=4L),
                root.copy(bytes=8589934080L), root.copy(regular=false),
                root.copy(links=0L), root.copy(links=2L), root.copy(uid=1001))) {
            org.junit.Assert.assertFalse(unchanged(bad))
        }
    }
'''+s[i:]
for path,transform in ((base/"FixedSession315.kt",session),(tests/"FixedSessionEvidence315Test.kt",test)):
    original=(prior/path.name).read_text()
    expected=transform(original)
    if verify:
        assert path.read_text()==expected, path
    else:
        assert path.read_text()==original, path
        path.write_text(expected)
print("PF335_ONLY_PRIVATE_WORKSPACE_AND_PATH_IDENTITY_CHANGED")
