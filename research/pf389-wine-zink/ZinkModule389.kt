package com.playforge.playforge

import android.app.Activity
import android.content.pm.PackageManager
import android.system.Os
import android.system.OsConstants
import java.io.File
import java.security.MessageDigest

/** Research opt-in uses only the immutable installed code resources of the reviewed,
 * separately signed diagnostic package. Never opens another app's filesDir/cache/data.
 * A missing/inaccessible/changed module fails closed; original backend is untouched. */
internal object ZinkModule389 {
    const val packageName = "com.playforge.diagnostics.guest387"
    const val versionCode = 388L
    private const val signer = "6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477"
    private val pins = linkedMapOf(
        "libPFE.so" to "86642d4305e941f2b694ce3ec297f4a89fa7c58a9798159e630d32299005b501",
        "libPFGLES.so" to "9cbe2d60c52bfc7269c58c68f52897e073b944510a7c74224beacd4c89b3b588",
        "libgallium-25.2.8.so" to "02b8f91a4edfdd82f085a71a47eac10503523757cd6482f1c7b63d33cf90809b",
        "libepoxy.so" to "ff56198535c874bfc62dc6df83642983578a551bc2216d39814bfd832cdddcf0",
        "libplayforge_qemu_game353.so" to "812dfb56efbd876f5ca95b971557013a7bc0209c60805369ec7a57b7d737520f",
        "libvirglrende256.so" to "d5b633bf423e7307d546d6491b65e5bc7cb4b9f4ad63d2c304d624ec78dcdcb9"
    )
    data class Identity(val device: Long, val inode: Long, val bytes: Long, val mode: Int)
    data class Module(val directory: File, val apk: File, val identities: Map<String,Identity>)
    private fun sha(bytes: ByteArray) = MessageDigest.getInstance("SHA-256").digest(bytes).joinToString("") { "%02x".format(it.toInt() and 255) }
    private fun identity(file: File): Identity {
        val s = Os.lstat(file.absolutePath)
        check(OsConstants.S_ISREG(s.st_mode) && s.st_nlink == 1L && s.st_size > 0L) { "Installed module file identity rejected" }
        return Identity(s.st_dev, s.st_ino, s.st_size, s.st_mode)
    }
    private fun locations(activity: Activity): Pair<File,File> {
        val pm=activity.packageManager
        val flags=PackageManager.GET_SIGNING_CERTIFICATES.toLong() or PackageManager.GET_PERMISSIONS.toLong()
        val pi=try { pm.getPackageInfo(packageName, PackageManager.PackageInfoFlags.of(flags)) }
            catch (_: PackageManager.NameNotFoundException) { error("Install the verified PlayForge Guest GLX 388 diagnostic module first") }
        check(pi.packageName==packageName && pi.longVersionCode==versionCode) { "Reviewed graphics module version required" }
        val info=checkNotNull(pi.signingInfo) { "Module signer unavailable" }
        check(!info.hasMultipleSigners() && info.apkContentsSigners.size==1 && sha(info.apkContentsSigners.single().toByteArray())==signer) { "Module signer rejected" }
        check(pi.requestedPermissions.isNullOrEmpty()) { "Unexpected module permissions" }
        val ai=checkNotNull(pi.applicationInfo)
        check((ai.flags and android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) == 0) { "Debug module rejected" }
        val apk=File(ai.sourceDir).canonicalFile
        val dir=File(ai.nativeLibraryDir).canonicalFile
        check(apk.path.startsWith("/data/app/") && apk.isFile && apk.name=="base.apk") { "Module installed code location unavailable" }
        check(dir.path.startsWith(apk.parentFile!!.path+"/") && dir.isDirectory && ':' !in dir.path && '\n' !in dir.path) { "Module native install location unavailable" }
        check(dir.list()?.toSet()==pins.keys) { "Module native directory unavailable or unexpected entries" }
        return apk to dir
    }
    fun verify(activity: Activity, guard: ()->Unit): Module {
        guard()
        val (apk,dir)=locations(activity)
        val ids=linkedMapOf<String,Identity>()
        for ((name,expected) in pins) {
            val file=File(dir,name)
            val before=identity(file)
            check(file.canonicalFile==file.absoluteFile && before.bytes in 1L..100_000_000L) { "Module file bounds rejected" }
            val digest=MessageDigest.getInstance("SHA-256")
            var count=0L
            file.inputStream().buffered().use { input ->
                val buffer=ByteArray(1024*1024)
                while (true) {
                    guard()
                    val n=input.read(buffer);if(n<0)break
                    count+=n;check(count<=before.bytes)
                    digest.update(buffer,0,n)
                }
            }
            check(count==before.bytes && digest.digest().joinToString("") { "%02x".format(it.toInt() and 255) }==expected && before==identity(file)) { "Module library hash or inode changed" }
            ids[name]=before
        }
        check(locations(activity)==(apk to dir)) { "Module install changed during verification" }
        return Module(dir,apk,ids)
    }
    fun requireCurrent(activity: Activity,module: Module) {
        check(locations(activity)==(module.apk to module.directory)) { "Module install changed" }
        for ((name,expected) in module.identities) check(identity(File(module.directory,name))==expected) { "Module library identity changed" }
    }
    fun configure(env: MutableMap<String,String>, module: Module) {
        env["LD_LIBRARY_PATH"]=module.directory.absolutePath
        env["MESA_LOADER_DRIVER_OVERRIDE"]="zink"
        env["GALLIUM_DRIVER"]="zink"
        env["EGL_PLATFORM"]="surfaceless"
        env["ZINK_DEBUG"]="norp"
    }
    private fun oneLine(raw: String,prefix: String): String? =
        raw.lineSequence().map { it.trimEnd('\r') }.filter { it.startsWith(prefix) }.distinct().singleOrNull()
    fun actualHardware(raw: String, serial: String): Boolean {
        if(raw.length>4*1024*1024 || serial.length>4*1024*1024 || raw.contains("PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED"))return false
        val host=oneLine(raw,"PF251_ANDROID_QEMU_RENDERER=") ?: return false
        val hostGl=oneLine(raw,"PF251_ANDROID_QEMU_GL_VERSION=") ?: return false
        val guest=oneLine(serial,"OpenGL renderer string: ") ?: return false
        return host.contains("zink Vulkan") && host.contains("Adreno (TM) 830") &&
            hostGl.contains("OpenGL ES 3.2") && hostGl.contains("Mesa 25.2.8") &&
            guest.contains("virgl (zink Vulkan") && guest.contains("Adreno (TM) 830") &&
            raw.contains("PF251_ANDROID_QEMU_EGL_PIXEL_OK") &&
            raw.contains("PLAYFORGE_FIXED_SYNC_IO_ACTIVE") &&
            raw.contains("PLAYFORGE_LARGE_BASE_SYNC_IO_ACTIVE") &&
            raw.contains("PLAYFORGE_312_DATA_SYNC_IO_ACTIVE") &&
            raw.contains("PLAYFORGE_311_SCRATCH_SYNC_IO_ACTIVE")
    }
}
