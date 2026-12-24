package com.playforge.playforge
import java.io.ByteArrayOutputStream
import java.io.ByteArrayInputStream
import java.util.zip.GZIPInputStream
import java.util.zip.GZIPOutputStream
import java.security.MessageDigest

/** Separate, reviewed direct-library control profile; old SessionConfig313 remains unchanged.
 * Only exact metadata-control archive may receive the fixed 4 GiB guest profile. */
internal object DirectConfig355 {
    const val CPU=8
    const val RAM=4096
    const val HOST_AVAILABLE=6442450944L // 6 GiB, 2 GiB retained outside the guest
    const val SCRATCH=3221225472L
    private const val MAX_CONFIG=17*1024*1024
    private const val MAX_CONTROL=84L*1024*1024
    private fun align(n:Int)=(n+3) and -4
    private fun field(bytes:ByteArray,offset:Int)=String(bytes,offset,8,Charsets.US_ASCII).toInt(16)
    fun write(diskBytes:Long,diskSha:String,sums:String):ByteArray{
        require(diskBytes>64L*1024*1024 && diskBytes<=MAX_CONTROL && diskBytes%512==0L)
        require(diskSha.matches(Regex("[0-9a-f]{64}")))
        val rows=sums.trimEnd('\n').split('\n')
        require(sums.endsWith("\n") && rows.size==4)
        require(rows.all{it.length>66&&it.substring(64,66)=="  "&&it.substring(0,64).matches(Regex("[0-9a-f]{64}"))})
        require(rows.map{it.substring(66)}.toSet()==setOf("Direct3D.exe","fixture.dat","pf355-manifest.tsv","pf355-entry.txt"))
        val old=ByteArrayOutputStream()
        SessionConfig313.write(old,"Direct3D.exe",diskBytes,diskSha,sums)
        val bytes=GZIPInputStream(ByteArrayInputStream(old.toByteArray())).use{it.readBytes()}
        check(bytes.size in 1..MAX_CONFIG)
        var at=0
        val seen=ArrayList<String>()
        var changed=0
        var trailer=false
        while(at<bytes.size){
            check(at<=bytes.size-110 && String(bytes,at,6,Charsets.US_ASCII)=="070701")
            val size=field(bytes,at+6+6*8)
            val nameSize=field(bytes,at+6+11*8)
            check(size>=0&&nameSize>=2&&nameSize<=128&&at+110+nameSize<=bytes.size)
            val name=String(bytes,at+110,nameSize-1,Charsets.US_ASCII)
            check(bytes[at+110+nameSize-1]==0.toByte())
            val data=align(at+110+nameSize)
            check(data<=bytes.size-size)
            seen.add(name)
            if(name=="ram"){
                check(size==5 && String(bytes,data,size,Charsets.US_ASCII)=="3072\n")
                "4096\n".toByteArray(Charsets.US_ASCII).copyInto(bytes,data)
                changed++
            }
            at=align(data+size)
            if(name=="TRAILER!!!"){
                check(size==0 && bytes.copyOfRange(at,bytes.size).all{it==0.toByte()})
                trailer=true;break
            }
        }
        check(trailer&&changed==1)
        check(seen==listOf("entry","cpu","ram","disk.bytes","disk.sha256","scratch.bytes","expected.sha256","TRAILER!!!"))
        val result=ByteArrayOutputStream()
        GZIPOutputStream(result).use{it.write(bytes)}
        return result.toByteArray()
    }
    fun requireMemory(availableBytes:Long,totalBytes:Long,lowMemory:Boolean,foreground:Boolean) {
        check(!lowMemory&&foreground&&totalBytes>=8L*1024*1024*1024&&availableBytes>=HOST_AVAILABLE) {
            "Insufficient safe host memory for direct 4 GiB game session"
        }
    }
}
