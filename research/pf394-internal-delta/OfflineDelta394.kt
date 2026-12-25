package com.playforge.playforge

import android.content.Context
import android.content.pm.PackageManager
import android.net.Uri
import android.os.CancellationSignal
import android.os.ParcelFileDescriptor
import android.os.SystemClock
import android.system.Os
import android.system.OsConstants
import android.system.StructPollfd
import java.io.File
import java.io.FileOutputStream
import java.io.IOException
import java.security.MessageDigest
import java.util.concurrent.atomic.AtomicBoolean

/**
 * User-selected local delta import. The PFD header is not trusted authorization.
 * The only approved install candidate is a fully reconstructed, SHA-verified APK
 * for the installed package, a strictly newer version, and its original signer.
 * Uses the existing update activity and read-only FileProvider handoff.
 */
internal object OfflineDelta394 {
    private const val MARGIN = 64L * 1024 * 1024
    private const val CHUNK = 1024 * 1024
    private const val REPORT = 4L * 1024 * 1024
    private val DIR = Regex("offline-delta-([1-9][0-9]{0,18})-[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}")
    private const val PATCH = "pending.pfd"
    private const val PART = "pending.apk"
    private const val DONE = "verified.apk"

    data class Prepared(val update: ApprovedUpdate, val apk: File)

    private data class Installed(val apk: File, val version: Long, val bytes: Long,
                                 val device: Long, val inode: Long)

    private fun hex(bytes: ByteArray) =
        bytes.joinToString("") { "%02x".format(it.toInt() and 255) }

    private fun trusted(info: android.content.pm.PackageInfo): Boolean {
        val signer = info.signingInfo ?: return false
        if (signer.hasMultipleSigners()) return false
        val certs = signer.apkContentsSigners ?: return false
        return certs.size == 1 && hex(MessageDigest.getInstance("SHA-256")
            .digest(certs[0].toByteArray())) == ApprovedUpdatePolicy.SIGNER
    }

    private fun installed(context: Context): Installed {
        val info = context.packageManager.getPackageInfo(context.packageName, PackageManager.GET_SIGNING_CERTIFICATES)
        check(info.packageName == context.packageName && info.longVersionCode > 0 && trusted(info)) {
            "Installed package or signer is not approved"
        }
        val ai = checkNotNull(info.applicationInfo)
        check(ai.splitSourceDirs.isNullOrEmpty()) { "Split APKs are not supported by local delta" }
        val source = File(ai.sourceDir)
        val apk = source.canonicalFile
        check(source.absoluteFile == apk && apk.path.startsWith("/data/app/") &&
            apk.name == "base.apk" && apk.isFile) { "Installed APK path not approved" }
        val stat = Os.lstat(apk.path)
        check(OsConstants.S_ISREG(stat.st_mode) && stat.st_size == apk.length() &&
            stat.st_size in 1..DeltaPfd394.MAX_APK_BYTES) { "Installed APK file not approved" }
        return Installed(apk, info.longVersionCode, stat.st_size, stat.st_dev, stat.st_ino)
    }

    private fun root(context: Context): File {
        val cache = context.cacheDir.canonicalFile
        val parent = File(cache, "approved-updates")
        check(parent.isDirectory || parent.mkdirs())
        check(parent.absoluteFile == parent.canonicalFile && parent.parentFile == cache)
        return parent
    }

    private fun directory(context: Context, version: Long): File {
        val parent = root(context)
        // Remove only our known abandoned directories. After a successful app
        // upgrade, its old-version staging is no longer needed. A still-current
        // staging directory is retained for a day in case an installer is using it.
        parent.listFiles()?.forEach { old ->
            val match = DIR.matchEntire(old.name) ?: return@forEach
            val oldVersion = match.groupValues[1].toLongOrNull() ?: return@forEach
            if (oldVersion >= version && System.currentTimeMillis() - old.lastModified() < 86_400_000L)
                return@forEach
            if (!old.isDirectory || old.absoluteFile != old.canonicalFile || old.parentFile != parent ||
                old.list()?.all { it in setOf(PATCH, PART, DONE) } != true) return@forEach
            // A cleanup failure is not an authorization to traverse other paths.
            runCatching {
                listOf(PATCH, PART, DONE).forEach { remove(child(old, it)) }
                check(old.delete())
            }
        }
        val name = "offline-delta-$version-" + java.util.UUID.randomUUID().toString()
        check(DIR.matches(name))
        val dir = File(parent, name)
        check(dir.mkdir())
        check(dir.canonicalFile.parentFile == parent && dir.absoluteFile == dir.canonicalFile)
        return dir
    }

    private fun child(dir: File, name: String): File {
        check(name in setOf(PATCH, PART, DONE))
        val file = File(dir, name)
        check(file.canonicalFile.parentFile == dir.canonicalFile && file.absoluteFile == file.canonicalFile)
        return file
    }

    private fun remove(file: File) {
        if (file.exists()) check(file.isFile && file.delete()) { "Could not clear a private temporary file" }
    }

    /** Only removes our completed candidate, never arbitrary paths or full-download files. */
    fun release(context: Context, candidate: File) {
        val dir = candidate.parentFile ?: return
        val parent = root(context)
        check(DIR.matches(dir.name) && dir.absoluteFile == dir.canonicalFile && dir.parentFile == parent)
        val done = child(dir, DONE)
        check(candidate.absoluteFile == done && candidate.canonicalFile == done)
        remove(done)
        if (dir.isDirectory && dir.list()?.isEmpty() == true) check(dir.delete())
    }

    // Android may return a pipe for a SAF document. Poll with a bounded wait and
    // check cancellation between reads; cancellation also signals an in-flight open.
    private fun copyPatch(context: Context, uri: Uri, patch: File, signal: CancellationSignal,
                          guard: () -> Unit, progress: (String, Long, Long) -> Unit) {
        check(uri.scheme == "content") { "Only a user-selected content document is allowed" }
        guard()
        val pfd = context.contentResolver.openFileDescriptor(uri, "r", signal)
            ?: throw IOException("Selected delta file unavailable")
        try {
            val declared = pfd.statSize
            check(declared == -1L || declared in 1..DeltaPfd394.MAX_PATCH_BYTES) { "Delta size limit" }
            check(patch.createNewFile())
            val poll = StructPollfd().apply {
                fd = pfd.fileDescriptor
                events = (OsConstants.POLLIN or OsConstants.POLLHUP).toShort()
            }
            var total = 0L
            var last = -REPORT
            ParcelFileDescriptor.AutoCloseInputStream(pfd).use { input ->
                FileOutputStream(patch).use { out ->
                    val buffer = ByteArray(CHUNK)
                    while (true) {
                        guard()
                        poll.revents = 0
                        if (Os.poll(arrayOf(poll), 250) == 0) continue
                        val revents = poll.revents.toInt()
                        check((revents and (OsConstants.POLLERR or OsConstants.POLLNVAL)) == 0) {
                            "Delta input descriptor failed"
                        }
                        if ((revents and (OsConstants.POLLIN or OsConstants.POLLHUP)) == 0) continue
                        val n = input.read(buffer)
                        if (n < 0) break
                        check(n > 0 && n.toLong() <= DeltaPfd394.MAX_PATCH_BYTES - total) {
                            "Delta size limit"
                        }
                        out.write(buffer, 0, n)
                        total += n
                        if (total - last >= REPORT) {
                            progress("patch", total, declared)
                            last = total
                        }
                    }
                    guard()
                    check(total in 1..DeltaPfd394.MAX_PATCH_BYTES && (declared < 0 || total == declared)) {
                        "Delta document size changed"
                    }
                    out.fd.sync()
                    progress("patch", total, if (declared > 0) declared else total)
                }
            }
        } finally {
            // Also closes on a pre-read validation failure; double close is safe.
            runCatching { pfd.close() }
        }
    }

    fun prepare(context: Context, uri: Uri, cancel: AtomicBoolean, signal: CancellationSignal,
                progress: (String, Long, Long) -> Unit): Prepared {
        val started = SystemClock.elapsedRealtime()
        val guard: () -> Unit = {
            check(!cancel.get() && !signal.isCanceled &&
                SystemClock.elapsedRealtime() - started < ApprovedUpdatePolicy.TRANSFER_LIMIT_MS) {
                "Offline update cancelled or timed out"
            }
        }
        guard()
        check(uri.scheme == "content")
        val before = installed(context)
        val dir = directory(context, before.version)
        val patch = child(dir, PATCH)
        val part = child(dir, PART)
        val done = child(dir, DONE)
        var success = false
        try {
            check(dir.usableSpace >= DeltaPfd394.MAX_PATCH_BYTES + MARGIN) { "Not enough space for delta" }
            copyPatch(context, uri, patch, signal, guard, progress)
            guard()
            val h = DeltaPfd394.inspect(patch)
            check(h.sourceBytes == before.bytes) { "Delta does not match installed APK size" }
            // Patch has already consumed its bytes; reserve output plus possible
            // Android installation staging and margin, using checked bounded sizes.
            check(dir.usableSpace >= 2L * h.targetBytes + MARGIN) { "Not enough space for reconstruction and installation" }
            DeltaPfd394.apply(before.apk, patch, part, h, guard, progress)
            guard()
            check(installed(context) == before) { "Installed APK changed during reconstruction" }
            progress("verify", 0, h.targetBytes)

            val archive = context.packageManager.getPackageArchiveInfo(part.absolutePath, PackageManager.GET_SIGNING_CERTIFICATES)
                ?: throw IOException("Reconstructed APK is invalid")
            // Header alone does not authorize anything. APK metadata and the
            // original single signing certificate must match before promotion.
            check(archive.packageName == context.packageName && archive.longVersionCode > before.version &&
                trusted(archive)) { "Reconstructed APK package, version or signer rejected" }
            val update = ApprovedUpdate(archive.longVersionCode, h.targetBytes, h.targetSha,
                ApprovedUpdatePolicy.asset(archive.longVersionCode))
            ApprovedUpdates.verify(context, part, update, guard)
            guard()
            check(installed(context) == before) { "Installed APK changed before promotion" }
            remove(patch)
            check(!done.exists() && part.renameTo(done)) { "Could not promote verified APK" }
            guard()
            progress("verify", h.targetBytes, h.targetBytes)
            success = true
            return Prepared(update, done)
        } finally {
            // All failed/cancelled outputs remain private and are deleted. No
            // partial file is ever returned or granted to the Android installer.
            var clean = true
            for (file in if (success) listOf(patch, part) else listOf(patch, part, done)) {
                if (file.exists() && (!file.isFile || !file.delete())) clean = false
            }
            if (!success && dir.isDirectory && dir.list()?.isEmpty() == true && !dir.delete()) clean = false
            check(clean) { "Could not clear private delta files" }
        }
    }
}
