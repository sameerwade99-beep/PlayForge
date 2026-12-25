package com.playforge.playforge

import java.io.DataInputStream
import java.io.DataOutputStream
import java.net.SocketTimeoutException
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
    enum class Outcome { CLEAN_EOF, REJECTED, REQUEST_LIMIT }
    data class FileHandle(val source:DirectGameSource355.Source,val pin:DirectGameSource355.Pin)
    fun serve(input:InputStream,output:OutputStream,allowed:Map<Int,FileHandle>,requestLimit:Int,
              checkSession:()->Unit={}):Outcome {
        require(allowed.isNotEmpty() && allowed.size<=10000 && allowed.keys.all{it>0} && requestLimit>0)
        return serveReads(input,output,requestLimit,checkSession) { id,offset,count ->
            val handle=allowed[id]?:throw IOException("Unknown game handle")
            DirectGameSource355.read(handle.source,handle.pin,offset,count)
        }
    }

    fun serveManifest(input:InputStream,output:OutputStream,manifest:DirectGameManifest355,
                      requestLimit:Int,checkSession:()->Unit={}):Outcome {
        try {
            return serveReads(input,output,requestLimit,checkSession) { id,offset,count -> manifest.read(id,offset,count) }
        } finally { manifest.close() }
    }

    /** Android LocalSocket's native read can throw generic IOException on idle timeout.
     * Poll the authenticated peer before starting each header. Once one byte arrives,
     * the existing strict framing/read and partial-header timeout still apply. */
    fun serveManifestWithHeaderWait(input:InputStream,output:OutputStream,manifest:DirectGameManifest355,
                      requestLimit:Int,awaitHeader:()->Unit,onHeader:()->Unit,checkSession:()->Unit):Outcome {
        try {
            return serveReads(input,output,requestLimit,checkSession,awaitHeader,onHeader) { id,offset,count -> manifest.read(id,offset,count) }
        } finally { manifest.close() }
    }

    internal fun awaitHeader356(checkSession:()->Unit,pollOnce:()->Boolean) {
        while(true) {
            checkSession()
            if(pollOnce()) { checkSession(); return }
        }
    }

    private fun serveReads(input:InputStream,output:OutputStream,requestLimit:Int,
                           checkSession:()->Unit,awaitHeader:()->Unit={},onHeader:()->Unit={},
                           read:(Int,Long,Int)->ByteArray):Outcome {
        require(requestLimit>0)
        val i=DataInputStream(input);val o=DataOutputStream(output)
        fun reply(status:Int,bytes:ByteArray) {
            o.writeInt(MAGIC);o.writeInt(status);o.writeInt(bytes.size);o.write(bytes);o.flush()
        }
        repeat(requestLimit) {
            checkSession()
            // An idle socket is allowed; a partially delivered header is not clean EOF.
            var first:Int
            while(true){
                checkSession()
                awaitHeader()
                try{first=i.read();break}catch(_:SocketTimeoutException){continue}
            }
            if(first<0)return Outcome.CLEAN_EOF
            onHeader()
            val bytes=try {
                val magic=(first shl 24) or (i.readUnsignedByte() shl 16) or (i.readUnsignedByte() shl 8) or i.readUnsignedByte()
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
                return Outcome.REJECTED
            }
            // A transport write failure propagates; never send a second header after a partial response.
            reply(OK,bytes)
        }
        return Outcome.REQUEST_LIMIT
    }
}
