package com.playforge.playforge
import org.junit.Test
import org.junit.Assert.*
import java.io.*
import java.nio.ByteBuffer
import java.nio.channels.FileChannel
import java.nio.file.*
import java.nio.file.attribute.BasicFileAttributes
import java.security.MessageDigest

class DirectGameSource355Test {
    private class Local(private val path:Path): DirectGameSource355.Source {
        private val f=FileChannel.open(path,StandardOpenOption.READ,LinkOption.NOFOLLOW_LINKS)
        override fun identity():DirectGameSource355.Identity {
            val a=Files.readAttributes(path,BasicFileAttributes::class.java,LinkOption.NOFOLLOW_LINKS)
            if(!a.isRegularFile) throw IOException("not a file")
            return DirectGameSource355.Identity(a.size(),"${a.fileKey()}:${a.lastModifiedTime()}")
        }
        override fun readAt(offset:Long,target:ByteArray,start:Int,count:Int):Int=f.read(ByteBuffer.wrap(target,start,count),offset)
        override fun close()=f.close()
    }
    private fun sha(bytes:ByteArray)=MessageDigest.getInstance("SHA-256").digest(bytes)
    @Test fun verifyAndReadAcrossBoundaryInPlace() {
        val d=Files.createTempDirectory("pf355-source")
        val src=d.resolve("data.rpf")
        val bytes=ByteArray(2*DirectGameSource355.CHUNK+777){(it*19).toByte()}
        try {
            Files.write(src,bytes)
            Local(src).use { s ->
                val p=DirectGameSource355.pin(s)
                assertEquals(sha(bytes).joinToString(""){"%02x".format(it.toInt() and 255)},p.wholeSha256)
                val at=DirectGameSource355.CHUNK-99
                assertArrayEquals(bytes.copyOfRange(at,at+400),DirectGameSource355.read(s,p,at.toLong(),400))
                assertArrayEquals(bytes.takeLast(777).toByteArray(),DirectGameSource355.read(s,p,(bytes.size-777).toLong(),777))
                assertTrue(runCatching{DirectGameSource355.read(s,p,bytes.size.toLong()-1,2)}.isFailure)
                assertTrue(runCatching{DirectGameSource355.read(s,p,Long.MAX_VALUE,10)}.isFailure)
                assertTrue(runCatching{DirectGameSource355.read(s,p,0,DirectGameSource355.CHUNK+1)}.isFailure)
            }
            assertArrayEquals(bytes,Files.readAllBytes(src))
            Files.list(d).use{ assertEquals(1L,it.count()) }
            println("PF355_IN_PLACE_FULL_DIGEST_AND_CROSS_BLOCK_READ_OK")
        }finally{Files.deleteIfExists(src);Files.deleteIfExists(d)}
    }
    @Test fun contentMutationEvenWhenIdentityIsUnchangedIsRejected() {
        val b=ByteArray(DirectGameSource355.CHUNK+7){7}
        val s=object:DirectGameSource355.Source{
            override fun identity()=DirectGameSource355.Identity(b.size.toLong(),"constant")
            override fun readAt(offset:Long,target:ByteArray,start:Int,count:Int):Int{
                b.copyInto(target,start,offset.toInt(),offset.toInt()+count);return count
            }
            override fun close(){}
        }
        val p=DirectGameSource355.pin(s)
        b[DirectGameSource355.CHUNK]=88.toByte()
        assertTrue(runCatching{DirectGameSource355.read(s,p,DirectGameSource355.CHUNK.toLong(),1)}.exceptionOrNull() is IOException)
        println("PF355_SAME_IDENTITY_TAMPER_REJECTED")
    }
    @Test fun unplugAndTruncateFailClosed() {
        val d=Files.createTempDirectory("pf355-unplug")
        val src=d.resolve("data.rpf")
        try{
            Files.write(src,ByteArray(4096))
            Local(src).use { s ->
                val p=DirectGameSource355.pin(s)
                RandomAccessFile(src.toFile(),"rw").use{it.setLength(1024)}
                assertTrue(runCatching{DirectGameSource355.read(s,p,0,1)}.isFailure)
                Files.delete(src)
                assertTrue(runCatching{DirectGameSource355.read(s,p,0,1)}.isFailure)
            }
        }finally{Files.deleteIfExists(src);Files.deleteIfExists(d)}
        println("PF355_TRUNCATION_AND_DISCONNECT_REJECTED")
    }
    @Test fun genuineLargeSparseFileUses64BitOffsetWithoutCopy() {
        val dir=Files.createTempDirectory("pf355-125g")
        val src=dir.resolve("large.rpf")
        val size=125L*1024*1024*1024
        val at=120L*1024*1024*1024+123L
        val marker=byteArrayOf(12,34,56,78)
        try {
            RandomAccessFile(src.toFile(),"rw").use{f->f.setLength(size);f.seek(at);f.write(marker);f.fd.sync()}
            Local(src).use{s->
                // Sparse fixture's known zero blocks are generated without hashing 125 GiB.
                // This tests OFFSET/READ only, not full production hashing of a 125 GiB game.
                val zero=ByteArray(DirectGameSource355.CHUNK)
                val modified=zero.clone();marker.copyInto(modified,(at%DirectGameSource355.CHUNK).toInt())
                val block=at/DirectGameSource355.CHUNK
                val zeroHash=sha(zero)
                val changedHash=sha(modified)
                val blocks=List((size/DirectGameSource355.CHUNK).toInt()){if(it.toLong()==block)changedHash else zeroHash}
                val p=DirectGameSource355.Pin(s.identity(),"synthetic-known-block-manifest",blocks)
                assertArrayEquals(marker,DirectGameSource355.read(s,p,at,marker.size))
                assertArrayEquals(ByteArray(64),DirectGameSource355.read(s,p,size-64,64))
                assertEquals(size,Files.size(src))
                Files.list(dir).use { assertEquals(1L,it.count()) }
                println("PF355_SPARSE_125_GIB_RANDOM_ACCESS_OK offset=$at")
            }
        }finally{Files.deleteIfExists(src);Files.deleteIfExists(dir)}
    }
    @Test fun cancelledHashDoesNotProducePin() {
        val b=object:DirectGameSource355.Source{
            override fun identity()=DirectGameSource355.Identity(1024L,"stable")
            override fun readAt(offset:Long,target:ByteArray,start:Int,count:Int):Int=error("must not read")
            override fun close(){}
        }
        assertTrue(runCatching{DirectGameSource355.pin(b){throw IOException("cancelled")}}.exceptionOrNull() is IOException)
    }
}
