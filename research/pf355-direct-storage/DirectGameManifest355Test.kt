package com.playforge.playforge
import org.junit.Test
import org.junit.Assert.*
import java.io.*
import java.nio.ByteBuffer
import java.nio.channels.FileChannel
import java.nio.file.*
import java.nio.file.attribute.BasicFileAttributes

class DirectGameManifest355Test {
    @Test fun readsManyApprovedFilesWithoutCopyAndClosesEvictedHandles() {
        val root=Files.createTempDirectory("pf355-tree")
        val files=(1..40).map{root.resolve("file-%02d.rpf".format(it))}
        var openCount=0
        var peak=0
        try {
            files.forEachIndexed{i,p->Files.write(p,byteArrayOf(i.toByte(),91))}
            val candidates=files.map{p->
                DirectGameManifest355.Candidate("data/${p.fileName}",2) {
                    val f=FileChannel.open(p,StandardOpenOption.READ,LinkOption.NOFOLLOW_LINKS)
                    openCount++;peak=maxOf(peak,openCount)
                    object:DirectGameSource355.Source{
                        override fun identity():DirectGameSource355.Identity{
                            val a=Files.readAttributes(p,BasicFileAttributes::class.java,LinkOption.NOFOLLOW_LINKS)
                            return DirectGameSource355.Identity(a.size(),"${a.fileKey()}:${a.lastModifiedTime()}")
                        }
                        override fun readAt(offset:Long,target:ByteArray,start:Int,count:Int)=f.read(ByteBuffer.wrap(target,start,count),offset)
                        override fun close(){f.close();openCount--}
                    }
                }
            }
            DirectGameManifest355.build(candidates).use{m->
                assertEquals(0,openCount)
                assertEquals(40,m.files().size)
                for((i,e) in m.files().withIndex()) assertArrayEquals(byteArrayOf(i.toByte(),91),m.read(e.id,0,2))
                assertTrue(peak<=16)
                Files.list(root).use{assertEquals(40L,it.count())}
            }
            assertEquals(0,openCount)
            println("PF355_GAME_TREE_40_FILES_IN_PLACE_BOUNDED_HANDLES_OK")
        }finally{files.forEach{Files.deleteIfExists(it)};Files.deleteIfExists(root)}
    }
    @Test fun rejectsUnsafeOrCollidingPathsBeforeOpeningAnySource() {
        fun c(p:String)=DirectGameManifest355.Candidate(p,1){error("must not open invalid source")}
        for(group in listOf(listOf(c("../secret")),listOf(c("/outside")),listOf(c("C:password")),listOf(c("a\\b")),
            listOf(c("Data/RPF"),c("data/rpf")),listOf(c("a"),c("a/b")),listOf(c("a\tb"))))
            assertTrue(runCatching{DirectGameManifest355.build(group)}.exceptionOrNull() is IllegalArgumentException)
        println("PF355_GAME_TREE_TRAVERSAL_AND_COLLISIONS_REJECTED")
    }
    @Test fun transportManifestClosesOnGuestUnknownHandle() {
        var handles=0
        val c=DirectGameManifest355.Candidate("game.exe",1) {
            handles++
            object:DirectGameSource355.Source{
                override fun identity()=DirectGameSource355.Identity(1,"stable")
                override fun readAt(offset:Long,target:ByteArray,start:Int,count:Int):Int{target[start]=42;return 1}
                override fun close(){handles--}
            }
        }
        val m=DirectGameManifest355.build(listOf(c))
        val input=ByteArrayOutputStream()
        DataOutputStream(input).use{
            for(id in listOf(1,2)){it.writeInt(GuestRead355.MAGIC);it.writeInt(GuestRead355.READ);it.writeInt(id);it.writeLong(0);it.writeInt(1)}
        }
        val out=ByteArrayOutputStream()
        GuestRead355.serveManifest(ByteArrayInputStream(input.toByteArray()),out,m,10)
        DataInputStream(ByteArrayInputStream(out.toByteArray())).use {
            assertEquals(GuestRead355.MAGIC,it.readInt())
            assertEquals(GuestRead355.OK,it.readInt());assertEquals(1,it.readInt());assertEquals(42,it.read())
            assertEquals(GuestRead355.MAGIC,it.readInt())
            assertEquals(GuestRead355.REJECTED,it.readInt());assertEquals(0,it.readInt());assertEquals(-1,it.read())
        }
        assertEquals(0,handles)
        assertTrue(runCatching{m.read(1,0,1)}.isFailure)
        println("PF355_GAME_TREE_TRANSPORT_CLOSES_ALL_HANDLES_OK")
    }
}
