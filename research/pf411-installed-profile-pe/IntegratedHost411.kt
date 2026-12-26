package com.playforge.playforge
import java.io.File
import java.net.StandardProtocolFamily
import java.net.UnixDomainSocketAddress
import java.nio.ByteBuffer
import java.nio.channels.Channels
import java.nio.channels.FileChannel
import java.nio.channels.ServerSocketChannel
import java.nio.file.*
import java.nio.file.attribute.BasicFileAttributes

/** Host-only end-to-end candidate using production control writer and a fixed synthetic fixture. */
fun main(args:Array<String>){
    require(args.size==4)
    val root=Paths.get(args[0]).toRealPath()
    val socket=Paths.get(args[1])
    val parent=File(args[2]).canonicalFile
    val fixture=File(args[3])
    val files=listOf("DirectRead355.exe","data/large.rpf","data/empty.rpf","data/ProfileExec411.exe")
    val candidates=files.map{rel->
        val path=root.resolve(rel)
        check(path.toRealPath().startsWith(root))
        DirectGameManifest355.Candidate(rel,Files.size(path)){
            val f=FileChannel.open(path,StandardOpenOption.READ,LinkOption.NOFOLLOW_LINKS)
            object:DirectGameSource355.Source{
                override fun identity():DirectGameSource355.Identity{
                    val a=Files.readAttributes(path,BasicFileAttributes::class.java,LinkOption.NOFOLLOW_LINKS)
                    check(a.isRegularFile)
                    return DirectGameSource355.Identity(a.size(),"${a.fileKey()}:${a.lastModifiedTime()}")
                }
                override fun readAt(offset:Long,target:ByteArray,start:Int,count:Int)=f.read(ByteBuffer.wrap(target,start,count),offset)
                override fun close()=f.close()
            }
        }
    }
    DirectGameManifest355.build(candidates).use{m->
        val table=parent.resolve("manifest.tsv")
        check(table.createNewFile())
        table.writeText(m.files().joinToString(""){"${it.id}\t${it.bytes}\t${it.path}\n"})
        val proof=DirectControl355.pack(parent,table,"DirectRead355.exe",{fixture.inputStream()}) { check(parent.usableSpace>=1073741824L) }
        val config=DirectConfig355.write(proof.bytes,proof.sha256,proof.sums.readText())
        val cfg=parent.resolve("direct-config.cpio.gz");check(cfg.createNewFile());cfg.writeBytes(config)
        check(proof.bytes<(68L shl 20))
        println("PF355_CONTROL_VOLUME_READY bytes=${proof.bytes} sha=${proof.sha256}")
        ServerSocketChannel.open(StandardProtocolFamily.UNIX).use{listener->
            listener.bind(UnixDomainSocketAddress.of(socket))
            println("PF355_INTEGRATED_HOST_READY")
            listener.accept().use{client->
                val outcome=GuestRead355.serveManifest(Channels.newInputStream(client),Channels.newOutputStream(client),m,1_000_000)
                check(outcome==GuestRead355.Outcome.CLEAN_EOF){"Unclean transport: $outcome"}
            }
        }
        println("PF355_INTEGRATED_HOST_CLEAN_EOF")
    }
}
