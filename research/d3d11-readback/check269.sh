#!/usr/bin/env bash
# Exercise the same Kotlin verifier with synthetic serial output on a JVM.
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
{
cat <<'KT'
import java.util.concurrent.atomic.AtomicBoolean
import java.io.File
val work = java.nio.file.Files.createTempDirectory("pf269").toFile()
object Base64 {
    const val DEFAULT = 0
    fun decode(text: String, flags: Int): ByteArray {
        require(flags == 0)
        return java.util.Base64.getDecoder().decode(text)
    }
}
KT
sed '/private fun encodeFrames/,$d' motion269.kt
cat <<'KT'
fun encodeFrames(raw: ByteArray) = raw.asList().chunked(16384)
fun review(lines: List<String>): Map<String,Any> {
    val receiveUs = 100L
    val source = "original"
    val sourceDigest = source
    fun sha(s: String) = s
    val complete = AtomicBoolean(true)
    val overflow = AtomicBoolean(false)
    val reader = Thread()
    val p = object { val isAlive = false; fun exitValue() = 0 }
    val stop = ""
KT
cat verify269.kt
cat <<'KT'
}
fun main() {
    // Evaluate the triangle at pixel centers independently of the guest.
    val clock = ReceiveClock()
    for (b in "noisePF269_RGBA_BEGIN".toByteArray()) clock.observe(byteArrayOf(b),1)
    check(clock.elapsedUs() == null)
    for (b in "bodyPF269_RGBA_END".toByteArray()) clock.observe(byteArrayOf(b),1)
    check(clock.elapsedUs() != null)
    val offsets = intArrayOf(0,3,6,4,1,-2,-5,-3)
    val rgb = ByteArray(131072) {
        val x = (it/4)%64 + 0.5
        val y = (it/256)%64 + 0.5
        val inside = y < 57.6 && kotlin.math.abs(x - 32 - offsets[it/16384]) < (y - 6.4)/2
        val color = if (inside) 1 else 2
        if (it%4 == 3 || it%4 == color) -1 else 0
    }
    val digest = java.security.MessageDigest.getInstance("SHA-256").digest(rgb)
    check(digest.joinToString("") { "%02x".format(it) } ==
        "eac979488eea965a7fd9d956776d5cdf97ff03904a67648644b6899afd58dd64")
    File(work,"reference-d3d11-rgba.bin").writeBytes(rgb.copyOf(16384))
    val expected = listOf(
        "PF251_ANDROID_QEMU_RENDERER=Adreno (TM) 830",
        "PF251_ANDROID_QEMU_EGL_PIXEL_OK","PF251C_VIRGL_CALLBACK_INIT_RESULT=0",
        "PF252A_ANDROID_GL_LIMITS draw_buffers=8",
        "PLAYFORGE_VM_ROOT_DISK_MOUNT_OK","PLAYFORGE_VM_WINE_VERSION_OK",
        "PLAYFORGE_VM_WINE_PREFIX_OK","PLAYFORGE_VM_PE64_ARITHMETIC_OK",
        "PF249_D3D11_GUEST_READBACK_OK","PF250C_DRM_MODULES_LOADED","PF250C_DRM_READY",
        "OpenGL renderer string: virgl (Adreno (TM) 830)",
        "PF250C_GLX_VIRGL_OK","PF269_START",
        "012c:trace:d3d:init GL_RENDERER: virgl (Adreno (TM) 830)",
        "PF269_DEVICE_FL93_OK","PF269_SHADERS_OK","PF269_DRAW_READBACK_OK",
        "PF269_EXIT=0","PF269_FL93_READBACK_OK","PF269_TRANSFER_READY","PF269_RGBA_BEGIN")
    val tail = listOf("PF269_RGBA_END","PF269_GUEST_COMPLETE","PLAYFORGE_VM_WINE_FIXED_TESTS_OK",
        "reboot: Power down")
    fun report(bytes: ByteArray) = expected + java.util.Base64.getEncoder().encodeToString(bytes).chunked(76) + tail
    val good = report(rgb)
    check(review(good)["status"] == "ok") { review(good)["message"].toString() }
    check((review(good)["motion269"] as List<*>).size == 8)
    val bad = listOf(
        report(ByteArray(rgb.size) { rgb[it%16384] }),
        report(ByteArray(rgb.size) { rgb[(it+16384)%rgb.size] }),
        report(rgb.copyOf(131071)),
        report(rgb.copyOf(16383)), report(rgb.clone().also { it[16383] = 0 }),
        report(ByteArray(rgb.size) { rgb[(it+4)%rgb.size] }),
        good - "PF269_SHADERS_OK", good + "PF269_FAILED=VS HRESULT=0x80004005",
        good - "PF269_DRAW_READBACK_OK", good - "PF269_DEVICE_FL93_OK",
        good - "PF269_RGBA_END", good + "PF269_START", good - "PF269_EXIT=0",
        good + "01:trace:d3d:init GL_RENDERER: llvmpipe", good + "RESULT=FAIL",
        good + "PF250C_MODULE_LOAD_FAILED")
    for (sample in bad) {
        val result = review(sample)
        check(result["status"] == "failed" && "motion269" !in result)
    }
    println("269 verifier accepted triangle and rejected " + bad.size + " invalid cases")
}
KT
} > "$work/Check.kt"
kotlinc "$work/Check.kt" -d "$work/check.jar"
kotlin -classpath "$work/check.jar" CheckKt
