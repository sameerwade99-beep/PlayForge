package com.playforge.playforge

import java.io.InputStream
import java.io.IOException
import java.security.MessageDigest

/** Fixed research-only PF417 benchmark fixture. No URI, file selection or SAF.
 * The app's signed assets are bounded and authenticated before in-memory
 * read-only source construction; every reopened source has stable identity.
 * The direct bridge still verifies all file blocks. No user game bytes. */
internal object PerfFixture426 {
    const val ENTRY="DirectRead355.exe"
    private data class FilePin(val path:String,val bytes:Int,val sha:String)
    private val pins=listOf(
        FilePin(ENTRY,476671,"8f1fb8b3ae415e0a1180f8767b21508ebc209473dbe09a5e9c450da0ef2fbcc3"),
        FilePin("data/large.rpf",2097929,"e941ad351604d942f8115f39e8c68f27fa11c5b53d40b8948bf8b9264fedafca"),
        FilePin("data/empty.rpf",0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"))
    private fun verified(pin:FilePin,open:(String)->InputStream,guard:()->Unit):ByteArray {
        val bytes=ByteArray(pin.bytes)
        open(pin.path).use { input ->
            var done=0
            while(done<bytes.size){guard();val n=input.read(bytes,done,minOf(65536,bytes.size-done))
                check(n>0&&n<=bytes.size-done){"Fixed PERF426 fixture truncated"};done+=n}
            guard();check(input.read()==-1){"Fixed PERF426 fixture oversized"}
        }
        val sha=MessageDigest.getInstance("SHA-256").digest(bytes).joinToString(""){"%02x".format(it.toInt() and 255)}
        check(sha==pin.sha){"Fixed PERF426 fixture digest mismatch"}
        return bytes
    }
    fun manifest(open:(String)->InputStream,guard:()->Unit):DirectGameManifest355 {
        var total=0L
        val entries=pins.map { pin ->
            val bytes=verified(pin,open,guard);total+=bytes.size
            val identity=DirectGameSource355.Identity(bytes.size.toLong(),"PF426_FIXED:"+pin.sha)
            DirectGameManifest355.Candidate(pin.path,identity.size) {
                object:DirectGameSource355.Source {
                    private var closed=false
                    override fun identity():DirectGameSource355.Identity {
                        if(closed)throw IOException("Fixed PERF426 source closed");return identity
                    }
                    override fun readAt(offset:Long,target:ByteArray,start:Int,count:Int):Int {
                        check(!closed)
                        require(offset>=0&&offset<=bytes.size&&start>=0&&count>=0&&start<=target.size-count&&count.toLong()<=bytes.size-offset)
                        bytes.copyInto(target,start,offset.toInt(),offset.toInt()+count);return count
                    }
                    override fun close(){closed=true}
                }
            }
        }
        check(total==2574600L)
        return DirectGameManifest355.build(entries,guard)
    }
}
