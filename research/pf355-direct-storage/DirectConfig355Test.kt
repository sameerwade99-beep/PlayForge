package com.playforge.playforge
import org.junit.Test
import org.junit.Assert.*
import java.io.ByteArrayOutputStream
import java.io.ByteArrayInputStream
import java.util.zip.GZIPInputStream
class DirectConfig355Test {
    private val sha="f".repeat(64)
    private val sums=listOf("Direct3D.exe","fixture.dat","pf355-manifest.tsv","pf355-entry.txt").joinToString(""){"$sha  $it\n"}
    private val size=67604480L
    private fun inflate(b:ByteArray)=GZIPInputStream(ByteArrayInputStream(b)).use{it.readBytes()}
    @Test fun directFourGiBProfileChangesOnlyRamField() {
        val legacy=ByteArrayOutputStream()
        SessionConfig313.write(legacy,"Direct3D.exe",size,sha,sums)
        val before=inflate(legacy.toByteArray())
        val after=inflate(DirectConfig355.write(size,sha,sums))
        assertEquals(before.size,after.size)
        val text=String(before,Charsets.ISO_8859_1)
        val at=text.indexOf("3072\n")
        assertTrue(at>=0)
        val copy=before.clone(); "4096\n".toByteArray().copyInto(copy,at)
        assertArrayEquals(copy,after)
        assertTrue(String(inflate(legacy.toByteArray()),Charsets.ISO_8859_1).contains("3072\n"))
        println("PF355_DIRECT_4GIB_CONFIG_EXACT_RAM_FIELD_ONLY_OK")
    }
    @Test fun rejectsUnknownControlEntriesAndLargeDataDisk() {
        for(v in listOf(sums.replace("fixture.dat","game.rpf"),sums+sums,sums.replace("pf355-entry.txt","../entry.txt")))
            assertTrue(runCatching{DirectConfig355.write(size,sha,v)}.isFailure)
        assertTrue(runCatching{DirectConfig355.write(125L*1024*1024*1024,sha,sums)}.isFailure)
        println("PF355_DIRECT_CONTROL_PROFILE_NEGATIVE_OK")
    }
    @Test fun memoryGateFailsClosedAndPreservesMargin() {
        val g=1024L*1024*1024
        DirectConfig355.requireMemory(6*g,16*g,false,true)
        for(v in listOf(5*g,6*g-1,0L))assertTrue(runCatching{DirectConfig355.requireMemory(v,16*g,false,true)}.isFailure)
        assertTrue(runCatching{DirectConfig355.requireMemory(7*g,16*g,true,true)}.isFailure)
        assertTrue(runCatching{DirectConfig355.requireMemory(7*g,16*g,false,false)}.isFailure)
        println("PF355_DIRECT_4GIB_HOST_MEMORY_NEGATIVE_OK")
    }
}
