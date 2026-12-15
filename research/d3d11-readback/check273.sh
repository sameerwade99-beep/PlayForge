#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
{
cat <<'KT'
import java.io.ByteArrayOutputStream
object Base64 {
    const val DEFAULT = 0
    fun decode(text: String, flags: Int): ByteArray {
        require(flags == 0)
        return java.util.Base64.getDecoder().decode(text)
    }
}
KT
cat stream273.kt
cat <<'KT'
fun main() {
    val offsets = intArrayOf(0,3,6,4,1,-2,-5,-3)
    val rgb = ByteArray(524288) {
        val x = (it/4)%64 + 0.5
        val y = (it/256)%64 + 0.5
        val inside = y < 57.6 && kotlin.math.abs(x - 32 - offsets[(it/16384)%8]) < (y - 6.4)/2
        val color = if (inside) 1 else 2
        if (it%4 == 3 || it%4 == color) -1 else 0
    }
    val ref = rgb.copyOf(16384)
    fun send(bytes: ByteArray, chunk: Int, failAt: Int = -1): Int {
        val b64 = java.util.Base64.getEncoder().encodeToString(bytes).chunked(76).joinToString("\r\n")
        val wire = ("noise\nPF272_RGBA_BEGIN\r\n" + b64 + "\r\nPF272_RGBA_END\n").toByteArray()
        var count = 0
        val stream = Stream273(ref) { i, frame ->
            check(i == count)
            check(frame.contentEquals(rgb.copyOfRange(i*16384,(i+1)*16384)))
            if (i == failAt) false else { count++; true }
        }
        for (i in wire.indices step chunk) {
            val part = wire.copyOfRange(i, minOf(wire.size, i+chunk))
            stream.observe(part,part.size)
            if (i in 30000..35000 && bytes === rgb && failAt < 0) check(stream.accepted > 0)
        }
        check(stream.accepted == count)
        if (count == 32) check(stream.decodedBytes == 524288)
        return count
    }
    for (size in listOf(1, 19, 76, 4096, 8192, 200000)) check(send(rgb,size)==32)
    check(send(rgb, 8192, 29)==29)
    check(send(rgb.copyOf(524287), 8192)==31)
    check(send(rgb.clone().also { it[16384] = 1 }, 512)==1)
    check(send(ByteArray(rgb.size) { ref[it%16384] }, 17)==1)
    check(send(ByteArray(rgb.size) { rgb[(it+16384)%rgb.size] }, 4096)==0)
    println("273 stream: six chunk sizes and five failure cases passed")
}
KT
} > "$work/Check.kt"
kotlinc "$work/Check.kt" -d "$work/check.jar"
kotlin -classpath "$work/check.jar" CheckKt
