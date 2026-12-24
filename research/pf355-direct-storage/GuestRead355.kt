package com.playforge.playforge

import java.io.DataInputStream
import java.io.DataOutputStream
import java.io.EOFException
import java.io.InputStream
import java.io.OutputStream
import java.io.IOException

/** Transport-independent, private guest read-only protocol.
 * Numeric handles are assigned by the approved manifest; no guest-supplied host path ever resolves.
 * Callers must exclusively own the connected endpoint. Invalid requests terminate the session.
 * The transport is not a filesystem mount or an Android game launch. */
internal object GuestRead355 {
    const val MAGIC=0x50463535
    const val READ=1
    const val OK=0
    const val REJECTED=1
    data class FileHandle(val source:DirectGameSource355.Source,val pin:DirectGameSource355.Pin)
    fun serve(input:InputStream,output:OutputStream,allowed:Map<Int,FileHandle>,requestLimit:Int,
              checkSession:()->Unit={}) {
        require(allowed.isNotEmpty() && allowed.size<=10000 && allowed.keys.all{it>0} && requestLimit>0)
        serveReads(input,output,requestLimit,checkSession) { id,offset,count ->
            val handle=allowed[id]?:throw IOException("Unknown game handle")
            DirectGameSource355.read(handle.source,handle.pin,offset,count)
        }
    }

    fun serveManifest(input:InputStream,output:OutputStream,manifest:DirectGameManifest355,
                      requestLimit:Int,checkSession:()->Unit={}) {
        try {
            serveReads(input,output,requestLimit,checkSession) { id,offset,count -> manifest.read(id,offset,count) }
        } finally { manifest.close() }
    }

    private fun serveReads(input:InputStream,output:OutputStream,requestLimit:Int,
                           checkSession:()->Unit,read:(Int,Long,Int)->ByteArray) {
        require(requestLimit>0)
        val i=DataInputStream(input);val o=DataOutputStream(output)
        fun reply(status:Int,bytes:ByteArray) {
            o.writeInt(MAGIC);o.writeInt(status);o.writeInt(bytes.size);o.write(bytes);o.flush()
        }
        repeat(requestLimit) {
            checkSession()
            val magic=try{i.readInt()}catch(e:EOFException){return}
            val bytes=try {
                if(magic!=MAGIC) throw IOException("Invalid protocol magic")
                val operation=i.readInt()
                if(operation!=READ) throw IOException("Unsupported guest operation")
                val id=i.readInt()
                val offset=i.readLong()
                val count=i.readInt()
                if(count !in 1..DirectGameSource355.CHUNK) throw IOException("Invalid request length")
                val verified=read(id,offset,count)
                if(verified.size!=count) throw IOException("Invalid read length")
                checkSession()
                verified
            }catch(e:Exception){
                // A malformed request, changed source, cancellation or permission failure
                // ends the session. No host path, exception string, or partial data is exposed.
                try{reply(REJECTED,ByteArray(0))}catch(_:IOException){}
                return
            }
            // A transport write failure propagates; never send a second header after a partial response.
            reply(OK,bytes)
        }
    }
}
