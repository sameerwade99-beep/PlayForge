package com.playforge.playforge

import java.io.File
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

fun main(args: Array<String>) {
    val raw = File(args.single()).readBytes()
    check(raw.size == Binary279.TOTAL)
    val header = ("x".repeat(8189) + Binary279.START).toByteArray()
    val wire = header + raw + Binary279.END.toByteArray()
    fun runStream(input: ByteArray, chunk: Int, failAt: Int = -1): Int {
        val first = CountDownLatch(1)
        val stream = Binary279(raw.copyOf(16384)) { i, frame ->
            check(frame.contentEquals(raw.copyOfRange(i*16384,(i+1)*16384)))
            first.countDown()
            i != failAt
        }
        val scratch = ByteArray(8192)
        ReadAhead282(stream::observe).use { pipe ->
            check(runCatching { pipe.offer(raw,8193) }.isFailure)
            var i = 0
            val boundary = header.size + Binary279.SIZE
            while (i < input.size) {
                val n = minOf(chunk,input.size-i,if (i < boundary) boundary-i else chunk)
                input.copyInto(scratch,0,i,i+n)
                pipe.offer(scratch,n)
                scratch.fill(7)
                i += n
                if (i == boundary) check(first.await(3,TimeUnit.SECONDS))
            }
            pipe.drain()
            check(runCatching { pipe.offer(raw,1) }.isFailure)
            if (input === wire && failAt < 0) {
                check(stream.complete && "data_blocks=128 " in pipe.summary())
                println(pipe.summary())
            } else check(!stream.complete)
        }
        return stream.accepted
    }
    for (n in listOf(1,120,4093,8192)) check(runStream(wire,n)==64)
    check(runStream(wire,211,31)==31)
    check(runStream(wire.copyOf(header.size+raw.size-1),820)==63)
    check(runStream(wire.clone().also { it[header.size+16384]=1 },170)==1)
    check(runStream(wire.copyOf(wire.size-1),1024)==64)
    println("282 live frame flush, payload, boundaries, rejection and ordered ACK tests passed")
}
