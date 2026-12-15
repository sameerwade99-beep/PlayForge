package com.playforge.playforge

import java.io.ByteArrayOutputStream
import java.io.File
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

fun main(args: Array<String>) {
    val raw = File(args.single()).readBytes()
    check(raw.size == Binary279.TOTAL)
    val wire = Binary279.START.toByteArray() + raw + Binary279.END.toByteArray()
    for (chunk in listOf(17, 4093, 8192)) {
        val stream = Binary279(raw.copyOf(16384)) { i, frame ->
            frame.contentEquals(raw.copyOfRange(i*16384,(i+1)*16384))
        }
        val scratch = ByteArray(8192)
        ReadAhead281(stream::observe).use { pipe ->
            for (i in wire.indices step chunk) {
                val n = minOf(chunk, wire.size-i)
                wire.copyInto(scratch,0,i,i+n)
                pipe.offer(scratch,n)
                scratch.fill(1)
            }
            pipe.drain()
            check(stream.complete && stream.accepted == 64)
            check(runCatching { pipe.offer(scratch,1) }.isFailure)
        }
    }
    val out = ByteArrayOutputStream()
    val gate = CountDownLatch(1)
    val entered = CountDownLatch(1)
    ReadAhead281 { bytes, n ->
        entered.countDown()
        check(gate.await(3,TimeUnit.SECONDS))
        out.write(bytes,0,n)
    }.use { pipe ->
        check(runCatching { pipe.offer(raw,8193) }.isFailure)
        pipe.offer(raw,1)
        check(entered.await(3,TimeUnit.SECONDS))
        repeat(8) { pipe.offer(raw,8192) }
        check("peak_bytes=65536" in pipe.summary())
        gate.countDown()
        pipe.drain()
        check(out.size() == 65537)
    }
    var calls = 0
    ReadAhead281 { _, _ -> calls++; error("stop") }.use { pipe ->
        val ex = runCatching { repeat(16) { pipe.offer(raw,8192) }; pipe.drain() }.exceptionOrNull()
        check(ex?.cause?.message == "stop" && calls == 1)
    }
    println("281 bounded ring, wrap, ownership, drain, failure and ordered 64-frame reference passed")
}
