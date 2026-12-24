package com.playforge.playforge

import java.io.Closeable
import java.io.IOException
import java.security.MessageDigest

/** Read-only, no-copy data plane. A later transport must only expose approved manifest entries.
 * Each served block is authenticated; a source mutation or disconnect aborts, never returns stale bytes.
 * No guest execution or network access is implemented here. */
internal object DirectGameSource355 {
    const val CHUNK = 1024 * 1024
    const val MAX_BYTES = 128L * 1024 * 1024 * 1024
    data class Identity(val size: Long, val stamp: String)
    interface Source : Closeable {
        fun identity(): Identity
        fun readAt(offset: Long, target: ByteArray, start: Int, count: Int): Int
    }
    class Pin internal constructor(val identity: Identity, val wholeSha256: String, internal val blocks: List<ByteArray>)

    private fun requireIdentity(source: Source, expected: Identity) {
        if (source.identity() != expected) throw IOException("Selected source changed or was disconnected")
    }
    private fun exact(source: Source, offset: Long, size: Int): ByteArray {
        require(offset >= 0 && size in 0..CHUNK && offset <= Long.MAX_VALUE-size)
        val bytes = ByteArray(size)
        var done = 0
        while (done < size) {
            val n = source.readAt(offset+done, bytes, done, size-done)
            if (n <= 0 || n > size-done) throw IOException("Selected source short read")
            done += n
        }
        return bytes
    }
    private fun sha(b: ByteArray) = MessageDigest.getInstance("SHA-256").digest(b)
    private fun hex(b: ByteArray) = b.joinToString("") { "%02x".format(it.toInt() and 255) }

    fun pin(source: Source, cancel: () -> Unit = {}): Pin {
        val id = source.identity()
        require(id.size in 0..MAX_BYTES && id.stamp.isNotEmpty())
        val whole = MessageDigest.getInstance("SHA-256")
        val blocks = ArrayList<ByteArray>()
        var offset=0L
        while (offset<id.size) {
            cancel()
            requireIdentity(source,id)
            val b=exact(source,offset,minOf(CHUNK.toLong(),id.size-offset).toInt())
            whole.update(b)
            blocks.add(sha(b))
            offset+=b.size
        }
        requireIdentity(source,id)
        return Pin(id,hex(whole.digest()),blocks)
    }

    fun read(source: Source, pin: Pin, offset: Long, count: Int): ByteArray {
        require(count in 0..CHUNK && offset>=0 && offset<=pin.identity.size && count.toLong()<=pin.identity.size-offset)
        requireIdentity(source,pin.identity)
        if(count==0) return ByteArray(0)
        val result=ByteArray(count)
        var written=0
        var pos=offset
        while(written<count) {
            requireIdentity(source,pin.identity)
            val index=(pos/CHUNK).toInt()
            val blockOffset=index.toLong()*CHUNK
            val b=exact(source,blockOffset,minOf(CHUNK.toLong(),pin.identity.size-blockOffset).toInt())
            if (!MessageDigest.isEqual(sha(b),pin.blocks[index])) throw IOException("Selected source failed block digest")
            val from=(pos-blockOffset).toInt()
            val n=minOf(count-written,b.size-from)
            b.copyInto(result,written,from,from+n)
            written+=n;pos+=n
        }
        requireIdentity(source,pin.identity)
        return result
    }
}
