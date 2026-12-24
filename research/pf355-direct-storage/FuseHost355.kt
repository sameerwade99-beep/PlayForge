package com.playforge.playforge
import java.io.*
import java.net.StandardProtocolFamily
import java.net.UnixDomainSocketAddress
import java.nio.ByteBuffer
import java.nio.channels.Channels
import java.nio.channels.FileChannel
import java.nio.channels.ServerSocketChannel
import java.nio.file.*
import java.nio.file.attribute.BasicFileAttributes

/** Hosted proof server for synthetic fixtures only. Actual Android adapter remains separate. */
fun main(args:Array<String>){
    require(args.size==3 || (args.size==4 && args[3]=="wine"))
    val root=Paths.get(args[0]).toRealPath()
    val socket=Paths.get(args[1])
    val manifest=Paths.get(args[2])
    val paths=listOf("data/large.rpf","data/empty.rpf",if(args.size==4) "DirectRead355.exe" else "GTA5.exe","failure.rpf")
    val candidates=paths.map{rel->
        val path=root.resolve(rel)
        require(path.toRealPath().startsWith(root))
        DirectGameManifest355.Candidate(rel,Files.size(path)){
            val f=FileChannel.open(path,StandardOpenOption.READ,LinkOption.NOFOLLOW_LINKS)
            object:DirectGameSource355.Source{
                override fun identity():DirectGameSource355.Identity {
                    val a=Files.readAttributes(path,BasicFileAttributes::class.java,LinkOption.NOFOLLOW_LINKS)
                    require(a.isRegularFile)
                    return DirectGameSource355.Identity(a.size(),"${a.fileKey()}:${a.lastModifiedTime()}")
                }
                override fun readAt(offset:Long,target:ByteArray,start:Int,count:Int)=f.read(ByteBuffer.wrap(target,start,count),offset)
                override fun close()=f.close()
            }
        }
    }
    DirectGameManifest355.build(candidates).use{m->
        // Controlled negative: leave the immutable fixture content intact but remove its selected path.
        Files.move(root.resolve("failure.rpf"),root.resolve("failure.rpf.detached"),StandardCopyOption.ATOMIC_MOVE)
        try {
            ServerSocketChannel.open(StandardProtocolFamily.UNIX).use{server->
                server.bind(UnixDomainSocketAddress.of(socket))
                Files.writeString(manifest,m.files().joinToString(""){"${it.id}\t${it.bytes}\t${it.path}\n"},StandardOpenOption.CREATE_NEW)
                println("PF355_FUSE_HOST_MANIFEST_READY files=${m.files().size}")
                server.accept().use{client ->
                    GuestRead355.serveManifest(Channels.newInputStream(client),Channels.newOutputStream(client),m,100000)
                }
                println("PF355_FUSE_HOST_SESSION_COMPLETE")
            }
        }finally{Files.move(root.resolve("failure.rpf.detached"),root.resolve("failure.rpf"),StandardCopyOption.ATOMIC_MOVE)}
    }
}
