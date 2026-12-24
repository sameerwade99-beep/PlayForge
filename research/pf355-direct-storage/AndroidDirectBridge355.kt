package com.playforge.playforge

import android.content.ContentResolver
import android.net.LocalServerSocket
import android.net.LocalSocket
import android.net.LocalSocketAddress
import android.net.Uri
import android.os.Process
import android.system.Os
import java.io.Closeable
import java.io.File
import java.io.IOException
import java.nio.file.Files
import java.util.concurrent.atomic.AtomicBoolean

/** Actual Android SAF source-to-private-QEMU transport adapter.
 * Prepare only from an already enumerated folder/read grant; store metadata, never copy game bytes.
 * The production caller must pass the exact started QEMU PID and stop/close this bridge with the session.
 * Not enabled in APK until the complete guest mount + lifecycle checks are reviewed. */
internal class AndroidDirectBridge355 private constructor(
    val manifestFile:File,
    private val work:File,
    private val socketFile:File,
    private val manifest:DirectGameManifest355,
    private val binding:LocalSocket,
    private val server:LocalServerSocket
):Closeable {
    data class Document(val path:String,val bytes:Long,val uri:Uri)
    private val closed=AtomicBoolean(false)
    private val served=AtomicBoolean(false)
    @Volatile private var active:LocalSocket?=null

    /** Verify the chosen executable against the same pinned bytes served to the guest. */
    fun requireWin64Entry(path:String){
        check(!closed.get() && !served.get())
        val e=manifest.files().singleOrNull{it.path==path}?:error("Selected executable absent from pinned tree")
        require(e.bytes>=90 && path.endsWith(".exe",ignoreCase=true))
        val dos=manifest.read(e.id,0,64)
        fun u8(b:ByteArray,i:Int)=b[i].toInt() and 255
        fun u16(b:ByteArray,i:Int)=u8(b,i) or (u8(b,i+1) shl 8)
        require(u16(dos,0)==0x5a4d)
        val offset=(0..3).fold(0L){v,i->v or (u8(dos,60+i).toLong() shl (8*i))}
        require(offset in 64L..1048576L && offset<=e.bytes-26)
        val pe=manifest.read(e.id,offset,26)
        require(u16(pe,0)==0x4550&&u16(pe,2)==0&&u16(pe,4)==0x8664&&u16(pe,24)==0x20b){"Direct path requires a verified Windows x86-64 executable"}
    }
    fun qemuArgs():List<String>{
        check(!closed.get())
        val path=socketFile.absolutePath
        require(path.toByteArray(Charsets.UTF_8).size<=100 && ',' !in path && '\n' !in path)
        return listOf("-device","virtio-serial-pci,id=pf355files",
            "-chardev","socket,id=pf355read,path=$path,server=off",
            "-device","virtserialport,bus=pf355files.0,chardev=pf355read,name=playforge.read355")
    }
    fun serve(expectedQemuPid:Int,requestLimit:Int,checkSession:()->Unit={}){
        require(expectedQemuPid>0 && requestLimit>0)
        check(served.compareAndSet(false,true)){"Direct game source endpoint is single-session"}
        try{
            checkSession()
            val peer=server.accept()
            active=peer
            peer.use{
                val credentials=peer.peerCredentials
                if(credentials.uid!=Process.myUid()||credentials.pid!=expectedQemuPid)
                    throw IOException("Unexpected direct source peer")
                peer.soTimeout=30000
                val outcome=GuestRead355.serveManifest(peer.inputStream,peer.outputStream,manifest,requestLimit){
                    if(closed.get())throw IOException("Direct game source session closed")
                    checkSession()
                }
                if(outcome!=GuestRead355.Outcome.CLEAN_EOF)throw IOException("Direct source transport did not finish cleanly: $outcome")
            }
        }finally{close()}
    }
    override fun close(){
        if(!closed.compareAndSet(false,true))return
        runCatching{active?.close()}
        runCatching{server.close()}
        runCatching{binding.close()}
        manifest.close()
        check(work.canonicalFile==work.absoluteFile)
        for(f in listOf(socketFile,manifestFile)){
            check(f.parentFile==work)
            if(f.exists())check(f.delete()){"Cannot clear private direct-source session metadata"}
        }
        check(work.delete()){"Cannot clear private direct-source session directory"}
    }
    companion object{
        fun prepare(resolver:ContentResolver,cacheDir:File,grant:Uri,documents:List<Document>,cancel:()->Unit={}):AndroidDirectBridge355{
            require(documents.size in 1..10000)
            require(resolver.persistedUriPermissions.any{it.uri==grant&&it.isReadPermission})
            val enumerated=documents.map{it.uri}.toSet()
            require(enumerated.size==documents.size){"Duplicate game document permission"}
            val manifest=DirectGameManifest355.build(documents.map{d->
                DirectGameManifest355.Candidate(d.path,d.bytes){SafGameSource355.open(resolver,grant,d.uri,enumerated)}
            },cancel)
            var dir:File?=null
            var binding:LocalSocket?=null
            var listener:LocalServerSocket?=null
            try{
                cancel()
                val cache=cacheDir.canonicalFile
                val work=Files.createTempDirectory(cache.toPath(),"pf355-direct-").toFile()
                dir=work
                check(work.canonicalFile==work.absoluteFile&&work.parentFile==cache)
                Os.chmod(work.absolutePath,448) // 0700
                val table=File(work,"manifest.tsv")
                check(table.createNewFile())
                table.outputStream().use { out ->
                    manifest.files().forEach { e->out.write("${e.id}\t${e.bytes}\t${e.path}\n".toByteArray(Charsets.UTF_8)) }
                    out.fd.sync()
                }
                val socket=File(work,"read.sock")
                require(socket.absolutePath.toByteArray(Charsets.UTF_8).size<=100&&',' !in socket.absolutePath)
                check(!socket.exists())
                val b=LocalSocket(LocalSocket.SOCKET_STREAM);binding=b
                b.bind(LocalSocketAddress(socket.absolutePath,LocalSocketAddress.Namespace.FILESYSTEM))
                Os.chmod(socket.absolutePath,384) // 0600
                val s=LocalServerSocket(b.fileDescriptor);listener=s
                return AndroidDirectBridge355(table,work,socket,manifest,b,s)
            }catch(e:Exception){
                runCatching{listener?.close()}
                runCatching{binding?.close()}
                manifest.close()
                dir?.let{d->File(d,"read.sock").delete();File(d,"manifest.tsv").delete();d.delete()}
                throw e
            }
        }
    }
}
