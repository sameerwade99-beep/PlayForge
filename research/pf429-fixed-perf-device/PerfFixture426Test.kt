package com.playforge.playforge

import java.io.ByteArrayInputStream
import java.io.File
import java.io.InputStream
import org.junit.Assert.*
import org.junit.Test

class PerfFixture426Test {
    private fun open(name:String):InputStream {
        val root=File(checkNotNull(System.getenv("PF426_FIXED_FIXTURE_DIR"))).canonicalFile
        val f=File(root,name).canonicalFile
        check(f.path.startsWith(root.path+File.separator))
        return f.inputStream()
    }
    private fun reject(adjust:(String,ByteArray)->ByteArray){
        try{PerfFixture426.manifest({n->ByteArrayInputStream(adjust(n,open(n).use{it.readBytes()}))}){};fail("Invalid fixed fixture accepted")}
        catch(_:IllegalStateException){}
    }
    @Test fun approvedClosureExactReadOnly() {
        val requests=mutableListOf<String>()
        PerfFixture426.manifest({n->requests.add(n);open(n)}){}.use { m ->
            assertEquals(listOf("DirectRead355.exe","data/empty.rpf","data/large.rpf"),m.files().map{it.path})
            assertEquals(2574600L,m.files().sumOf{it.bytes})
            val pe=m.files().first();assertArrayEquals(open(pe.path).use{it.readBytes()},m.read(pe.id,0,pe.bytes.toInt()))
            val large=m.files().last();val actual=m.read(large.id,2097000,929);assertTrue(actual.indices.all{actual[it]==((2097000L+it)*19%256).toByte()})
            val empty=m.files()[1];assertEquals(0L,empty.bytes)
        }
        assertEquals(setOf("DirectRead355.exe","data/large.rpf","data/empty.rpf"),requests.toSet())
        assertEquals(3,requests.size)
    }
    @Test fun rejectsExecutableMutation(){reject{n,b->if(n==PerfFixture426.ENTRY)b.also{it[10]=(it[10].toInt() xor 1).toByte()} else b}}
    @Test fun rejectsTruncatedLarge(){reject{n,b->if(n.endsWith("large.rpf"))b.copyOf(b.size-1) else b}}
    @Test fun rejectsOversizedEmpty(){reject{n,b->if(n.endsWith("empty.rpf"))byteArrayOf(1) else b}}
    @Test fun stopsDuringVerification(){
        var calls=0;try{PerfFixture426.manifest(::open){if(++calls==2)error("cancelled")};fail("Cancellation ignored")}
        catch(e:IllegalStateException){assertEquals("cancelled",e.message)}
    }
}
