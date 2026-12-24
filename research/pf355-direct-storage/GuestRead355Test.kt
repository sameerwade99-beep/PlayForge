package com.playforge.playforge
import org.junit.Test
import org.junit.Assert.*
import java.io.*
import java.net.StandardProtocolFamily
import java.net.UnixDomainSocketAddress
import java.nio.ByteBuffer
import java.nio.channels.Channels
import java.nio.channels.FileChannel
import java.nio.channels.ServerSocketChannel
import java.nio.channels.SocketChannel
import java.nio.file.*
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

class GuestRead355Test {
    private class Fixture:DirectGameSource355.Source {
        val data=ByteArray(DirectGameSource355.CHUNK+22){(it*17).toByte()}
        var available=true
        var reads=0
        override fun identity():DirectGameSource355.Identity {
            if(!available)throw IOException("unplug")
            return DirectGameSource355.Identity(data.size.toLong(),"selected")
        }
        override fun readAt(offset:Long,target:ByteArray,start:Int,count:Int):Int{
            if(!available)throw IOException("unplug")
            reads++
            data.copyInto(target,start,offset.toInt(),offset.toInt()+count);return count
        }
        override fun close(){}
    }
    private fun req(op:Int=GuestRead355.READ,id:Int=1,offset:Long=0,count:Int=12):ByteArray {
        val b=ByteArrayOutputStream()
        DataOutputStream(b).use{it.writeInt(GuestRead355.MAGIC);it.writeInt(op);it.writeInt(id);it.writeLong(offset);it.writeInt(count)}
        return b.toByteArray()
    }
    private fun serve(f:Fixture,p:DirectGameSource355.Pin,requests:ByteArray):ByteArray {
        val out=ByteArrayOutputStream()
        GuestRead355.serve(ByteArrayInputStream(requests),out,mapOf(1 to GuestRead355.FileHandle(f,p)),100)
        return out.toByteArray()
    }
    private fun assertRejected(bytes:ByteArray) {
        DataInputStream(ByteArrayInputStream(bytes)).use{i->
            assertEquals(GuestRead355.MAGIC,i.readInt())
            assertEquals(GuestRead355.REJECTED,i.readInt())
            assertEquals(0,i.readInt())
            assertEquals(-1,i.read())
        }
    }
    @Test fun rejectsUnknownHandlesWritesOversizeAndOverflowBeforeReading() {
        val f=Fixture();val p=DirectGameSource355.pin(f);f.reads=0
        for(r in listOf(req(id=2),req(op=2),req(count=DirectGameSource355.CHUNK+1),req(offset=Long.MAX_VALUE),req(offset=-1),req(count=0),req().copyOf(14))) {
            assertRejected(serve(f,p,r+ByteArray(0)))
        }
        assertEquals(0,f.reads)
        // A rejected request terminates even when followed by a valid request.
        assertRejected(serve(f,p,req(id=42)+req()))
        assertEquals(0,f.reads)
        println("PF355_PROTOCOL_UNKNOWN_WRITE_RANGE_AND_FRAMING_REJECTED")
    }
    @Test fun rejectsChangedSourceAndUnplugWithoutReturningBytes() {
        val f=Fixture();val p=DirectGameSource355.pin(f)
        f.data[5]=99.toByte()
        assertRejected(serve(f,p,req()))
        f.available=false
        assertRejected(serve(f,p,req()))
        println("PF355_PROTOCOL_CHANGED_OR_REMOVED_SOURCE_REJECTED")
    }
    @Test fun explicitTerminationAndIdleSocketHandling() {
        val f=Fixture();val p=DirectGameSource355.pin(f)
        val handles=mapOf(1 to GuestRead355.FileHandle(f,p))
        fun evaluate(i:InputStream,limit:Int=8):GuestRead355.Outcome =
            GuestRead355.serve(i,ByteArrayOutputStream(),handles,limit)
        assertEquals(GuestRead355.Outcome.CLEAN_EOF,evaluate(ByteArrayInputStream(req())))
        assertEquals(GuestRead355.Outcome.REJECTED,evaluate(ByteArrayInputStream(req().copyOf(2))))
        assertEquals(GuestRead355.Outcome.REJECTED,evaluate(ByteArrayInputStream(req(id=99))))
        assertEquals(GuestRead355.Outcome.REQUEST_LIMIT,evaluate(ByteArrayInputStream(req()),1))
        val actual=ByteArrayInputStream(req())
        val idle=object:FilterInputStream(actual){
            var wait=true
            override fun read():Int {
                if(wait){wait=false;throw java.net.SocketTimeoutException("idle")}
                return super.read()
            }
        }
        assertEquals(GuestRead355.Outcome.CLEAN_EOF,evaluate(idle))
        println("PF355_DIRECT_OUTCOME_AND_IDLE_READ_OK")
    }
    @Test fun actualPrivateUnixSocketReadsExistingFileWithNoCopy() {
        val dir=Files.createTempDirectory("pf355-uds")
        val source=dir.resolve("game.rpf")
        val socket=dir.resolve("read.sock")
        val data=ByteArray(2*DirectGameSource355.CHUNK+13){(it*23).toByte()}
        Files.write(source,data)
        val pool=Executors.newSingleThreadExecutor()
        try {
            FileChannel.open(source,StandardOpenOption.READ).use { file ->
                val adapter=object:DirectGameSource355.Source{
                    override fun identity()=DirectGameSource355.Identity(Files.size(source),Files.getLastModifiedTime(source).toString())
                    override fun readAt(offset:Long,target:ByteArray,start:Int,count:Int)=file.read(ByteBuffer.wrap(target,start,count),offset)
                    override fun close(){}
                }
                val pin=DirectGameSource355.pin(adapter)
                ServerSocketChannel.open(StandardProtocolFamily.UNIX).use{server->
                    server.bind(UnixDomainSocketAddress.of(socket))
                    val task=pool.submit{
                        server.accept().use{guest ->
                            GuestRead355.serve(Channels.newInputStream(guest),Channels.newOutputStream(guest),
                                mapOf(1 to GuestRead355.FileHandle(adapter,pin)),2)
                        }
                    }
                    SocketChannel.open(StandardProtocolFamily.UNIX).use { client->
                        client.connect(UnixDomainSocketAddress.of(socket))
                        val out=DataOutputStream(Channels.newOutputStream(client))
                        val input=DataInputStream(Channels.newInputStream(client))
                        for(at in listOf(DirectGameSource355.CHUNK-97,2*DirectGameSource355.CHUNK-10)) {
                            val n= if(at<DirectGameSource355.CHUNK) 256 else 23
                            out.write(req(offset=at.toLong(),count=n));out.flush()
                            assertEquals(GuestRead355.MAGIC,input.readInt());assertEquals(GuestRead355.OK,input.readInt())
                            assertEquals(n,input.readInt());val received=ByteArray(n);input.readFully(received)
                            assertArrayEquals(data.copyOfRange(at,at+n),received)
                        }
                    }
                    task.get(20,TimeUnit.SECONDS)
                }
            }
            assertArrayEquals(data,Files.readAllBytes(source))
            println("PF355_PRIVATE_UNIX_SOCKET_DIRECT_READ_NO_COPY_OK")
        }finally{pool.shutdownNow();Files.deleteIfExists(socket);Files.deleteIfExists(source);Files.deleteIfExists(dir)}
    }
}
