package playforge.research

fun main() {
    var now = 0L
    val timing = FrameTiming275(32) { now }
    repeat(32) { i ->
        check(timing.record(i, 1000, { now += 2000; true }, { now += 3000; true }))
    }
    check(timing.complete && timing.snapshot().size == 32)
    check(timing.summary() == "frames=32/32 decode_us=32 verify_us=64 ack_us=96 complete=true")
    println("PASS 32 frames and separate timing totals")
    val rejected = FrameTiming275(2) { now }
    check(!rejected.record(0, 0, { false }, { error("must not publish") }))
    check(!rejected.complete && rejected.snapshot().isEmpty())
    println("PASS failed pixel verification blocks publication")
    val missing = FrameTiming275(2) { now }
    check(!missing.record(0, 0, { true }, { false }))
    check(!missing.complete && missing.snapshot().isEmpty())
    println("PASS missing ACK cannot count as success")
    check(runCatching { FrameTiming275(2).record(1, 0, { true }, { true }) }.isFailure)
    println("PASS out-of-order frame rejected")
    check(runCatching { FrameTiming275(2).record(0, -1, { true }, { true }) }.isFailure)
    println("PASS invalid duration rejected")
    val short = FrameTiming275(128) { now }
    repeat(32) { check(short.record(it, 0, { true }, { true })) }
    check(!short.complete)
    println("PASS incomplete 128-frame stream not accepted")
    println("6/6 PASS (synthetic JVM tests; no Android or GPU execution)")
}
