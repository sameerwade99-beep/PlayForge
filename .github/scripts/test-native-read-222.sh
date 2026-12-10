set -euo pipefail
base=android/app/src/main/kotlin/com/playforge/playforge
sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
jar=$(find "$sdk/platforms" -maxdepth 2 -name android.jar | sort -V | tail -1)
test -s "$jar"
cat > "$RUNNER_TEMP/Read222Test.kt" <<'KT'
package com.playforge.playforge
import java.io.DataInputStream
import java.io.IOException
fun main() {
    var time=0L
    var polls=0
    var attempts=0
    var pos=0
    var idles=0
    val expected=byteArrayOf(80,70,72,68,1,2,3,4,5)
    val delayed=GameBoundedRead221(3000,{time},{true},
        { interval -> check(interval in 1..250); polls++; if(polls<=4) { time+=interval; false } else true },
        { b,off,count ->
            attempts++
            if(attempts==1 || attempts==3) null
            else if(pos==expected.size) -1
            else {
                val n=minOf(2,count,expected.size-pos)
                expected.copyInto(b,off,pos,pos+n)
                pos+=n
                n
            }
        },{idles++;time++})
    val actual=ByteArray(expected.size)
    DataInputStream(delayed).readFully(actual)
    check(actual.contentEquals(expected) && time>=1000 && idles==2)
    check(delayed.read()==-1)
    time=0
    val deadline=GameBoundedRead221(501,{time},{true},
        { interval -> time+=interval; false },{_,_,_->error("Unexpected read")},{})
    check(runCatching{deadline.read()}.exceptionOrNull() is IllegalStateException && time==501L)
    time=0
    val retryDeadline=GameBoundedRead221(5,{time},{true},{true},{_,_,_->null},{time++})
    check(runCatching{retryDeadline.read()}.exceptionOrNull() is IllegalStateException && time==5L)
    var active=true
    val cancelled=GameBoundedRead221(100,{0L},{active},{active=false;true},{_,_,_->error("Read after cancellation")},{})
    check(runCatching{cancelled.read()}.exceptionOrNull() is IllegalStateException)
    val fatal=GameBoundedRead221(100,{0L},{true},{true},{_,_,_->throw IOException("closed")},{error("Retried fatal error")})
    check(runCatching{fatal.read()}.exceptionOrNull() is IOException)
    val eof=GameBoundedRead221(100,{0L},{true},{true},{_,_,_->-1},{error("Retried EOF")})
    check(runCatching{DataInputStream(eof).readFully(ByteArray(2))}.exceptionOrNull() is java.io.EOFException)
    val src=java.io.File("android/app/src/main/kotlin/com/playforge/playforge/GameLocalSockets221.kt").readText()
    check(src.contains("Os.poll(") && src.contains("Os.read(") && src.contains("OsConstants.EAGAIN") && src.contains("OsConstants.EINTR"))
    println("PLAYFORGE_222_BOUNDED_SOCKET_READ_REGRESSION_OK")
}
KT
kotlinc -jvm-target 1.8 -classpath "$jar" "$base/GameSessionPolicy221.kt" "$base/GameFrameWire221.kt" "$base/GameTransport221.kt" "$base/GameLocalSockets221.kt" "$RUNNER_TEMP/Read222Test.kt" -include-runtime -d "$RUNNER_TEMP/read222.jar"
java -jar "$RUNNER_TEMP/read222.jar"
