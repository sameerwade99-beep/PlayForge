#!/usr/bin/env bash
# Exercise the same Kotlin verifier with synthetic serial output on a JVM.
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
{
cat <<'KT'
import java.util.concurrent.atomic.AtomicBoolean
object Base64 {
    const val DEFAULT = 0
    fun decode(text: String, flags: Int): ByteArray {
        require(flags == 0)
        return java.util.Base64.getDecoder().decode(text)
    }
}
fun review(lines: List<String>): Map<String,String> {
    val source = "original"
    val sourceDigest = source
    fun sha(s: String) = s
    val complete = AtomicBoolean(true)
    val overflow = AtomicBoolean(false)
    val reader = Thread()
    val p = object { val isAlive = false; fun exitValue() = 0 }
    val stop = ""
KT
cat verify267.kt
cat <<'KT'
}
fun main() {
    val rgb = ByteArray(49152) { if (it%4 == 3 || it%4 == it/16384) -1 else 0 }
    val expected = listOf(
        "PF251_ANDROID_QEMU_RENDERER=Adreno (TM) 830",
        "PF251_ANDROID_QEMU_EGL_PIXEL_OK","PF251C_VIRGL_CALLBACK_INIT_RESULT=0",
        "PF252A_ANDROID_GL_LIMITS draw_buffers=8",
        "PLAYFORGE_VM_ROOT_DISK_MOUNT_OK","PLAYFORGE_VM_WINE_VERSION_OK",
        "PLAYFORGE_VM_WINE_PREFIX_OK","PLAYFORGE_VM_PE64_ARITHMETIC_OK",
        "PF249_D3D11_GUEST_READBACK_OK","PF250C_DRM_MODULES_LOADED","PF250C_DRM_READY",
        "OpenGL renderer string: virgl (Adreno (TM) 830)",
        "PF250C_GLX_VIRGL_OK","PF267_START",
        "012c:trace:d3d:init GL_RENDERER: virgl (Adreno (TM) 830)",
        "PF267_EXIT=0","PF267_FL93_READBACK_OK","PF267_TRANSFER_READY","PF267_RGBA_BEGIN")
    val tail = listOf("PF267_RGBA_END","PF267_GUEST_COMPLETE","PLAYFORGE_VM_WINE_FIXED_TESTS_OK",
        "reboot: Power down")
    fun report(bytes: ByteArray) = expected + java.util.Base64.getEncoder().encodeToString(bytes).chunked(76) + tail
    val good = report(rgb)
    check(review(good)["status"] == "ok") { review(good)["message"].orEmpty() }
    val bad = listOf(report(rgb.copyOf(49151)), report(rgb.clone().also { it[49151] = 0 }),
        good - "PF267_RGBA_END", good + "PF267_START", good - "PF267_EXIT=0",
        good + "01:trace:d3d:init GL_RENDERER: llvmpipe", good + "RESULT=FAIL",
        good + "PF250C_MODULE_LOAD_FAILED")
    for (sample in bad) check(review(sample)["status"] == "failed")
    println("267 verifier accepted RGB and rejected " + bad.size + " invalid cases")
}
KT
} > "$work/Check.kt"
kotlinc "$work/Check.kt" -d "$work/check.jar"
kotlin -classpath "$work/check.jar" CheckKt
