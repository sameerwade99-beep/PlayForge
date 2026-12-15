#!/usr/bin/env bash
# Run with kotlinc on PATH. Exercise the exact report fragment on the JVM.
set -eu
cd "$(dirname "$0")"
src=../../.github/scripts/integrate-wine-virgl-255.sh
work=$(mktemp -d)
{
cat <<'KT'
fun report(lines: List<String>, size: Int, decodeFailed: Boolean = false,
           good: Boolean = false, refSize: Int = 16384): String {
    val begin = lines.indexOf("PF254_WINE_RGBA_BEGIN")
    val end = lines.indexOf("PF254_WINE_RGBA_END")
    val raw = ByteArray(size)
    val reference = ByteArray(refSize)
    val pixelOkay = good
    val greenCount = 1352
    val mismatch = 0
    val required = listOf("PF250C_GLX_VIRGL_OK")
KT
sed -n '/^            val rgbaState = when {/,/^            val summary = lines.filterIndexed/{ /val summary = lines.filterIndexed/!p; }' "$src"
cat <<'KT'
    return details + pixelReport
}
fun main() {
    val pair = listOf("PF254_WINE_RGBA_BEGIN", "PF254_WINE_RGBA_END")
    check("MISSING_BOUNDARY" in report(emptyList(), 0))
    check("INVALID_BOUNDARIES" in report(pair + pair, 0))
    check("DECODE_FAILED" in report(pair, 0, true))
    check("EMPTY" in report(pair, 0))
    check("INVALID_SIZE" in report(pair, 1))
    check("INVALID_REFERENCE" in report(pair, 16384, refSize = 0))
    check(report(pair, 16384, good = true) == "true; green=1352; reference mismatches=0")
    val failure = report(List(5000) { "kernel" } + List(100) { "PF255_FEATURE_REQUEST=" + "x".repeat(300) }, 0)
    check("comparison skipped" in failure && "4096" !in failure)
    check("PF255_FEATURE_REQUEST=" in failure && failure.length < 6000)
    val probes = listOf("b000","a100","a000","9300","9200","9100").map { "PF255_FEATURE_REQUEST=$it" }
    val noisy = List(100) { "PF250C_MODULE_LOADED mod$it" } + List(100) { "0130:err:d3d:$it" }
    val error = "PF249_FAILED " + "x".repeat(300) + " HRESULT=0x80004005"
    val result = report(noisy + probes + error, 0)
    check(probes.all { it in result })
    check("PF249_FAILED" in result && "HRESULT=0x80004005" in result)
    check(result.lines().count { it.startsWith("Diagnostic | ") } <= 24)
}
KT
} > "$work/Check.kt"
kotlinc "$work/Check.kt" -d "$work/check.jar"
kotlin -classpath "$work/check.jar" CheckKt
