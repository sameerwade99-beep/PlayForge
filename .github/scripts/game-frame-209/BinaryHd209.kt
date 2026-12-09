package com.playforge.playforge

import java.io.InputStream
import java.io.EOFException
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.security.MessageDigest
import java.util.zip.CRC32
import java.util.zip.Inflater

// Bounded diagnostic protocol. Socket timeouts and lifecycle cancellation belong
// to the eventual Android transport owner; no network or process access here.
internal class BinaryHd209 {
    companion object {
        const val WIDTH=1280
        const val HEIGHT=720
        const val COUNT=20
        const val RAW=WIDTH*HEIGHT*3
        const val MAX=262144
        const val HEADER=53
    }
    data class Frame(val index:Int,val pixels:IntArray,val digest:ByteArray)
    private var next=0
    private var pending:Int?=null
    private var failed=false
    private var finished=false
    private val hashes=HashSet<String>()

    private fun exact(input:InputStream,n:Int):ByteArray {
        val data=ByteArray(n)
        var pos=0
        while(pos<n) {
            val k=input.read(data,pos,n-pos)
            if(k<=0) throw EOFException("Truncated binary frame")
            pos+=k
        }
        return data
    }
    private fun inflate(gz:ByteArray):ByteArray {
        require(gz.size in 19..MAX)
        require((gz[0].toInt() and 255)==31 && (gz[1].toInt() and 255)==139 &&
            gz[2].toInt()==8 && gz[3].toInt()==0) { "Unsupported gzip header" }
        val out=ByteArray(RAW+1)
        val inf=Inflater(true)
        var size=0
        try {
            inf.setInput(gz,10,gz.size-18)
            while(!inf.finished()) {
                require(size<out.size) { "RGB overflow" }
                val n=inf.inflate(out,size,out.size-size)
                require(n>0 || inf.finished()) { "Incomplete deflate stream" }
                size+=n
            }
            require(inf.remaining==0 && size==RAW) { "Incorrect decoded length or trailing data" }
        } finally { inf.end() }
        val tail=ByteBuffer.wrap(gz,gz.size-8,8).order(ByteOrder.LITTLE_ENDIAN)
        val crc=CRC32().apply { update(out,0,size) }.value
        require((tail.int.toLong() and 0xffffffffL)==crc && tail.int==size) { "Gzip CRC or size mismatch" }
        return out.copyOf(size)
    }
    // One reader/owner thread. Do not hold a lifecycle lock during socket reads.
    fun read(input:InputStream):Frame {
        check(!failed && !finished && pending==null && next<COUNT)
        try {
            val h=ByteBuffer.wrap(exact(input,HEADER)).order(ByteOrder.BIG_ENDIAN)
            require(h.int==0x50464844 && h.get().toInt()==1) { "Header magic/version" }
            require(h.short.toInt()==WIDTH && h.short.toInt()==HEIGHT) { "Geometry" }
            val index=h.int
            require(index==next && h.int==RAW) { "Sequence or RGB size" }
            val size=h.int
            require(size in 19..MAX) { "Compressed length" }
            val digest=ByteArray(32).also { h.get(it) }
            val rgb=inflate(exact(input,size))
            require(MessageDigest.isEqual(MessageDigest.getInstance("SHA-256").digest(rgb),digest)) { "RGB digest" }
            val key=digest.joinToString("") { "%02x".format(it.toInt() and 255) }
            require(hashes.add(key)) { "Duplicate frame" }
            val colors=HashSet<Int>()
            val pixels=IntArray(WIDTH*HEIGHT) { i ->
                val p=i*3
                val v=0xff000000.toInt() or ((rgb[p].toInt() and 255) shl 16) or
                    ((rgb[p+1].toInt() and 255) shl 8) or (rgb[p+2].toInt() and 255)
                if(colors.size<32) colors.add(v)
                v
            }
            require(colors.size>=32) { "Insufficient colors" }
            pending=index
            return Frame(index,pixels,digest.copyOf())
        } catch(e:Exception) {
            failed=true
            pending=null
            throw e
        }
    }
    // Call only after consumer confirmation; owner writes these bytes to its socket.
    fun acknowledge(index:Int,alive:Boolean,foreground:Boolean):ByteArray? {
        if(failed || finished || !alive || !foreground || pending!=index || next!=index) return null
        pending=null
        next++
        return ByteBuffer.allocate(8).order(ByteOrder.BIG_ENDIAN).putInt(0x5041434b).putInt(index).array()
    }
    fun cancel() { failed=true; pending=null }
    fun finish(exit:Int,complete:Boolean):Boolean {
        if(failed || finished) return false
        finished=true
        return exit==0 && complete && next==COUNT && pending==null && hashes.size==COUNT
    }
}
