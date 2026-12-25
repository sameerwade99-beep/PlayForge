package com.playforge.playforge

import android.content.ContentResolver
import android.net.LocalServerSocket
import android.net.LocalSocket
import android.net.LocalSocketAddress
import android.net.Uri
import android.os.Process
import android.system.Os
import android.system.OsConstants
import android.system.ErrnoException
import android.system.StructPollfd
import java.io.Closeable
import java.io.File
import java.io.IOException
import java.nio.file.Files
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicReference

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
    private val directStage356=AtomicReference("NOT_STARTED")
    private val directPeer356=AtomicBoolean(false)
    private val directHeaders356=AtomicInteger(0)
    private val directGuardRejected356=AtomicBoolean(false)

    /** Fixed labels/counters only, never paths, URI, peer PID, exception text or request payload. */
    fun diagnosticReport356():String =
        "PF356_ANDROID_DIRECT_TRANSPORT stage="+directStage356.get()+
        " peer="+(if(directPeer356.get()) "verified" else "unverified")+
        " headers="+directHeaders356.get()+
        " guard="+(if(directGuardRejected356.get()) "rejected" else "not_rejected")

    private fun awaitReadable356(peer:LocalSocket,guard:()->Unit){
        // Exactly one reader owns this authenticated socket. POLLHUP may coexist
        // with readable data; the subsequent read determines clean EOF.
        val fd=StructPollfd().apply{
            this.fd=peer.fileDescriptor
            events=OsConstants.POLLIN.toShort()
        }
        GuestRead355.awaitHeader356(guard){
            fd.revents=0
            val count=try { Os.poll(arrayOf(fd),250) } catch(e:ErrnoException) {
                if(e.errno==OsConstants.EINTR) 0 else throw IOException("Direct source poll failed",e)
            }
            if(count==0) false else {
                val events=fd.revents.toInt() and 0xffff
                if((events and (OsConstants.POLLERR or OsConstants.POLLNVAL))!=0)
                    throw IOException("Direct source poll error")
                if((events and (OsConstants.POLLIN or OsConstants.POLLHUP))==0)
                    throw IOException("Unexpected direct source poll event")
                true
            }
        }
    }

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
        val guard:()->Unit={
            try {
                if(closed.get())throw IOException("Direct game source session closed")
                checkSession()
            }catch(e:Exception){directGuardRejected356.set(true);throw e}
        }
        try{
            directStage356.set("WAIT_PEER")
            guard()
            val peer=server.accept()
            active=peer
            peer.use{
                directStage356.set("PEER_CHECK")
                val credentials=peer.peerCredentials
                if(credentials.uid!=Process.myUid()||credentials.pid!=expectedQemuPid)
                    throw IOException("Unexpected direct source peer")
                directPeer356.set(true)
                // Read timeout remains for partial headers and writes. Do not issue
                // idle reads until poll sees a request or the peer has closed.
                peer.soTimeout=30000
                val outcome=GuestRead355.serveManifestWithHeaderWait(peer.inputStream,peer.outputStream,manifest,requestLimit,
                    awaitHeader={directStage356.set("WAIT_HEADER");awaitReadable356(peer,guard)},
                    onHeader={directHeaders356.incrementAndGet();directStage356.set("HEADER_STARTED")},
                    checkSession=guard)
                when(outcome){
                    GuestRead355.Outcome.CLEAN_EOF -> directStage356.set("CLEAN_EOF")
                    GuestRead355.Outcome.REJECTED -> directStage356.set("REJECTED_HEADER_OR_SOURCE")
                    GuestRead355.Outcome.REQUEST_LIMIT -> directStage356.set("REQUEST_LIMIT")
                }
                if(outcome!=GuestRead355.Outcome.CLEAN_EOF)throw IOException("Direct source transport did not finish cleanly: $outcome")
            }
        }catch(e:Exception){
            val previous=directStage356.get()
            if(previous=="WAIT_PEER"||previous=="PEER_CHECK"||previous=="WAIT_HEADER"||previous=="HEADER_STARTED"||previous=="CLEAN_EOF")
                directStage356.set("FAILED_"+previous)
            throw e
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
