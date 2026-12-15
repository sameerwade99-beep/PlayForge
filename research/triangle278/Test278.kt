package com.playforge.playforge
fun main(args: Array<String>) {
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
        val wire = "noise\nPF272_RGBA_BEGIN\r\nPF278_BIN:".toByteArray() + bytes +
            ":END278\r\nPF272_RGBA_END\n".toByteArray()
        var count = 0
        val stream = Binary278(ref) { i, frame ->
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
        if (bytes === rgb && failAt < 0) {
            check(stream.complete && Binary278.extract(wire).contentEquals(rgb))
            check(Binary278.extract(wire + wire).isEmpty())
        } else check(!stream.complete)
        return count
    }
    for (size in listOf(1, 19, 76, 4096, 8192, 200000)) check(send(rgb,size)==32)
    check(send(rgb, 8192, 29)==29)
    check(send(rgb.copyOf(524287), 8192)==31)
    check(send(rgb.clone().also { it[16384] = 1 }, 512)==1)
    check(send(ByteArray(rgb.size) { ref[it%16384] }, 17)==1)
    check(send(ByteArray(rgb.size) { rgb[(it+16384)%rgb.size] }, 4096)==0)

    if (args.isNotEmpty()) check(java.io.File(args[0]).readBytes().contentEquals(rgb))
    for (tail in listOf("",":END27","X:END278",":ENX278")) {
        val bytes = Binary278.START.toByteArray() + rgb + tail.toByteArray()
        val stream = Binary278(ref) { _, _ -> true }
        stream.observe(bytes, bytes.size)
        check(!stream.complete && Binary278.extract(bytes).isEmpty())
    }
    println("278 binary framing, exact pixels, fragmentation, order, ACK and malformed inputs passed")
}
