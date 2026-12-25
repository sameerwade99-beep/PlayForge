package com.playforge.playforge

import org.junit.Test
import org.junit.Assert.*
import java.io.*

class DirectHeaderWait356Test {
    private fun manifest():DirectGameManifest355 {
        val data=ByteArray(32){it.toByte()}
        return DirectGameManifest355.build(listOf(DirectGameManifest355.Candidate("GTA5.exe",data.size.toLong()){
            object:DirectGameSource355.Source{
                override fun identity()=DirectGameSource355.Identity(data.size.toLong(),"fixture")
                override fun readAt(offset:Long,target:ByteArray,start:Int,count:Int):Int {
                    data.copyInto(target,start,offset.toInt(),offset.toInt()+count)
                    return count
                }
                override fun close(){}
            }
        }))
    }
    private fun request():ByteArray=ByteArrayOutputStream().also{b->
        DataOutputStream(b).use{it.writeInt(GuestRead355.MAGIC);it.writeInt(GuestRead355.READ);it.writeInt(1);it.writeLong(3);it.writeInt(5)}
    }.toByteArray()
    @Test fun waitsAcrossIdlePollsBeforeReadingAndReturnsAuthenticatedBytes(){
        val source=manifest()
        val request=request()
        var pollCalls=0
        var guardCalls=0
        var waitCalls=0
        var started=0
        var readable=false
        val input=object:InputStream(){
            var pos=0
            override fun read():Int{
                if(!readable)throw IOException("simulated Android native EAGAIN: read before readiness")
                return if(pos>=request.size)-1 else request[pos++].toInt() and 255
            }
        }
        val out=ByteArrayOutputStream()
        val result=GuestRead355.serveManifestWithHeaderWait(input,out,source,8,
            awaitHeader={
                waitCalls++;readable=false
                GuestRead355.awaitHeader356({guardCalls++}){
                    pollCalls++
                    if(pollCalls%65==0){readable=true;true}else false
                }
            },
            onHeader={started++},
            checkSession={guardCalls++})
        assertEquals(GuestRead355.Outcome.CLEAN_EOF,result)
        assertEquals(130,pollCalls)
        assertEquals(2,waitCalls)
        assertEquals(1,started)
        assertTrue(guardCalls>=130)
        DataInputStream(ByteArrayInputStream(out.toByteArray())).use{
            assertEquals(GuestRead355.MAGIC,it.readInt())
            assertEquals(GuestRead355.OK,it.readInt())
            assertEquals(5,it.readInt())
            val reply=ByteArray(5);it.readFully(reply)
            assertArrayEquals(byteArrayOf(3,4,5,6,7),reply)
            assertEquals(-1,it.read())
        }
        println("PF356_ANDROID_IDLE_EAGAIN_AVOIDED_AT_HEADER_BOUNDARY")
    }
    @Test fun partialHeaderGenericIOExceptionFailsClosedWithoutPollingAgain(){
        val source=manifest()
        val req=request()
        var polls=0;var headers=0
        val partial=object:InputStream(){
            var pos=0
            override fun read():Int{
                if(pos==7)throw IOException("simulated partial-frame timeout")
                return req[pos++].toInt() and 255
            }
        }
        val out=ByteArrayOutputStream()
        val result=GuestRead355.serveManifestWithHeaderWait(partial,out,source,8,
            awaitHeader={polls++},onHeader={headers++},checkSession={})
        assertEquals(GuestRead355.Outcome.REJECTED,result)
        assertEquals(1,polls);assertEquals(1,headers)
        DataInputStream(ByteArrayInputStream(out.toByteArray())).use{
            assertEquals(GuestRead355.MAGIC,it.readInt())
            assertEquals(GuestRead355.REJECTED,it.readInt())
            assertEquals(0,it.readInt())
            assertEquals(-1,it.read())
        }
        println("PF356_PARTIAL_HEADER_IO_FAILURE_REMAINS_FAIL_CLOSED")
    }
    @Test fun cancellationWhileIdleAndUnexpectedPollFailureAreNotRetried(){
        var guard=0;var poll=0
        try{
            GuestRead355.awaitHeader356({if(++guard==4)throw IllegalStateException("cancelled")}){poll++;false}
            fail("cancellation must escape")
        }catch(e:IllegalStateException){assertEquals("cancelled",e.message)}
        assertEquals(3,poll)
        try{
            GuestRead355.awaitHeader356({}){throw IOException("poll fault")}
            fail("poll failure must escape")
        }catch(e:IOException){assertEquals("poll fault",e.message)}
        println("PF356_IDLE_GUARD_AND_POLL_ERRORS_REMAIN_FAIL_CLOSED")
    }
}
