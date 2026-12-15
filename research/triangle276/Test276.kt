import com.playforge.playforge.ReadAhead276
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

fun main() {
    val gate = CountDownLatch(1)
    val seen = mutableListOf<Int>()
    val buffer = ByteArray(8192)
    ReadAhead276 { data, size ->
        check(gate.await(3, TimeUnit.SECONDS))
        check(size == 1 && data.size == 1)
        seen.add(data[0].toInt())
    }.use { pipe ->
        repeat(32) {
            buffer[0] = it.toByte()
            pipe.offer(buffer, 1)
            if (it == 3) gate.countDown()
        }
        pipe.drain()
    }
    check(seen == (0..31).toList())
    var calls = 0
    ReadAhead276 { _, _ -> calls++; error("stop") }.use { pipe ->
        check(runCatching { pipe.offer(buffer, 8193) }.isFailure)
        repeat(4) { pipe.offer(buffer, 1) }
        check(runCatching { pipe.drain() }.exceptionOrNull() is java.util.concurrent.ExecutionException)
    }
    check(calls == 1)
    println("276 read-ahead: ownership, order, drain, bounds and failure propagation passed")
}
