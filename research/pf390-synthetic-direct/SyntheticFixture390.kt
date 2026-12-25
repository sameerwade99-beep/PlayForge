package com.playforge.playforge

import java.io.InputStream
import java.io.IOException
import java.security.MessageDigest

/** Synthetic inventory needs no user folder or SAF grant. Its only logical file is
 * the already reviewed fixed PE from the signed app asset. Guest reads are forbidden
 * by the synthetic transport; the source exists solely to satisfy verified metadata. */
internal object SyntheticFixture390 {
    const val ENTRY="PF390-fixture.exe"
    fun readVerified(fixture:()->InputStream, guard:()->Unit):ByteArray {
        val bytes=ByteArray(DirectControl355.FIXTURE_BYTES.toInt())
        fixture().use { input ->
            var done=0
            while(done<bytes.size){
                guard()
                val n=input.read(bytes,done,minOf(65536,bytes.size-done))
                check(n>0) {"Synthetic fixed asset short read"}
                done+=n
            }
            guard();check(input.read()==-1) {"Synthetic fixed asset exceeds reviewed size"}
        }
        val sha=MessageDigest.getInstance("SHA-256").digest(bytes).joinToString(""){"%02x".format(it.toInt() and 255)}
        check(sha==DirectControl355.FIXTURE_SHA) {"Synthetic fixed asset SHA mismatch"}
        return bytes
    }
    fun manifest(fixture:()->InputStream,guard:()->Unit={}):DirectGameManifest355 {
        val bytes=readVerified(fixture,guard)
        val identity=DirectGameSource355.Identity(bytes.size.toLong(),"PF390:"+DirectControl355.FIXTURE_SHA)
        val c=DirectGameManifest355.Candidate(ENTRY,identity.size) {
            object:DirectGameSource355.Source {
                private var closed=false
                override fun identity():DirectGameSource355.Identity {
                    if(closed)throw IOException("Synthetic source closed")
                    return identity
                }
                override fun readAt(offset:Long,target:ByteArray,start:Int,count:Int):Int {
                    check(!closed)
                    require(offset>=0 && offset<=bytes.size && start>=0 && count>=0 && start<=target.size-count && count.toLong()<=bytes.size-offset)
                    bytes.copyInto(target,start,offset.toInt(),offset.toInt()+count)
                    return count
                }
                override fun close(){closed=true}
            }
        }
        return DirectGameManifest355.build(listOf(c),guard)
    }
}
