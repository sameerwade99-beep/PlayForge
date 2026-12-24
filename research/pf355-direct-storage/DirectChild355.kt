package com.playforge.playforge

import java.io.IOException
import java.io.InputStream
import java.util.concurrent.TimeUnit

/** The first line originates in a fixed host shell before the verified engine exec.
 * exec preserves its PID. No user-controlled text is interpolated into the script.
 * Android Process.pid() is not available on all supported Android API levels. */
internal object DirectChild355 {
    private const val PREFIX = "PF355_HOST_CHILD_PID="
    private const val SCRIPT = "printf 'PF355_HOST_CHILD_PID=%s\\n' \"\$\$\"; exec \"\$@\""
    private const val MAX_LINE = 64
    private const val TIMEOUT_MS = 8000L
    fun wrap(builder: ProcessBuilder, shell: String = "/system/bin/sh"): ProcessBuilder {
        check(shell == "/system/bin/sh" || shell == "/bin/sh")
        val args = builder.command().toList()
        require(args.isNotEmpty() && args.first().startsWith("/"))
        require(args.none { '\u0000' in it })
        builder.command(listOf(shell, "-c", SCRIPT, "pf355-exec") + args)
        return builder
    }
    fun readPid(process: Process, timeoutMs: Long = TIMEOUT_MS, checkSession: () -> Unit = {}): Int {
        require(timeoutMs in 1..TIMEOUT_MS)
        return readPidLine(process.inputStream, { process.isAlive }, timeoutMs, checkSession)
    }
    internal fun readPidLine(input: InputStream, alive: () -> Boolean, timeoutMs: Long, checkSession: () -> Unit = {}): Int {
        require(timeoutMs in 1..TIMEOUT_MS)
        val start = System.nanoTime()
        val bound = TimeUnit.MILLISECONDS.toNanos(timeoutMs)
        val buf = StringBuilder(MAX_LINE)
        while (System.nanoTime() - start < bound) {
            checkSession()
            if (input.available() == 0) {
                if (!alive()) throw IOException("Direct engine exited before PID handshake")
                Thread.sleep(5)
                continue
            }
            val c = input.read()
            if (c < 0) throw IOException("Incomplete direct engine PID handshake")
            if (c == 10) {
                val line = buf.toString()
                if (!line.startsWith(PREFIX)) throw IOException("Unexpected direct engine handshake")
                val v = line.substring(PREFIX.length)
                if (!v.matches(Regex("[1-9][0-9]{0,9}"))) throw IOException("Invalid direct engine PID")
                return v.toIntOrNull()?.takeIf { it > 0 } ?: throw IOException("Invalid direct engine PID")
            }
            if (c !in 32..126 || buf.length >= MAX_LINE) throw IOException("Oversized or malformed direct engine handshake")
            buf.append(c.toChar())
        }
        throw IOException("Direct engine PID handshake timed out")
    }
}
